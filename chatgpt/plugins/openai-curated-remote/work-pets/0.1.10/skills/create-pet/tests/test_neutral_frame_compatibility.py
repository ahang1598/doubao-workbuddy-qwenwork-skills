import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
CELL_WIDTH = 192
CELL_HEIGHT = 208
COLUMNS = 8
STANDARD_ROWS = 9
EXTENDED_ROWS = 11
FRAME_COUNTS = (6, 8, 8, 4, 5, 8, 6, 6, 6, 8, 8)
NEUTRAL_FRAME = (0, 6)


class NeutralFrameCompatibilityTest(unittest.TestCase):
    def run_script(self, name: str, *arguments: str) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / name), *arguments],
            capture_output=True,
            check=False,
            text=True,
        )
        self.assertEqual(result.returncode, 0, msg=result.stdout + result.stderr)
        return result

    def make_atlas(self, path: Path, *, include_neutral: bool) -> Image.Image:
        atlas = Image.new("RGBA", (COLUMNS * CELL_WIDTH, EXTENDED_ROWS * CELL_HEIGHT), (0, 0, 0, 0))
        draw = ImageDraw.Draw(atlas)
        for row, frame_count in enumerate(FRAME_COUNTS):
            for column in range(frame_count):
                left = column * CELL_WIDTH
                top = row * CELL_HEIGHT
                draw.rectangle(
                    (left + 40, top + 20, left + 150, top + 195),
                    fill=(40 + row * 10, 90 + column * 5, 130, 255),
                )
        if include_neutral:
            left = NEUTRAL_FRAME[1] * CELL_WIDTH
            draw.rectangle((left + 40, 14, left + 151, 193), fill=(220, 180, 120, 255))
        atlas.save(path)
        return atlas

    def test_web_assembly_creates_the_desktop_neutral_frame(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            base_path = root / "base.png"
            neutral_path = root / "neutral.png"
            row_9_path = root / "look-row-9.png"
            row_10_path = root / "look-row-10.png"
            registered_path = root / "registered-row-9.png"
            registration_path = root / "row-9-registration.json"
            output_path = root / "extended.png"
            manifest_path = root / "manifest.json"
            contact_path = root / "contact.png"
            directions_path = root / "directions.png"

            base = self.make_atlas(root / "complete-base.png", include_neutral=False)
            base.crop((0, 0, COLUMNS * CELL_WIDTH, STANDARD_ROWS * CELL_HEIGHT)).save(base_path)
            neutral = Image.new("RGBA", (CELL_WIDTH, CELL_HEIGHT), (0, 0, 0, 0))
            ImageDraw.Draw(neutral).rectangle((40, 14, 151, 193), fill=(220, 180, 120, 255))
            neutral.save(neutral_path)

            for path, height in ((row_9_path, 500), (row_10_path, 520)):
                strip = Image.new("RGBA", (2176, 724), (0, 0, 0, 0))
                draw = ImageDraw.Draw(strip)
                for index in range(COLUMNS):
                    left = index * (strip.width // COLUMNS) + 64
                    draw.rectangle(
                        (left, 650 - height, left + 140, 649),
                        fill=(20 + index, 40, 80, 255),
                    )
                strip.save(path)

            self.run_script(
                "assemble_extended_atlas.py",
                "--base-atlas",
                str(base_path),
                "--look-row-9",
                str(row_9_path),
                "--neutral-cell",
                str(neutral_path),
                "--registered-row-output",
                str(registered_path),
                "--registration-manifest-output",
                str(registration_path),
            )
            self.run_script(
                "assemble_extended_atlas.py",
                "--base-atlas",
                str(base_path),
                "--registered-row-9",
                str(registered_path),
                "--row-9-registration",
                str(registration_path),
                "--look-row-10",
                str(row_10_path),
                "--neutral-cell",
                str(neutral_path),
                "--output",
                str(output_path),
                "--manifest-output",
                str(manifest_path),
            )

            with Image.open(output_path) as atlas:
                neutral_cell = atlas.crop((6 * CELL_WIDTH, 0, 7 * CELL_WIDTH, CELL_HEIGHT))
                self.assertEqual(neutral_cell.convert("RGBA").tobytes(), neutral.tobytes())
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(
                manifest["spritesheetLayout"]["neutralLookFrame"],
                {"rowIndex": 0, "columnIndex": 6},
            )

            validation = self.run_script(
                "validate_atlas.py",
                str(output_path),
                "--require-v2",
            )
            self.assertTrue(json.loads(validation.stdout)["ok"])
            self.run_script(
                "make_contact_sheet.py", str(output_path), "--output", str(contact_path)
            )
            self.run_script(
                "make_direction_qa_sheet.py", str(output_path), "--output", str(directions_path)
            )
            self.assertTrue(contact_path.is_file())
            self.assertTrue(directions_path.is_file())

    def test_existing_web_sheets_remain_valid_but_other_padding_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            atlas_path = root / "legacy-web-atlas.png"
            directions_path = root / "legacy-directions.png"
            atlas = self.make_atlas(atlas_path, include_neutral=False)

            validation = self.run_script(
                "validate_atlas.py",
                str(atlas_path),
                "--require-v2",
            )
            self.assertTrue(json.loads(validation.stdout)["ok"])
            self.run_script(
                "make_direction_qa_sheet.py", str(atlas_path), "--output", str(directions_path)
            )
            self.assertTrue(directions_path.is_file())

            ImageDraw.Draw(atlas).rectangle(
                (7 * CELL_WIDTH + 40, 20, 7 * CELL_WIDTH + 150, 195),
                fill=(220, 180, 120, 255),
            )
            atlas.save(atlas_path)
            rejected = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "validate_atlas.py"),
                    str(atlas_path),
                    "--require-v2",
                ],
                capture_output=True,
                check=False,
                text=True,
            )
            self.assertNotEqual(rejected.returncode, 0)
            self.assertTrue(
                any(
                    "row 0 unused column 7" in error
                    for error in json.loads(rejected.stdout)["errors"]
                )
            )

    def test_desktop_transparent_rgb_is_normalized_before_validation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source_path = root / "desktop-atlas.png"
            cleaned_path = root / "normalized-atlas.png"
            atlas = self.make_atlas(source_path, include_neutral=True)
            atlas.putpixel((0, 0), (17, 31, 43, 0))
            atlas.save(source_path)

            report = self.run_script(
                "despill_chroma_edges.py",
                str(source_path),
                "--output",
                str(cleaned_path),
                "--chroma-key",
                "#FF00FF",
            )
            self.assertTrue(json.loads(report.stdout)["ok"])
            with Image.open(cleaned_path) as cleaned:
                self.assertEqual(cleaned.getpixel((0, 0)), (0, 0, 0, 0))
                self.assertEqual(cleaned.getchannel("A").tobytes(), atlas.getchannel("A").tobytes())

            validation = self.run_script(
                "validate_atlas.py",
                str(cleaned_path),
                "--require-v2",
            )
            self.assertTrue(json.loads(validation.stdout)["ok"])


if __name__ == "__main__":
    unittest.main()
