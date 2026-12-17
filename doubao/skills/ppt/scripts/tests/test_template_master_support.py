"""Tests for Lark Slides <masters> parsing, layoutId preservation, readback & non-blocking advisory."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
import xml.etree.ElementTree as ET

import pytest

from scripts.template import parse_template as pt
from scripts.template import template_authoring_plan as tap
from scripts.template import template_layout_contract as tlc
from scripts.template import template_master_index as tmi
from scripts.template import template_publish as tp
from scripts.template import template_reuse as tr
from scripts.template.initial_blank import initial_blank_target


SAMPLE_MASTER_XML = """<masters xmlns="https://www.larkoffice.com/sml/2.0">
  <master id="mNN">
    <style><fill><fillColor color="rgba(255, 255, 255, 1)"/></fill></style>
    <data>
      <img src="tok_master_bg" width="960" height="540" topLeftX="0" topLeftY="0"/>
    </data>
  </master>
  <layout id="lNN" masterId="mNN">
    <style><fill><fillColor color="rgba(255, 255, 255, 1)"/></fill></style>
    <data>
      <shape type="rect" width="960" height="540" topLeftX="0" topLeftY="0">
        <fill><fillImg src="tok_layout_wash" alpha="0.2"/></fill>
        <content><p/></content>
      </shape>
      <shape type="text" width="600" height="80" topLeftX="60" topLeftY="40" placeholder="true">
        <content textType="headline"><p><span>单击此处编辑母版标题样式</span></p></content>
      </shape>
    </data>
  </layout>
  <layout id="lBlank" masterId="mEmpty">
    <style><fill><fillColor color="rgba(255, 255, 255, 1)"/></fill></style>
    <data/>
  </layout>
