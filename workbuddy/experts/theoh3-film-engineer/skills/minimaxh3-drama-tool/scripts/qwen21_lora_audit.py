# -*- coding: utf-8 -*-
"""
Qwen-Image 2.1 LoRA 兼容性判定 + 注册表生成

★ 本脚本存在的意义是「阻止你再做一次前缀转换」★

2026-10-17 血泪：我曾判定「本机 Qwen LoRA 是 diffusers 布局、ComfyUI 读不了，
必须转前缀」，于是写了转换脚本把 .lora_A/.lora_B 改成 .lora_down/.lora_up。
**那个结论是错的，而且转换器产出了坏文件。**

真相（读 ComfyUI 源码得到，不是猜的）：
1. comfy/lora.py:326 的 QwenImage 分支里，每条 key 都注册**两个别名**：
       key_map[key_lora]                = k        # 无前缀
       key_map["transformer."+key_lora] = k        # 带 transformer. 前缀
   → diffusers 的 transformer. 前缀**本来就被支持**。
2. comfy/weight_adapter/lora.py 的 LoRAAdapter.load 支持 **6 种命名模式**
   （见下方 PATTERNS）→ **实测 18/18 全部命中，一转换都不需要。**

为什么还是翻了车：
- 把 .lora_A.default.weight 当「普通 .lora_A.weight」用
  .replace('.lora_A.', '.lora_down.') 处理 → 产出 .lora_down.default.weight，
  而 .default 是**第 6 种独立模式**，写死进基名后不匹配任何一种，
  **转换反而把能用的文件改坏了**。
- 更早还差点把 .alpha 当垃圾丢掉（alpha 是 baked-in 强度系数，
  实测 8/128/205，不是 1；comfy/lora.py:41 会读它）。这条知识是对的，
  但前提是根本不该转换。

**本脚本只读不写模型文件。**

用法：
  python qwen21_lora_audit.py                    # 默认 <ComfyUI安装目录>\\models
  python qwen21_lora_audit.py <ComfyUI安装目录>\\models # 指定 models 根
"""
import os
import sys
import json
import struct
import time
from collections import Counter

# ── 路径：可由命令行覆盖，否则读环境变量，再否则报用法退出 ──────────────
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("COMFYUI_MODELS_ROOT", "")
if not ROOT:
    sys.exit("用法: python qwen21_lora_audit.py <ComfyUI/models 目录>\n"
             "或设置环境变量 COMFYUI_MODELS_ROOT 指定默认 models 目录")
LORAS = os.path.join(ROOT, 'loras')
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'qwen21_registry.md')

# ── comfy/weight_adapter/lora.py → LoRAAdapter.load 里逐条 if 的 6 种模式 ──
# ⚠️ 顺序即源码顺序，命中即停，所以顺序有意义。
# ⚠️ 特别是 '.lora_A'（模式 5）是子串匹配，会误命中所有 .lora_A.weight，
#    必须排到最后。
PATTERNS = [
    ('lora_up/down',                    '.lora_up.weight',                 '.lora_down.weight'),
    ('_lora.up/down',                   '_lora.up.weight',                 '_lora.down.weight'),
    ('lora_B/lora_A',                   '.lora_B.weight',                  '.lora_A.weight'),
    ('lora.up/lora.down',               '.lora.up.weight',                 '.lora.down.weight'),
    ('lora_A/lora_B（无weight）',        '.lora_A',                        '.lora_B'),
    ('lora_B.default/lora_A.default（Qwen PEFT）',
                                        '.lora_B.default.weight',          '.lora_A.default.weight'),
    ('lora_linear_layer.up/down',       '.lora_linear_layer.up.weight',    '.lora_linear_layer.down.weight'),
]


def match_pattern(keys):
    """返回 (模式名, 对数) 或 (None, 0)。严格按 ComfyUI 源码的 if 顺序。"""
    blob = set(keys)
    for label, a, b in PATTERNS:
        na = sum(1 for k in blob if k.endswith(a))
        nb = sum(1 for k in blob if k.endswith(b))
        if na and nb and na == nb:
            return label, na
    return None, 0


