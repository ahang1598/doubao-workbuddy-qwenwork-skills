#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""画风锚定与风格库：输出项目级画风锚定词、负面前缀与调色方案。口径 2026-09。"""
import argparse, json

LIB = {
    "guofeng_ink": {"cn": "国风水墨", "anchor": "Chinese ink wash painting, brush strokes, ink textures, xuan paper, negative space", "lut": "青橙/复古胶片", "tt": "志怪、武侠、古言"},
    "guofeng_thick": {"cn": "国风厚涂", "anchor": "Chinese animation style, thick paint, rich texture, cinematic lighting", "lut": "复古胶片", "tt": "古言、仙侠、家国"},
    "anime": {"cn": "日漫赛璐璐", "anchor": "anime style, cel shading, clean line art, flat colors", "lut": "日系清新", "tt": "校园、纯爱、奇幻"},
    "korean": {"cn": "韩漫半写实", "anchor": "Korean webtoon style, semi-realistic, delicate rendering, soft lighting", "lut": "冷色电影感", "tt": "都市、霸总、悬疑"},
    "render3d": {"cn": "3D 渲染", "anchor": "3D render, stylised character, volumetric light, cinematic composition", "lut": "电影感", "tt": "玄幻、末世、科幻"},
    "chibi": {"cn": "沙雕 Q 版", "anchor": "chibi, super deformed, bold outlines, exaggerated expressions", "lut": "高饱和明亮", "tt": "搞笑、系统流"},
    "watercolor": {"cn": "绘本水彩", "anchor": "watercolor illustration, soft edges, paper texture, muted palette", "lut": "明亮通透", "tt": "治愈、日常"},
}
NEG = "写实, 照片, 3D, 文字水印, 畸形五官, 模糊, 多手多指, 脸部变形, 肢体崩坏"


def main():
    p = argparse.ArgumentParser(description="画风锚定与风格库")
    p.add_argument("--style", choices=sorted(LIB), help="画风 key")
    p.add_argument("--list", action="store_true")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    if a.list or not a.style:
        if a.json:
            print(json.dumps(LIB, ensure_ascii=False, indent=2)); return
        print(f"{'key':<16}{'画风':<12}{'调色方案':<14}适配题材")
        for k, v in LIB.items():
            print(f"{k:<16}{v['cn']:<12}{v['lut']:<14}{v['tt']}")
        return
    v = LIB[a.style]
    out = {"style": v["cn"], "anchor": v["anchor"], "prefix": f"masterpiece, best quality, 超高画质, {v['anchor']}, 竖屏构图 9:16, 干净线条, 画面无文字",
           "negative": NEG, "lut": v["lut"], "for_genres": v["tt"]}
    print(json.dumps(out, ensure_ascii=False, indent=2) if a.json else
          f"画风：{v['cn']}\n锚定词：{v['anchor']}\n通用前缀：{out['prefix']}\n负面词：{NEG}\n调色 LUT：{v['lut']}\n适配题材：{v['tt']}")


if __name__ == "__main__":
    main()
