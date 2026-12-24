from __future__ import annotations
import copy
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
import math
import struct

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts"))
from audio_manifest_adapter import build_case, build_manifest, finalize_manifest, DEFAULT_NARRATOR_VOICE
from generate_production_artifacts import build_outputs, load_audio_manifest, load_namecards, load_bgm_asset
from overlay_layout import SUBTITLE_STYLE, measure_subtitle, subtitle_display_text, validate_cards
from generate_overlay_audit import expected_samples, canonical_digest, digest, mask_bbox
from validate_overlay_screenshots import inspect as inspect_overlay
from validate_preproduction_package import validate
from audio_quality import inspect_audio
from validate_video import inspect_video


def base_package() -> dict:
    md = (ROOT/"references/preproduction-package.md").read_text(encoding="utf-8")
    return json.loads(re.search(r"```json\n(.*?)```", md, re.S).group(1))


def locked_package() -> dict:
    package = base_package()
    package["production_notes"]["locked_text"] = True
    return package


def audio_payload(package: dict) -> dict:
    return {"schema": "HISTORY_COMIC_AUDIO_MANIFEST", "assets": [{"type": "narration", "shot_id": shot["id"], "text": shot["narration"], "voice_id": DEFAULT_NARRATOR_VOICE, "output": f"public/narration/{shot['id']}.mp3", "duration_seconds": 2.1} for scene in package["scenes"] for shot in scene["shots"] if shot["narration"]]}


def write_wave(path: Path, silent: bool = False, duration: float = 1) -> None:
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1); audio.setsampwidth(2); audio.setframerate(24000)
        audio.writeframes(b"".join(struct.pack("<h", 0 if silent else int(4000*math.sin(2*math.pi*440*i/24000))) for i in range(int(duration*24000))))