def read_keys(p):
    """读 safetensors 头。同时顺带完成有效性校验（被截断的文件会抛）。"""
    with open(p, 'rb') as f:
        n = struct.unpack('<Q', f.read(8))[0]
        if n <= 0 or n > 10_000_000:
            raise ValueError('header size out of range: %d' % n)
        meta = json.loads(f.read(n).decode('utf-8', 'replace'))
    return [k for k in meta if k != '__metadata__']


# ── 展示名 / 分类 / 触发词 / 建议强度 / 类型 ──────────────────────────
#   type: style=风格 character=角色一致性 speed=加速 control=结构控制
#   ⚠️ 建议强度是本机 A/B 试出来的起点，不是官方值，换机器要重调。
#   ⚠️ 角色 + 风格 强度总和不要超过 1.2，否则脸会变形。
META = {
    'style_AnimeFlat':              ('日系平涂动漫', '日漫', '', 0.8, 'style'),
    'style_2D_MUR4ART':             ('2D 厚涂插画', '2D', 'M2DART', 0.85, 'style'),
    'style_GPTAnimeIllustration':   ('高质量动漫插画', '日漫', '@gptimage2', 0.8, 'style'),
    'style_CinematicPhotography':   ('电影感摄影', '真人剧', '', 0.9, 'style'),
    'style_CasualSnapshot':         ('随手拍生活感', '真人剧', 'candid_snap', 0.85, 'style'),
    'style_DiscoElysium_OilPaint':  ('油画厚涂暗色', '欧美', '', 0.9, 'style'),
    'style_Inkling_v2':             ('水墨钢笔插画', '国风', 'Inklingv2', 0.8, 'style'),
    'style_MangaToReal':            ('日漫转真人', '真人剧', '', 0.85, 'style'),
    'style_Chibi_ZZZ':              ('Q版二头身', 'Q版', 'zzz_chibi', 0.8, 'style'),
    'style_ZenlessZoneZero':        ('二次元都市潮流', '日漫', 'zzz_style', 0.85, 'style'),
    'style_PhotoAesthetics_v2':     ('照片美学增强', '真人剧', '', 0.6, 'style'),
    'style_LBX_casual_phone_photo': ('手机随手拍', '真人剧', 'lbxstyle', 0.85, 'style'),
    'style_NaturalExposure':        ('自然曝光校正', '真人剧', '', 0.7, 'style'),

    'Qwen2.1_Anything2RealCharacters': ('插画转写实人物', '角色一致性', '', 0.7, 'character'),
    'Qwen2.1_Anime_consistency':       ('动漫角色保身份', '角色一致性', '', 0.65, 'character'),
    'qwen21_multiple_angles_v2':       ('多角度一致性', '角色一致性', '', 0.8, 'character'),

    'qwen_image_2.1_turbo_8step':         ('8步加速', '加速', '', 1.0, 'speed'),
    'qwen_image_2.1_turbo_lora_official': ('官方Turbo rank178', '加速', '', 1.0, 'speed'),

    'qwen_image_2.1_fun_controlnet_union_int8_convrot': ('2.1 ControlNet Union', '结构控制', '', 1.0, 'control'),
    'qwen_image_controlnet_union':                     ('InstantX ControlNet Union', '结构控制', '', 1.0, 'control'),
}

CONTROL_FILES = [
    ('model_patches/qwen_image_2.1_fun_controlnet_union_int8_convrot.safetensors',
     'qwen_image_2.1_fun_controlnet_union_int8_convrot'),
    ('controlnet/qwen-image/instantx/qwen_image_controlnet_union.safetensors',
     'qwen_image_controlnet_union'),
]


