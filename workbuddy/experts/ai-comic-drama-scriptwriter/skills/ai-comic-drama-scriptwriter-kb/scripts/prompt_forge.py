#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI绘画提示词锻造器：按八段公式生成漫剧生图 Prompt。口径 2026-09。"""
import argparse, json

STYLES = {
    "guofeng_ink": "Chinese ink wash painting, brush strokes, ink textures, xuan paper, negative space, minimalist elegance",
    "guofeng_thick": "Chinese animation style, thick paint, rich texture, cinematic lighting, detailed costume",
    "anime": "anime style, cel shading, clean line art, flat colors, large expressive eyes, vibrant palette",
    "korean": "Korean webtoon style, semi-realistic, delicate rendering, soft lighting, pastel tones, polished finish",
    "render3d": "3D render, stylised character, subsurface scattering, volumetric light, cinematic composition",
    "chibi": "chibi, super deformed, bold outlines, exaggerated expressions, flat colors",
    "watercolor": "watercolor illustration, soft edges, paper texture, muted palette, gentle mood",
}
NEG = "写实, 照片, 3D, 文字水印, 畸形五官, 模糊, 多手多指, 脸部变形, 肢体崩坏"


def main():
    p = argparse.ArgumentParser(description="按八段公式锻造漫剧生图 Prompt")
    p.add_argument("--subject", required=True, help="主体（角色外貌固定描述）")
    p.add_argument("--action", default="standing", help="动作")
    p.add_argument("--scene", required=True, help="场景")
    p.add_argument("--style", default="guofeng_thick", choices=sorted(STYLES))
    p.add_argument("--shot", default="medium shot", help="构图/景别")
    p.add_argument("--light", default="soft diffused light", help="光影")
    p.add_argument("--mood", default="serene", help="情绪")
    p.add_argument("--ratio", default="9:16")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    prefix = f"masterpiece, best quality, 超高画质, {STYLES[a.style]}, 竖屏构图 {a.ratio}, 干净线条, 画面无文字"
    body = f"{a.subject}, {a.action}, {a.scene}, {a.shot}, {a.light}, {a.mood}, 8k"
    full = prefix + "\n" + body
    out = {"prefix": prefix, "body": body, "prompt": full, "negative": NEG,
           "ratio": a.ratio, "style_key": a.style}
    print(json.dumps(out, ensure_ascii=False, indent=2) if a.json else
          f"【Prompt】\n{full}\n\n【负面词】\n{NEG}\n\n【参数】比例 {a.ratio}｜每镜生成 3-4 版选 1")


if __name__ == "__main__":
    main()