class ProtocolTests(unittest.TestCase):
    def test_public_search_route_has_no_missing_skill_dependency(self):
        docs = [ROOT/"MODULE.md", *sorted((ROOT/"references").glob("*.md"))]
        obsolete_name = "search" + "-guide"
        for path in docs:
            self.assertNotIn(obsolete_name, path.read_text(encoding="utf-8"), str(path))
        for relative in ("MODULE.md", "references/runtime-prerequisites.md", "references/preproduction-workflow.md"):
            text = (ROOT/relative).read_text(encoding="utf-8")
            self.assertIn("general_search", text, relative)
            self.assertIn("web_fetch", text, relative)
    def test_document_example_valid_draft(self):
        errors,warnings,stats = validate(base_package())
        self.assertEqual([],errors); self.assertTrue(warnings); self.assertNotIn("dialogue_count",stats)
        self.assertTrue(all("dialogues" not in shot for scene in base_package()["scenes"] for shot in scene["shots"]))
    def test_missing_facial_anchors_only_warns_but_stays_valid(self):
        legacy=base_package()
        for character in legacy["characters"]:
            for field in ("face_shape","eyes_brows","nose_mouth","facial_hair","skin_marks"):
                character["identity_anchors"].pop(field,None)
        errors,warnings,stats = validate(legacy)
        self.assertEqual([],errors)
        self.assertTrue(any("structured facial anchors" in w for w in warnings))
        self.assertEqual(0.0,stats["facial_anchor_coverage"])
    def test_structured_facial_anchors_are_accepted_and_covered(self):
        package=base_package()
        profiles=[
            {"face_shape":"长方脸、下颌方正","eyes_brows":"浓短眉、细长上挑眼、眉眼距近","nose_mouth":"高挺窄鼻梁、薄唇","facial_hair":"上唇短八字、下颌山羊胡","skin_marks":"偏黄肤色、额头浅横纹"},
            {"face_shape":"圆脸、下颌圆润、颧骨平","eyes_brows":"淡平眉、圆眼微凸、眉眼距宽","nose_mouth":"短阔鼻、厚唇","facial_hair":"络腮短须","skin_marks":"白净、左眉一颗黑痣"},
        ]
        for character,profile in zip(package["characters"],profiles):
            character["identity_anchors"].update(profile)
        errors,warnings,stats=validate(package)
        self.assertEqual([],errors)
        self.assertFalse(any("structured facial anchors" in w for w in warnings))
        self.assertEqual(1.0,stats["facial_anchor_coverage"])
    def test_lookalike_characters_are_rejected(self):
        package=base_package()
        same_anchors={
            "face_shape":"方脸","eyes_brows":"浓眉大眼","nose_mouth":"高鼻薄唇","facial_hair":"短须",
            "skin_marks":"白净","body":"中等身材","hair_or_headwear":"束发戴冠","costume_identity":"官服",
        }
        for character in package["characters"]:
            character["identity_anchors"].update(same_anchors)
        errors,_,_=validate(package)
        self.assertTrue(any("identical distinction anchors" in e for e in errors))
    def test_blank_or_unknown_facial_anchor_is_rejected(self):
        package=base_package()
        package["characters"][0]["identity_anchors"]["face_shape"]=" "
        self.assertTrue(any("face_shape" in e for e in validate(package)[0]))
        other=base_package()
        other["characters"][0]["identity_anchors"]["unknown_facial"]="x"
        self.assertTrue(any("unsupported fields" in e for e in validate(other)[0]))
    def test_locked_required_only_in_production(self):
        self.assertEqual([],validate(base_package())[0])
        self.assertTrue(any("locked" in e for e in validate(base_package(), require_locked=True)[0]))
        self.assertEqual([],validate(locked_package(), require_locked=True)[0])
    def test_lock_must_be_boolean(self):
        p=base_package(); p["production_notes"]["locked_text"]="true"
        self.assertTrue(validate(p)[0])
    def test_dialogue_fields_rejected_in_first_step(self):
        for locked in (False, True):
            for value in ([], [{"id":"dialogue-001","speaker_id":"character-zhao-messenger","text":"快来救援"}]):
                p=base_package(); p["production_notes"]["locked_text"]=locked
                p["scenes"][0]["shots"][0]["dialogues"]=value
                errors=validate(p)[0]
                self.assertTrue(any("unsupported fields: dialogues" in e for e in errors))
                with self.assertRaises(ValueError): build_case(p,{})
                with self.assertRaises(ValueError): build_outputs(p,{},None)
    def test_first_step_narration_only_contract(self):
        for relative in ("MODULE.md", "references/preproduction-workflow.md", "references/preproduction-package.md", "references/narration-discipline.md"):
            text=(ROOT/relative).read_text(encoding="utf-8")
            self.assertIn("第一步",text,relative)
            self.assertIn("不先写",text,relative)
            self.assertNotIn("兼容旧",text,relative)
        package=base_package()
        for scene in package["scenes"]:
            for shot in scene["shots"]:
                self.assertNotIn("dialogues",shot)
        _,props,_=build_outputs(locked_package(),{},None)
        self.assertTrue(all(s["speechMode"] in {"narration","silent"} for s in props["shots"]))
    def test_mode_conflict_rejected(self):
        p=base_package(); p["scenes"][0]["shots"][0]["silent_reason"]="停顿"
        self.assertTrue(any("exactly one" in e for e in validate(p)[0]))
    def test_implicit_previous_requires_null_source(self):
        p=base_package(); p["scenes"][0]["shots"][-1]["reuse_source_id"]="scene-001-shot-02"
        self.assertTrue(validate(p)[0])
    def test_case_unique_narrator_and_new_voice(self):
        case=build_case(locked_package(),{})
        self.assertEqual(1,len(case["roles"]))
        self.assertEqual("narrator",case["roles"][0]["role_id"])
        self.assertEqual(DEFAULT_NARRATOR_VOICE,case["roles"][0]["voice_id"])
        self.assertEqual([s["narration"] for s in locked_package()["scenes"][0]["shots"] if s["narration"]],[l["text"] for l in case["roles"][0]["lines"]])
    def test_case_draft_and_role_voice_rejected(self):
        with self.assertRaises(ValueError): build_case(base_package(),{})
        with self.assertRaises(ValueError): build_case(locked_package(),{"character-zhao-messenger":"x"})
    def test_direct_sound_case_rejects_roles(self):
        from sound_workflow_case import PlanValidator
        PlanValidator().validate(build_case(locked_package(), {}))
        p=build_case(locked_package(), {}); p["roles"][0]["role_id"]="character"
        with self.assertRaises(ValueError): PlanValidator().validate(p)
        p=build_case(locked_package(), {}); p["roles"].append(copy.deepcopy(p["roles"][0]))
        with self.assertRaises(ValueError): PlanValidator().validate(p)
    @unittest.skipUnless(shutil.which("ffmpeg"),"ffmpeg required")
    def test_finalize_full_audio_quality_and_voice(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); write_wave(root/"test.wav")
            manifest={"schema":"HISTORY_COMIC_AUDIO_MANIFEST","assets":[{"type":"narration","shot_id":"s","text":"测试旁白","voice_id":DEFAULT_NARRATOR_VOICE,"output":"test.wav"}]}
            result=finalize_manifest(manifest,root)
            self.assertTrue(result["assets"][0]["quality"]["valid"])
            self.assertEqual(1.0,result["assets"][0]["duration_seconds"])
            write_wave(root/"test.wav",True)
            with self.assertRaises(ValueError): finalize_manifest(manifest,root)
    def test_namecard_layout_2_to_5(self):
        from overlay_layout import card_bbox
        for name in ("韩信","蔺相如","赵国使者","赵国小随从"):
            card={"characterId":"x","name":name,"x":120,"y":280,"delayFrames":0,"fadeInFrames":0,"holdFrames":1,"fadeOutFrames":0}
            self.assertEqual(10+len(name)*36,card_bbox(card)[3])
            validate_cards([card],10,None)
    def test_package_numeric_finite(self):
        p=base_package(); p["scenes"][0]["shots"][0]["duration_seconds"]=float("nan")
        self.assertTrue(validate(p)[0])
    def test_audio_adapter_exact_manifest(self):
        p=locked_package(); case=build_case(p,{})
        result={"assets":[{"line_id":l["line_id"],"status_code":0,"audio_url":"https://example.com/audio.mp3","voice_id":DEFAULT_NARRATOR_VOICE} for l in case["roles"][0]["lines"]]}
        manifest=build_manifest(p,result)
        self.assertEqual(["narration","narration","timing_only"],[a["type"] for a in manifest["assets"]])
    def test_subtitle_punctuation_preserves_audio(self):
        self.assertEqual("韩信 出发 now",subtitle_display_text("韩信，出发！now..."))
    def test_subtitle_width_rejects_long_text(self):
        with self.assertRaisesRegex(ValueError,"width"): measure_subtitle("汉"*50)
        self.assertLess(measure_subtitle("使者向齐国求援")["bbox"][2],1680)
    def test_punctuation_only_subtitle_rejected(self):
        with self.assertRaises(ValueError): measure_subtitle(subtitle_display_text("！！！"))
    def test_audio_retime_and_reuse_image(self):
        p=locked_package()
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"audio.json"; path.write_text(json.dumps(audio_payload(p)))
            audio,schema=load_audio_manifest(path,p)
            m,props,rows=build_outputs(p,audio,schema,retime_to_audio=True)
        self.assertEqual("audio_retimed",m["timing"]["mode"])
        self.assertEqual(rows[1]["image_path"],rows[2]["image_path"])
        self.assertNotIn("dialogueBubbleStyle",props)
        self.assertNotIn("dialogues",props["shots"][0])
        self.assertEqual(sum(r["duration_frames"] for r in rows),props["composition"]["durationInFrames"])
    def test_retime_rejects_missing_audio(self):
        with self.assertRaisesRegex(ValueError,"missing speech"): build_outputs(locked_package(),{},None,retime_to_audio=True)
    def test_bgm_asset_validation(self):
        with tempfile.TemporaryDirectory() as temp:
            good=Path(temp)/"bgm.json"
            good.write_text(json.dumps({"schema":"HISTORY_COMIC_BGM_ASSET","bgm":{"bgmId":"bgm_1","name":"测试曲","src":"public/bgm/bgm_1.mp3"},"mix":{"volume":0.18,"loop":True,"fadeInFrames":30,"fadeOutFrames":45}}),encoding="utf-8")
            track=load_bgm_asset(good)
            self.assertEqual("public/bgm/bgm_1.mp3",track["src"])
            self.assertEqual(0.18,track["volume"])
            self.assertTrue(track["loop"])
            bad=Path(temp)/"bad.json"
            bad.write_text(json.dumps({"schema":"HISTORY_COMIC_BGM_ASSET","bgm":{"src":"public/bgm/x.mp3"},"mix":{"volume":0.9,"loop":True,"fadeInFrames":0,"fadeOutFrames":0}}),encoding="utf-8")
            with self.assertRaises(ValueError): load_bgm_asset(bad)
            missing=Path(temp)/"missing.json"
            missing.write_text(json.dumps({"schema":"HISTORY_COMIC_BGM_ASSET","bgm":{},"mix":{"volume":0.2,"loop":True,"fadeInFrames":0,"fadeOutFrames":0}}),encoding="utf-8")
            with self.assertRaises(ValueError): load_bgm_asset(missing)
            self.assertIsNone(load_bgm_asset(None))
    def test_build_outputs_bgm_optional_and_manifest_sync(self):
        package=locked_package()
        _,props_without_bgm,_=build_outputs(package,{},None)
        self.assertNotIn("bgm",props_without_bgm)
        track={"bgmId":"bgm_1","name":"测试曲","src":"public/bgm/bgm_1.mp3","volume":0.18,"loop":True,"fadeInFrames":30,"fadeOutFrames":45}
        manifest,props_with_bgm,_=build_outputs(package,{},None,bgm_track=track)
        self.assertEqual(track,props_with_bgm["bgm"])
        self.assertEqual(track,manifest["bgm"])
    def test_role_audio_manifest_rejected(self):
        p=locked_package(); payload=audio_payload(p); payload["assets"][0]["type"]="dialogue"
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"a.json"; path.write_text(json.dumps(payload))
            with self.assertRaises(ValueError): load_audio_manifest(path,p)
    def test_narrator_voice_must_be_consistent(self):
        p=locked_package(); payload=audio_payload(p); payload["assets"][1]["voice_id"]="other"
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"a.json"; path.write_text(json.dumps(payload))
            with self.assertRaises(ValueError): load_audio_manifest(path,p)
    def test_namecard_exceeds_shot(self):
        card={"characterId":"x","name":"韩信","x":100,"y":100,"delayFrames":0,"fadeInFrames":6,"holdFrames":75,"fadeOutFrames":8}
        with self.assertRaisesRegex(ValueError,"exceeds"): validate_cards([card],60,None)
    def test_namecard_outside_frame(self):
        card={"characterId":"x","name":"韩信","x":1900,"y":100,"delayFrames":0,"fadeInFrames":0,"holdFrames":1,"fadeOutFrames":0}
        with self.assertRaisesRegex(ValueError,"outside"): validate_cards([card],10,None)
    def test_namecard_overlaps_subtitle(self):
        card={"characterId":"x","name":"韩信","x":930,"y":930,"delayFrames":0,"fadeInFrames":0,"holdFrames":1,"fadeOutFrames":0}
        with self.assertRaisesRegex(ValueError,"overlaps"): validate_cards([card],10,measure_subtitle("请求援兵"))
    def test_same_shot_namecards_must_be_sequential(self):
        a={"characterId":"x","name":"韩信","x":100,"y":100,"delayFrames":0,"fadeInFrames":0,"holdFrames":5,"fadeOutFrames":0}; b={**a,"characterId":"y","x":200}
        with self.assertRaises(ValueError): validate_cards([a,b],10,None)
        b["delayFrames"]=5; validate_cards([a,b],10,None)
    def test_namecard_timing_no_float_truncation(self):
        p=locked_package()
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"n.json"; path.write_text(json.dumps({"schema":"HISTORY_COMIC_NAMECARDS","entries":[{"character_id":"character-zhao-messenger","shot_id":"scene-001-shot-01","x":120,"y":280,"delay_frames":0.5}]}))
            with self.assertRaises(ValueError): load_namecards(path,p)
    def test_audit_coverage_all_subtitles_silent_and_cards(self):
        _,props,_=build_outputs(locked_package(),{},None)
        self.assertEqual(3,len(expected_samples(props)))
    def test_overlay_pending_cannot_pass(self):
        from PIL import Image,ImageDraw
        _,props,_=build_outputs(locked_package(),{},None)
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); entries=[]
            for sample in expected_samples(props):
                normal=root/(sample["id"]+".png"); Image.new("RGB",(1920,1080),"gray").save(normal)
                mask=root/(sample["id"]+"-mask.png"); image=Image.new("RGB",(1920,1080),"black")
                if sample["kind"]=="narration": ImageDraw.Draw(image).rectangle([700,940,1200,990],fill="white")
                image.save(mask)
                entry={**sample,"screenshot":normal.name,"mask":mask.name,"screenshot_sha256":digest(normal),"mask_sha256":digest(mask),"bbox":mask_bbox(mask),"measurement_source":"rendered-subtitle-mask","line_count":1,"review":{"status":"pending"}}
                entries.append(entry)
            audit={"schema":"HISTORY_COMIC_OVERLAY_AUDIT","version":2,"props_sha256":canonical_digest(props),"entries":entries}
            result=inspect_overlay(props,audit,root)
            self.assertTrue(result["automatic_valid"]); self.assertFalse(result["valid"])
            entries[0]["bbox"]=[0,0,1,1]
            self.assertFalse(inspect_overlay(props,audit,root)["automatic_valid"])
    def test_audit_hash_rejects_stale_props(self):
        _,props,_=build_outputs(locked_package(),{},None)
        audit={"schema":"HISTORY_COMIC_OVERLAY_AUDIT","version":2,"props_sha256":"wrong","entries":[]}
        self.assertFalse(inspect_overlay(props,audit,Path("."))["automatic_valid"])
    def test_overlay_rejects_old_self_reported_booleans(self):
        _,props,_=build_outputs(locked_package(),{},None)
        old={"schema":"HISTORY_COMIC_OVERLAY_AUDIT","entries":[{"occludes_face":False,"occludes_namecard":False,"occludes_key_object":False}]}
        self.assertFalse(inspect_overlay(props,old,Path("."))["valid"])
    def test_case_manifest_extra_or_changed_text_rejected(self):
        p=locked_package(); case=build_case(p,{})
        result={"assets":[{"line_id":l["line_id"],"status_code":0,"audio_url":"https://example.com/a.mp3","voice_id":DEFAULT_NARRATOR_VOICE,"text":l["text"]} for l in case["roles"][0]["lines"]]}
        result["assets"][0]["text"]="changed"
        with self.assertRaises(ValueError): build_manifest(p,result)
        result["assets"][0]["text"]=case["roles"][0]["lines"][0]["text"]
        result["assets"].append({**result["assets"][0],"line_id":"unexpected"})
        with self.assertRaises(ValueError): build_manifest(p,result)
    @unittest.skipUnless(shutil.which("ffmpeg"),"ffmpeg required")
    def test_audio_quality_tone_and_silence(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"a.wav"; write_wave(path)
            self.assertTrue(inspect_audio(path)["valid"])
            write_wave(path,True)
            self.assertFalse(inspect_audio(path)["valid"])
    @unittest.skipUnless(shutil.which("ffmpeg"),"ffmpeg required")
    def test_video_black_and_duration_fail(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); audio=root/"a.wav"; write_wave(audio)
            path=root/"black.mp4"
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=c=black:s=320x180:r=30:d=1","-i",str(audio),"-c:v","libx264","-c:a","aac","-shortest",str(path)],check=True)
            result=inspect_video(path,None,320,180,30)
            self.assertFalse(result["valid"]); self.assertTrue(result["black_intervals"])
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=c=red:s=320x180:r=30:d=1","-i",str(audio),"-c:v","libx264","-c:a","aac","-shortest",str(root/"red.mp4")],check=True)
            props={"schema":"HISTORY_COMIC_REMOTION_PROPS","composition":{"durationInFrames":90,"fps":30},"shots":[{"from":0,"durationInFrames":90,"spokenSegments":[]}]}
            result=inspect_video(root/"red.mp4",props,320,180,30)
            self.assertTrue(any("timeline" in e for e in result["errors"]))

if __name__ == "__main__":
    unittest.main()