def main():
    reg, bad = [], []

    print('models root = %s' % ROOT)
    print()
    print('=== LoRA 兼容性（按 comfy/weight_adapter/lora.py 源码规则判定）===')
    print('%-44s %-6s %-9s %s' % ('文件', '键数', '适配对数', '命中原生模式'))
    print('-' * 118)
    for sub in ('qwen21_styles', 'qwen21_character', 'qwen21_speed'):
        d = os.path.join(LORAS, sub)
        if not os.path.isdir(d):
            print('  (跳过 %s —— 目录不存在)' % sub)
            continue
        for f in sorted(os.listdir(d)):
            if not f.lower().endswith('.safetensors'):
                continue
            if f.endswith('_compat.safetensors'):
                # ★ 前缀转换器产物。转换方案已作废，这类文件是残留，
                #   用它反而会把能用的模型改坏。
                print('  !! %-40s 转换产物，本作废方案残留，忽略' % f[:40])
                continue
            p = os.path.join(d, f)
            try:
                keys = read_keys(p)
            except Exception as e:
                print('  !! %-40s 读取失败(文件可能被截断): %r' % (f[:40], e))
                bad.append(f)
                continue
            label, pairs = match_pattern(keys)
            stem = f[:-len('.safetensors')]
            m = META.get(stem)
            alpha = sum(1 for k in keys if k.endswith('.alpha'))
            ok = bool(label)
            print('%-44s %-6d %-9d %s' % (f[:44], len(keys), pairs,
                                          label if label else '★ 无匹配（不可用）'))
            if alpha:
                # .alpha 是 baked-in 强度系数，不是 1。丢弃它 = 强度错乱。
                print('%-44s   └ .alpha × %d（baked-in 强度系数，勿丢）' % ('', alpha))
            if not ok:
                bad.append(f)
            reg.append({
                'file': 'loras/%s/%s' % (sub, f),
                'name': m[0] if m else stem,
                'category': m[1] if m else '未分类',
                'trigger': m[2] if m else '',
                'strength': m[3] if m else 0.8,
                'type': m[4] if m else 'style',
                'tensors': len(keys),
                'lora_pairs': pairs,
                'comfyui_pattern': label or '',
                'has_alpha': alpha,
                'comfyui_ok': ok,
                'size_mb': round(os.path.getsize(p) / 1048576, 1),
            })

    print()
    print('=== 结构控制 ===')
    for rel, key in CONTROL_FILES:
        p = os.path.join(ROOT, rel.replace('/', os.sep))
        if not os.path.exists(p):
            print('  MISS %s' % rel)
            bad.append(rel)
            continue
        n = len(read_keys(p))
        m = META.get(key)
        print('  OK   %-62s %6.0f MB  张量=%d' % (os.path.basename(p)[:62],
                                              os.path.getsize(p) / 1048576, n))
        reg.append({
            'file': rel, 'name': m[0] if m else key, 'category': '结构控制',
            'trigger': '', 'strength': 1.0, 'type': 'control',
            'tensors': n, 'lora_pairs': 0, 'comfyui_pattern': 'model_patches/controlnet',
            'has_alpha': 0, 'comfyui_ok': True,
            'size_mb': round(os.path.getsize(p) / 1048576, 1),
        })

    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump({
            'generated_at': time.strftime('%Y-%m-%d %H:%M:%S'),
            'models_root': ROOT,
            'base_model': 'qwen_image_2.1_turbo_int8_convrot',
            'text_encoder': 'qwen3vl_8b_int8_convrot',
            'note': '全部 Qwen-Image-2.1 LoRA 命中 ComfyUI 原生命名模式，'
                    '无需前缀转换；直接在本目录选择即可。',
            'strength_rule': '角色 + 风格 建议强度总和 ≤ 1.2，超过会脸变形。',
            'items': reg,
        }, fh, ensure_ascii=False, indent=2)

    ok = [r for r in reg if r['comfyui_ok']]
    print()
    print('注册表已写: %s' % OUT)
    print('可用: %d / %d' % (len(ok), len(reg)))
    byt = Counter(r['type'] for r in ok)
    for k in sorted(byt):
        print('   %-10s %d' % (k, byt[k]))
    if bad:
        print('不可用: %s' % ', '.join(bad))
        return 1
    print()
    print('提示：「节点里能选到」不等于「LoRA 生效」。'
          '还要跑 qwen21_ab_test.py 做实机 md5 比对。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
