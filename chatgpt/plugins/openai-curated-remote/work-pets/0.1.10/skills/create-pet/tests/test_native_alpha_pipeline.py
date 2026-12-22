"""Keep original alpha and pet colors intact through both shipped raster pipelines."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

SKILL_DIR = Path(os.environ.get("PET_TEST_SKILL_DIR", str(Path(__file__).resolve().parents[1])))
SCRIPTS_DIR = SKILL_DIR / "scripts"

ROWS = dict(
    zip(
        (
            "idle",
            "running-right",
            "running-left",
            "waving",
            "jumping",
            "failed",
            "waiting",
            "running",
            "review",
        ),
        (6, 8, 8, 4, 5, 8, 6, 6, 6),
        strict=True,
    )
)
COLORS = ((255, 0, 255, 254), (0, 255, 0, 254), (45, 95, 180, 254))


def native_strip(path: Path, count: int) -> None:
    """Use colors formerly removed by chroma keying and connected antialiased pixels."""
    image = Image.new("RGBA", (count * 96, 96), (13, 29, 47, 0))
    draw = ImageDraw.Draw(image)
    for index in range(count):
        left = index * 96 + 30
        draw.rectangle((left, 24, left + 35, 67), fill=COLORS[index % 3])
        image.putpixel((left - 1, 40), (210, 40, 190, 32))
        image.putpixel((left - 2, 40), (220, 50, 200, 128))
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def visible_pixels(image: Image.Image) -> set[tuple[int, int, int, int]]:
    """Compare visible RGBA values independently of the extraction implementation."""
    data = image.convert("RGBA").tobytes()
    return {
        (data[i], data[i + 1], data[i + 2], data[i + 3])
        for i in range(0, len(data), 4)
        if data[i + 3]
    }


class NativeAlphaPipelineTest(unittest.TestCase):
    def setUp(self) -> None:
        """Isolate each CLI run without an image service or repository environment."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def cli(
        self, script: str, *args: object, succeeds: bool = True
    ) -> subprocess.CompletedProcess[str]:
        """Exercise the packaged entrypoint from an unrelated working directory."""
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / script), *(str(arg) for arg in args)],
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=60,
        )
        if succeeds:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def test_original_alpha_command_in_skill(self) -> None:
        """Run the exact check a pet creator is instructed to use on each original."""
        skill = (SKILL_DIR / "SKILL.md").read_text()
        command = skill.split("<<'PY_ALPHA'\n", 1)[1].split("\nPY_ALPHA\n", 1)[0]
        transparent = self.root / "transparent.png"
        native_strip(transparent, 1)
        opaque = self.root / "opaque.png"
        Image.new("RGB", (96, 96), "white").save(opaque)

        for source in (transparent, opaque):
            with self.subTest(source=source.name):
                result = subprocess.run(
                    [sys.executable, "-", str(SKILL_DIR), str(source)],
                    input=command,
                    cwd=self.root,
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
                if source == transparent:
                    self.assertEqual(result.returncode, 0, result.stderr)
                else:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("no encoded alpha channel", result.stderr)

    def test_prepare_requests_native_alpha_and_refuses_keyed_saved_work(self) -> None:
        """All paid request kinds ask for alpha; force cannot overwrite a keyed run."""
        run = self.root / "run"
        self.cli("prepare_pet_run.py", "--output-dir", run, "--pet-name", "Orchid")
        manifest = json.loads((run / "imagegen-jobs.json").read_text())
        for job in manifest["jobs"]:
            self.assertIs(job["tool_args"]["transparent_background"], True)
            if "repair_tool_args" in job:
                self.assertIs(job["repair_tool_args"]["transparent_background"], True)
        request_path = run / "pet_request.json"
        request = json.loads(request_path.read_text())
        self.assertEqual(request["background_mode"], "native_alpha")
        request["chroma_key"] = {"hex": "#FF00FF"}
        request_path.write_text(json.dumps(request))
        before = {path: path.read_bytes() for path in run.rglob("*") if path.is_file()}
        self.cli("prepare_pet_run.py", "--output-dir", run, "--force", succeeds=False)
        self.assertEqual(
            {path: path.read_bytes() for path in run.rglob("*") if path.is_file()}, before
        )

    def test_extraction_validates_actual_alpha_and_preserves_every_source(self) -> None:
        """Reject opaque or empty art without changing valid RGBA or palette sources."""
        cases = (
            ("rgba", True),
            ("palette", True),
            ("visible-corner", False),
            ("rgb", False),
            ("opaque", False),
            ("empty", False),
        )
        for kind, accepted in cases:
            with self.subTest(kind=kind):
                run = self.root / kind
                source = run / "decoded/idle.png"
                native_strip(source, 6)
                with Image.open(source) as opened:
                    image = opened.convert("RGBA")
                if kind == "palette":
                    image = Image.new("P", image.size, 0)
                    image.putpalette([0, 0, 0, 255, 0, 255] + [0] * 762)
                    for index in range(6):
                        ImageDraw.Draw(image).rectangle(
                            (index * 96 + 30, 24, index * 96 + 65, 67), fill=1
                        )
                    image.save(source, transparency=0)
                else:
                    if kind == "rgb":
                        image = image.convert("RGB")
                    elif kind == "opaque":
                        image.putalpha(255)
                    elif kind == "empty":
                        image.putalpha(0)
                    elif kind == "visible-corner":
                        image.putpixel((0, 0), (210, 40, 190, 255))
                    image.save(source)
                before = source.read_bytes()
                self.cli(
                    "extract_strip_frames.py",
                    "--decoded-dir",
                    source.parent,
                    "--output-dir",
                    run / "frames",
                    "--states",
                    "idle",
                    succeeds=accepted,
                )
                self.assertEqual(source.read_bytes(), before)
                self.assertEqual((run / "frames/idle/00.png").exists(), accepted)

    def test_cli_pipeline_preserves_native_colors_and_alpha_in_png_and_webp(self) -> None:
        """Extraction and both atlas encodings retain colors and alpha without key cleanup."""
        decoded, frames, final = (self.root / name for name in ("decoded", "frames", "final"))
        final.mkdir()
        for state, count in ROWS.items():
            native_strip(decoded / f"{state}.png", count)
        for state, count in (("look-cardinals", 4), ("look-row-9", 8), ("look-row-10", 8)):
            native_strip(decoded / f"{state}.png", count)
        originals = {p: p.read_bytes() for p in decoded.glob("*.png")}
        self.cli("extract_strip_frames.py", "--decoded-dir", decoded, "--output-dir", frames)
        self.cli("compose_atlas.py", "--frames-root", frames, "--output", final / "base.png")
        self.cli(
            "extract_cardinal_anchors.py",
            "--strip",
            decoded / "look-cardinals.png",
            "--output-dir",
            self.root / "anchors",
            "--json-out",
            self.root / "cardinals.json",
        )
        self.cli(
            "assemble_extended_atlas.py",
            "--base-atlas",
            final / "base.png",
            "--look-row-9",
            decoded / "look-row-9.png",
            "--neutral-cell",
            frames / "idle/00.png",
            "--registered-row-output",
            self.root / "row9.png",
            "--registration-manifest-output",
            self.root / "row9.json",
        )
        self.cli(
            "assemble_extended_atlas.py",
            "--base-atlas",
            final / "base.png",
            "--registered-row-9",
            self.root / "row9.png",
            "--row-9-registration",
            self.root / "row9.json",
            "--look-row-10",
            decoded / "look-row-10.png",
            "--neutral-cell",
            frames / "idle/00.png",
            "--output",
            final / "atlas.png",
            "--webp-output",
            final / "atlas.webp",
        )
        for suffix in ("png", "webp"):
            path = final / f"atlas.{suffix}"
            self.cli("validate_atlas.py", path, "--require-v2")
            with Image.open(path) as atlas:
                self.assertEqual(atlas.size, (1536, 2288))
                pixels = visible_pixels(atlas)
                self.assertTrue(set(COLORS).issubset(pixels))
                self.assertIn((210, 40, 190, 32), pixels)
                self.assertIn((220, 50, 200, 128), pixels)
        self.assertEqual({p: p.read_bytes() for p in originals}, originals)
        with Image.open(final / "atlas.png") as opened:
            damaged = opened.convert("RGBA")
        damaged.putpixel((0, 0), (255, 0, 255, 255))
        damaged.save(final / "opaque-corner.png")
        self.cli("validate_atlas.py", final / "opaque-corner.png", "--require-v2", succeeds=False)

    def test_extended_assembly_replaces_neutral_pixels_without_accumulating_alpha(self) -> None:
        """Reusing a neutral preserves its opacity; replacing it clears the previous silhouette."""
        base_path = self.root / "base.png"
        base = Image.new("RGBA", (1536, 2288), (0, 0, 0, 0))
        neutral = Image.new("RGBA", (192, 208), (0, 0, 0, 0))
        ImageDraw.Draw(neutral).rectangle((50, 30, 141, 177), fill=(220, 180, 120, 128))
        base.paste(neutral, (6 * 192, 0))
        base.save(base_path)
        replacement = Image.new("RGBA", (192, 208), (0, 0, 0, 0))
        ImageDraw.Draw(replacement).rectangle((80, 70, 111, 137), fill=(40, 160, 220, 96))
        replacement_path = self.root / "replacement.png"
        replacement.save(replacement_path)
        strip = self.root / "look-strip.png"
        native_strip(strip, 8)

        for name, expected, extra_args in (
            ("reassembled", neutral, ()),
            ("replaced", replacement, ("--neutral-cell", str(replacement_path))),
        ):
            with self.subTest(name=name):
                output = self.root / f"{name}.png"
                self.cli(
                    "assemble_extended_atlas.py",
                    "--base-atlas",
                    base_path,
                    "--look-row-9",
                    strip,
                    "--look-row-10",
                    strip,
                    "--output",
                    output,
                    *extra_args,
                )
                with Image.open(output) as atlas:
                    actual = atlas.crop((6 * 192, 0, 7 * 192, 208)).convert("RGBA")
                    self.assertEqual(actual.tobytes(), expected.tobytes())
                base_path = output

    def test_keyed_saved_input_is_rejected_without_output(self) -> None:
        """Native-looking pixels cannot silently reinterpret a recorded chroma-key run."""
        native_strip(self.root / "decoded/idle.png", 6)
        (self.root / "pet_request.json").write_text(json.dumps({"chroma_key": {"hex": "#FF00FF"}}))
        before = hashlib.sha256((self.root / "decoded/idle.png").read_bytes()).hexdigest()
        self.cli(
            "extract_strip_frames.py",
            "--decoded-dir",
            self.root / "decoded",
            "--output-dir",
            self.root / "frames",
            "--states",
            "idle",
            succeeds=False,
        )
        self.assertFalse((self.root / "frames").exists())
        self.assertEqual(
            hashlib.sha256((self.root / "decoded/idle.png").read_bytes()).hexdigest(), before
        )


if __name__ == "__main__":
    unittest.main()