</masters>"""


def test_parse_masters_xml_summarizes_visuals_placeholders_and_tokens():
    slides_meta = [
        {"slide_num": 1, "layout_id": "lNN"},
        {"slide_num": 2, "layout_id": "lNN"},
        {"slide_num": 3, "layout_id": "lBlank"},
    ]
    idx = tmi.parse_masters_xml(SAMPLE_MASTER_XML, slides_meta)
    assert idx["available"] is True
    assert idx["masters_count"] == 1
    assert idx["layouts_count"] == 2
    assert idx["slide_layout_map"] == {"1": "lNN", "2": "lNN", "3": "lBlank"}
    assert set(idx["image_tokens"]) == {"tok_master_bg", "tok_layout_wash"}

    layouts = {lay["id"]: lay for lay in idx["layouts"]}
    assert layouts["lNN"]["used_by_slides"] == [1, 2]
    assert layouts["lNN"]["static_count"] == 1
    assert layouts["lNN"]["placeholder_count"] == 1
    assert layouts["lNN"]["effective_has_visuals"] is True
    assert layouts["lBlank"]["effective_has_visuals"] is False


def test_parse_masters_xml_extracts_highlighted_nav_and_top_band_bottom_y():
    nav_master_xml = """<masters xmlns="https://www.larkoffice.com/sml/2.0">
      <master id="mNav"><style/><data/></master>
      <layout id="lSec2" masterId="mNav">
        <style/>
        <data>
          <group>
            <shape type="custom" width="1440" height="63.3" topLeftX="0" topLeftY="15.4">
              <fill><fillColor color="rgba(234, 234, 234, 1)"/></fill>
            </shape>
            <shape type="text" width="120" height="26" topLeftX="80" topLeftY="33">
              <content><p><span color="rgba(16, 15, 13, 1)">研究背景</span></p></content>
            </shape>
            <shape type="text" width="120" height="26" topLeftX="240" topLeftY="33">
              <content><p><span color="rgba(146, 0, 17, 1)">文献综述</span></p></content>
            </shape>
            <shape type="text" width="120" height="26" topLeftX="400" topLeftY="33">
              <content><p><span color="rgba(16, 15, 13, 1)">研究方法</span></p></content>
            </shape>
            <shape type="text" width="120" height="26" topLeftX="560" topLeftY="33">
              <content><p><span color="rgba(16, 15, 13, 1)">研究结论</span></p></content>
            </shape>
          </group>
        </data>
      </layout>
    </masters>"""
    idx = tmi.parse_masters_xml(nav_master_xml, canvas_h=810)
    lay = idx["layouts"][0]
    assert lay["highlighted_static_texts"] == ["文献综述"]
    assert lay["effective_top_band_bottom_y"] == pytest.approx(78.7)


def test_fetch_full_xml_with_master_falls_back_when_include_master_flag_unknown(tmp_path, monkeypatch):
    full_xml = (
        '<presentation xmlns="https://www.larkoffice.com/sml/2.0" width="960" height="540">'
        '<slide id="p1" layoutId="lNN"><data><shape id="s1" type="text"><content><p>封面</p></content></shape></data></slide>'
        '<slide id="p2" layoutId="lBlank"><data><shape id="s2" type="text"><content><p>正文</p></content></shape></data></slide>'
        '</presentation>'
    )
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        if "--include-master" in cmd:
            err = json.dumps({
                "ok": False,
                "error": {
                    "subtype": "invalid_argument",
                    "params": [{"name": "--include-master", "reason": "unknown flag"}],
                },
            })
            return 1, err, "", False
        if cmd[:4] == ["lark-cli", "slides", "xml_presentations", "get"]:
            resp = json.dumps({
                "ok": True,
                "data": {
                    "master_xml": SAMPLE_MASTER_XML,
                    "xml_presentation": {"content": full_xml, "presentation_id": "D1", "revision_id": 3},
                },
            })
            return 0, resp, "", False
        raise AssertionError(f"unexpected cmd: {cmd}")

    monkeypatch.setattr(pt, "_run_with_retry", fake_run)
    split = pt._fetch_and_split_slides("D1", tmp_path, total_slides_hint=2)
    assert split["ok"] is True
    assert split["master_xml_path"] == "source-slides/masters.xml"
    assert (tmp_path / "source-slides" / "masters.xml").read_text(encoding="utf-8") == SAMPLE_MASTER_XML
    assert [s["layout_id"] for s in split["slides"]] == ["lNN", "lBlank"]
    s1_xml = (tmp_path / "source-slides" / "slide-01.xml").read_text(encoding="utf-8")
    assert 'layoutId="lNN"' in s1_xml
    assert len(calls) == 2


def test_skeleton_and_file_token_extraction_preserve_layout_id_and_master_tokens(tmp_path):
    src = tmp_path / "source-slides"
    src.mkdir()
    (src / "masters.xml").write_text(SAMPLE_MASTER_XML, encoding="utf-8")
    for n in range(1, 5):
        (src / f"slide-{n:02d}.xml").write_text(
            f'<slide xmlns="https://www.larkoffice.com/sml/2.0" id="p{n}" layoutId="lNN">'
            '<data>'
            '<shape id="hdr" type="rect" topLeftX="0" topLeftY="0" width="960" height="40">'
            '<fill><fillImg src="tok_hdr"/></fill><content/></shape>'
            f'<shape id="txt{n}" type="text" topLeftX="60" topLeftY="100" width="500" height="80">'
            f'<content><p><span>示例页 {n}</span></p></content></shape>'
            '</data></slide>',
            encoding="utf-8",
        )
    skels = pt._extract_content_skeletons(src, tmp_path / "manifest" / "content-skeletons", total_slides=4)
    skel_3 = (tmp_path / skels[3]).read_text(encoding="utf-8")
    root = ET.fromstring(skel_3.split("-->\n", 1)[1])
    assert root.get("layoutId") == "lNN"
    assert root.get("id") is None

    tokens = {row["file_token"]: row for row in pt._extract_file_tokens_from_source_slides(src)}
    assert tokens["tok_hdr"]["source"] == "template"
    assert tokens["tok_master_bg"] == {"file_token": "tok_master_bg", "used_in_slide_num": [], "source": "template_master"}
    assert tokens["tok_layout_wash"]["source"] == "template_master"

    inv = tr.inventory(src)
    assert inv["slides"][0]["layout_id"] == "lNN"


def test_purge_retains_first_page_layout_id_and_initial_blank_reuses_it(tmp_path, monkeypatch):
    seen_payloads = []

    def fake_run(cmd, cwd=None, **kwargs):
        if "+update-slide" in cmd:
            seen_payloads.append((Path(cwd) / ".empty-slide.xml").read_text(encoding="utf-8"))
        return 0, '{"ok": true}', "", False

    monkeypatch.setattr(pt, "_run_with_retry", fake_run)
    monkeypatch.setattr(pt, "_delete_single_slide_no_retry", lambda deck, sid, work, timeout=15: (sid, True, ""))

    res = pt._purge_deck_to_one_page("D1", ["p1", "p2"], tmp_path, first_layout_id="lNN")
    assert res["ok"] and res["cleared_first_page"]
    assert seen_payloads == ['<slide xmlns="https://www.larkoffice.com/sml/2.0" id="p1" layoutId="lNN"></slide>']

    blank_env = {
        "ok": True,
        "data": {
            "xml_presentation_id": "D1",
            "scope": "presentation",
            "xml_presentation": {
                "content": (
                    '<presentation id="D1" xmlns="https://www.larkoffice.com/sml/2.0" width="960" height="540">'
                    '<slide id="p1" layoutId="lNN"><data/></slide>'
                    '</presentation>'
                )
            },
        },
    }
    assert initial_blank_target(blank_env, "D1") == {"status": "reused", "slide_id": "p1"}


def test_payload_comparison_allows_omitted_readback_layout_id_but_flags_mismatch():
    payload = '<slide xmlns="https://www.larkoffice.com/sml/2.0" layoutId="lNN"><data><shape id="s1" type="text"><content><p>正文</p></content></shape></data></slide>'
    readback_omitted = '<slide id="p1"><data><shape id="r1" type="text"><content><p>正文</p></content></shape></data></slide>'
    readback_same = '<slide id="p1" layoutId="lNN"><data><shape id="r1" type="text"><content><p>正文</p></content></shape></data></slide>'
    readback_diff = '<slide id="p1" layoutId="lOther"><data><shape id="r1" type="text"><content><p>正文</p></content></shape></data></slide>'

    assert tp._payload_matches(payload, readback_omitted)
    assert tp._payload_matches(payload, readback_same)
    assert not tp._payload_matches(payload, readback_diff)


def test_publish_emits_non_blocking_advisory_when_layout_id_omitted(tmp_path):
    (tmp_path / "manifest").mkdir()
    (tmp_path / "manifest" / "masters-index.json").write_text(
        json.dumps(tmi.parse_masters_xml(SAMPLE_MASTER_XML, [{"slide_num": 1, "layout_id": "lNN"}])),
        encoding="utf-8",
    )
    src = tmp_path / "source-slides"
    src.mkdir()
    source_xml = src / "slide-01.xml"
    source_xml.write_text(
        '<slide xmlns="https://www.larkoffice.com/sml/2.0" id="src1" layoutId="lNN">'
        '<data><shape id="t" type="text" topLeftX="40" topLeftY="40" width="400" height="60">'
        '<content><p>源标题</p></content></shape></data></slide>',
        encoding="utf-8",
    )
    authored_no_lid = tmp_path / "authoring" / "slide-01.xml"
    authored_no_lid.parent.mkdir()
    authored_no_lid.write_text(
        '<slide xmlns="https://www.larkoffice.com/sml/2.0">'
        '<data><shape id="t" type="text" topLeftX="40" topLeftY="40" width="400" height="60">'
        '<content><p>新标题</p></content></shape></data></slide>',
        encoding="utf-8",
    )

    def runner(args, **kwargs):
        if args[:3] == ["lark-cli", "slides", "+update-slide"]:
            # Verify publisher never mutates authored XML behind the model's back.
            assert "layoutId" not in (kwargs.get("input") or "")
            return subprocess.CompletedProcess(
                args, 0, json.dumps({"ok": True, "data": {"slide_id": "S1", "xml_presentation_id": "D1"}}), ""
            )
        if args[:3] == ["lark-cli", "slides", "+xml-get"] and "--slide-id" in args:
            out_rel = args[args.index("--output") + 1]
            (Path(kwargs["cwd"]) / out_rel).write_text(
                '<slide id="S1"><data><shape id="t" type="text" topLeftX="40" topLeftY="40" width="400" height="60">'
                '<content><p>新标题</p></content></shape></data></slide>',
                encoding="utf-8",
            )
            return subprocess.CompletedProcess(
                args,
                0,
                json.dumps({
                    "ok": True,
                    "data": {"xml_presentation_id": "D1", "slide_id": "S1", "scope": "slide", "content_saved": True},
                }),
                "",
            )
        raise AssertionError(f"unexpected subprocess call: {args}")

    res = tp.publish(
        presentation="D1",
        xml=authored_no_lid,
        page=1,
        mode="fixed_template",
        work_dir=tmp_path,
        source=source_xml,
        slide_id="S1",
        link="L4",
        no_lint=True,
        validation_policy="strict",
        runner=runner,
    )
    assert res["ok"] is True and res["status"] == "published"
    adv = res["master_layout_advisory"]
    assert adv["status"] == "layout_id_omitted" and adv["blocking"] is False
    assert adv["source_layout_id"] == "lNN"
    assert "lNN" in adv["available_layout_ids"]

    # When layoutId IS present, no advisory is emitted AND single-slide readback without layoutId still passes strict check.
    authored_with_lid = tmp_path / "authoring" / "slide-02.xml"
    authored_with_lid.write_text(
        '<slide xmlns="https://www.larkoffice.com/sml/2.0" layoutId="lNN">'
        '<data><shape id="t" type="text" topLeftX="40" topLeftY="40" width="400" height="60">'
        '<content><p>第二页</p></content></shape></data></slide>',
        encoding="utf-8",
    )

    def runner2(args, **kwargs):
        if args[:3] == ["lark-cli", "slides", "+add-slide"]:
            assert 'layoutId="lNN"' in (kwargs.get("input") or "")
            return subprocess.CompletedProcess(
                args, 0, json.dumps({"ok": True, "data": {"slide_id": "S2", "xml_presentation_id": "D1"}}), ""
            )
        if args[:3] == ["lark-cli", "slides", "+xml-get"] and "--slide-id" in args:
            out_rel = args[args.index("--output") + 1]
            (Path(kwargs["cwd"]) / out_rel).write_text(
                '<slide id="S2"><data><shape id="t" type="text" topLeftX="40" topLeftY="40" width="400" height="60">'
                '<content><p>第二页</p></content></shape></data></slide>',
                encoding="utf-8",
            )
            return subprocess.CompletedProcess(
                args,
                0,
                json.dumps({
                    "ok": True,
                    "data": {"xml_presentation_id": "D1", "slide_id": "S2", "scope": "slide", "content_saved": True},
                }),
                "",
            )
        raise AssertionError(f"unexpected subprocess call: {args}")

    res2 = tp.publish(
        presentation="D1",
        xml=authored_with_lid,
        page=2,
        mode="component_reuse",
        work_dir=tmp_path,
        source=source_xml,
        link="L4",
        no_lint=True,
        validation_policy="strict",
        runner=runner2,
    )
    assert res2["ok"] is True and res2["status"] == "published"
    assert "master_layout_advisory" not in res2


def test_layout_contract_and_authoring_plan_optional_layout_id(tmp_path):
    manifest = {
        "schema_version": 1,
        "source_pptx": "tpl.pptx",
        "source_sha256": "a" * 64,
        "canvas_sml": {"width": 960, "height": 540},
        "masters": [{"source_file": "ppt/slideMasters/slideMaster1.xml", "theme_file": "ppt/theme/theme1.xml", "color_map": {}}],
        "themes": [{"source_file": "ppt/theme/theme1.xml", "fonts": {"major": {"latin": "Arial"}, "minor": {"latin": "Arial"}}, "colors": {}}],
        "layouts": [{
            "name": "Title and Content",
            "type": "obj",
            "source_file": "ppt/slideLayouts/slideLayout2.xml",
            "master_file": "ppt/slideMasters/slideMaster1.xml",
            "placeholders": [{
                "id": "2",
                "idx": "0",
                "role": "title",
                "bbox": {"x": 60, "y": 40, "width": 840, "height": 80},
                "text_style": {
                    "default": {
                        "font_size_px": {"value": 32},
                        "latin_font": {"value": "Arial"},
                        "color": {"value": {"type": "srgbClr", "attributes": {"val": "1F2329"}, "transforms": []}},
                    }
                },
            }],
        }],
    }
    contract = tlc.build_layout_contract(manifest, "Title and Content", instance_id="P2", layout_id="lContent")
    assert contract["layout"]["sml_layout_id"] == "lContent"
    skel = tlc.generate_skeleton(contract)
    skel_root = ET.fromstring(skel)
    assert skel_root.get("layoutId") == "lContent"
    skel_root.find(".//{https://www.larkoffice.com/sml/2.0}p").text = "章节标题"
    verdict = tlc.validate_layout_contract(ET.tostring(skel_root, encoding="unicode"), contract, manifest=manifest)
    assert verdict["ok"] is True, verdict

    # Authoring plan can override or clear layout_id per page without touching source.
    ready_in = tmp_path / "in.xml"
    ready_in.write_text(
        '<slide xmlns="https://www.larkoffice.com/sml/2.0" layoutId="lBad">'
        '<data><shape type="text" topLeftX="40" topLeftY="40" width="400" height="60"><content><p>正文</p></content></shape></data>'
        '</slide>',
        encoding="utf-8",
    )
    plan = {
        "pages": [
            {"page": 1, "link": "L4", "mode": "active_rebuild", "operation": "ready", "xml": "in.xml", "layout_id": "lGood"},
            {"page": 2, "link": "L4", "mode": "active_rebuild", "operation": "ready", "xml": "in.xml", "layout_id": None},
        ]
    }
    prepared = tap.prepare_plan(plan, work_dir=tmp_path)
    assert prepared["ok"] is True
    p1_root = ET.parse(tmp_path / "authoring" / "slide-01.xml").getroot()
    p2_root = ET.parse(tmp_path / "authoring" / "slide-02.xml").getroot()
    assert p1_root.get("layoutId") == "lGood"
    assert p2_root.get("layoutId") is None

