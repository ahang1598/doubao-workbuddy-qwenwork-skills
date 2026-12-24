#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
纹理与图集预算计算（零依赖，仅用标准库）

用法：
    python asset_budget.py <manifest.json> [--target-mb 300] [--json 报告.json]

清单格式（JSON）：
{
  "target": { "platform": "移动端中端机", "vram_mb": 300, "draw_calls": 120 },
  "assets": [
    { "name": "char_hero_body", "kind": "texture2d",
      "size": [1024, 1024], "format": "ASTC_6x6", "mipmap": true, "count": 1 },
    { "name": "anim_hero_run", "kind": "sheet",
      "frame": [256, 256], "frames": 48, "cols": 8, "padding": 2,
      "format": "ASTC_4x4", "mipmap": false, "count": 1 }
  ]
}

计算口径：
    单张字节 = 宽 × 高 × 每像素字节（按压缩格式）；开 mipmap 再乘 4/3
    图集尺寸 = 列数 × (帧宽 + 2 × 间距) × 行数 × (帧高 + 2 × 间距)，行数由帧数向上取整

退出码：0 在预算内 / 1 参数错 / 2 清单不可用 / 3 超预算或数据不合法
"""

import argparse
import json
import math
import os
import sys

# 每像素字节数；键为规范化后的格式名
FORMATS = {
    'RGBA32': 4.0, 'RGB24': 3.0, 'RGB565': 2.0, 'RGBA4444': 2.0, 'A8': 1.0,
    'ASTC_4X4': 1.0, 'ASTC_5X5': 0.64, 'ASTC_6X6': 16.0 / 36.0, 'ASTC_8X8': 0.25,
    'ETC2_RGBA8': 1.0, 'ETC2_RGB4': 0.5,
    'PVRTC_4': 0.5, 'PVRTC_2': 0.25,
    'BC1': 0.5, 'BC3': 1.0, 'BC7': 1.0,
}
ALIAS = {'RGBA8888': 'RGBA32', 'ASTC4X4': 'ASTC_4X4', 'ASTC6X6': 'ASTC_6X6',
         'ASTC8X8': 'ASTC_8X8', 'ASTC5X5': 'ASTC_5X5', 'DXT1': 'BC1', 'DXT5': 'BC3',
         'ETC2': 'ETC2_RGBA8', 'PVRTC4': 'PVRTC_4', 'PVRTC2': 'PVRTC_2'}
MIP_FACTOR = 4.0 / 3.0
MAX_TEX = 2048   # 单图 / 单图集常见上限；超过需拆表


def is_pow2(n):
    return n > 0 and (n & (n - 1)) == 0


class ArgParser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        sys.stderr.write('参数错误: %s\n' % message)
        sys.exit(1)


def harden_streams():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except (AttributeError, ValueError, OSError):
            pass


def norm_format(raw):
    if not isinstance(raw, str) or not raw.strip():
        return None
    key = raw.strip().upper().replace('-', '_').replace(' ', '_')
    if key in FORMATS:
        return key
    return ALIAS.get(key.replace('_', ''))


def as_int(v, field, problems, idx):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        problems.append('assets[%d].%s 必须是数字，实际是 %r' % (idx, field, v))
        return None
    iv = int(v)
    if iv <= 0:
        problems.append('assets[%d].%s 必须大于 0，实际是 %d' % (idx, field, iv))
        return None
    return iv


def as_size(v, field, problems, idx):
    if not isinstance(v, (list, tuple)) or len(v) != 2:
        problems.append('assets[%d].%s 必须是 [宽, 高]，实际是 %r' % (idx, field, v))
        return None
    w = as_int(v[0], field + '[0]', problems, idx)
    h = as_int(v[1], field + '[1]', problems, idx)
    if w is None or h is None:
        return None
    return w, h


def calc(manifest, target_mb=None):
    """返回 (rows, problems, target_mb)。rows 每项含 name/bytes/size/format/kind。"""
    problems = []
    if not isinstance(manifest, dict):
        return None, ['清单顶层必须是 JSON 对象'], target_mb
    assets = manifest.get('assets')
    if not isinstance(assets, list) or not assets:
        return None, ['assets 必须是非空数组'], target_mb

    tgt = manifest.get('target') or {}
    if not isinstance(tgt, dict):
        problems.append('target 必须是对象')
        tgt = {}
    if target_mb is None:
        tm = tgt.get('vram_mb')
        if tm is None:
            problems.append('缺预算：请在 target.vram_mb 给出纹理内存预算（MB），或用 --target-mb 指定')
            target_mb = 0.0
        elif isinstance(tm, bool) or not isinstance(tm, (int, float)) or tm <= 0:
            problems.append('target.vram_mb 必须是正数，实际是 %r' % (tm,))
            target_mb = 0.0
        else:
            target_mb = float(tm)

    rows = []
    for i, a in enumerate(assets):
        if not isinstance(a, dict):
            problems.append('assets[%d] 必须是对象' % i)
            continue
        name = str(a.get('name') or 'asset_%d' % i).strip()
        kind = str(a.get('kind') or 'texture2d').strip().lower()
        fmt = norm_format(a.get('format'))
        if fmt is None:
            problems.append('assets[%d](%s).format 不支持：%r（可用：%s）'
                            % (i, name, a.get('format'), '/'.join(sorted(FORMATS))))
            continue
        count = as_int(a.get('count', 1), 'count', problems, i) or 1
        mip = bool(a.get('mipmap', False))

        if kind == 'texture2d':
            size = as_size(a.get('size'), 'size', problems, i)
            if size is None:
                continue
            w, h = size
            blocks = 1
            dims = '%dx%d' % (w, h)
        elif kind == 'sheet':
            frame = as_size(a.get('frame'), 'frame', problems, i)
            frames = as_int(a.get('frames'), 'frames', problems, i)
            cols = as_int(a.get('cols', 8), 'cols', problems, i)
            pad = a.get('padding', 0)
            if isinstance(pad, bool) or not isinstance(pad, (int, float)) or pad < 0:
                problems.append('assets[%d](%s).padding 必须是非负数字，实际是 %r'
                                % (i, name, pad))
                continue
            # 2.5 这类小数原先被 int() 静默截断成 2，算出的字节数偏小、预算虚低，
            # 属于静默错误：宁可直接拒绝，也不接受一个算不准的输入。
            if float(pad) != int(pad):
                problems.append('assets[%d](%s).padding 必须是整数像素，实际是 %r'
                                % (i, name, pad))
                continue
            pad = int(pad)
            if frame is None or frames is None or cols is None:
                continue
            fw, fh = frame
            rowsn = int(math.ceil(frames / float(cols)))
            w = cols * (fw + 2 * pad)
            h = rowsn * (fh + 2 * pad)
            blocks = 1
            dims = '%dx%d（%d 帧，%d 列 %d 行）' % (w, h, frames, cols, rowsn)
        else:
            problems.append('assets[%d](%s).kind 不支持：%r（可用：texture2d / sheet）'
                            % (i, name, kind))
            continue

        px = w * h
        bpp = FORMATS[fmt]
        one = px * bpp
        if mip:
            one *= MIP_FACTOR
        total = one * count
        rows.append({'name': name, 'kind': kind, 'format': fmt, 'size': dims,
                     'px': px, 'count': count, 'mipmap': mip,
                     'one_kb': one / 1024.0, 'total_mb': total / (1024.0 * 1024.0),
                     'w': w, 'h': h, 'warn': []})

    # 尺寸类提示：预算算得对，但图可能进不去引擎 —— 这两类问题不会体现在 MB 上，
    # 不提示就等于让使用者拿一份"预算合格、导入失败"的结论。
    # 2 的幂只对单贴图提示：图集高度由「帧高 × 行数」决定，几乎不可能恰好是 2 的幂，
    # 对图集做这条提示等于每张都报一次，属于制造噪音，只保留上限检查。
    for r in rows:
        if max(r['w'], r['h']) > MAX_TEX:
            r['warn'].append('尺寸 %dx%d 超过单图 / 单图集上限 %d：需拆表或改流式加载'
                             % (r['w'], r['h'], MAX_TEX))
        if r['kind'] == 'texture2d' and not (is_pow2(r['w']) and is_pow2(r['h'])):
            r['warn'].append('尺寸 %dx%d 非 2 的幂：部分平台无法压缩，图集可能被补齐'
                             % (r['w'], r['h']))

    if problems:
        return None, problems, target_mb
    return rows, [], target_mb


def main(argv):
    harden_streams()
    ap = ArgParser(description='纹理与图集预算计算')
    ap.add_argument('manifest')
    ap.add_argument('--target-mb', type=float)
    ap.add_argument('--json')
    args = ap.parse_args(argv)

    if not os.path.exists(args.manifest):
        print('❌ 清单不存在：%s' % args.manifest)
        return 2
    if not os.path.isfile(args.manifest):
        print('❌ 路径不是文件（可能是目录）：%s' % args.manifest)
        return 2
    try:
        with open(args.manifest, encoding='utf-8-sig') as fh:
            manifest = json.load(fh)
    except (OSError, ValueError) as e:
        print('❌ 清单不可解析：%s' % e)
        return 2

    if args.target_mb is not None and args.target_mb <= 0:
        print('❌ --target-mb 必须大于 0，实际是 %s' % args.target_mb)
        return 1

    rows, problems, target_mb = calc(manifest, args.target_mb)
    if rows is None:
        print('❌ 清单不合法，未计算：')
        for p in problems:
            print('   · %s' % p)
        return 3

    rows.sort(key=lambda r: -r['total_mb'])
    total = sum(r['total_mb'] for r in rows)
    print('预算目标：%.1f MB ｜ 资源 %d 项' % (target_mb, len(rows)))
    print()
    print('%-24s %-10s %-22s %8s %6s %-5s %10s' %
          ('资源', '类型', '尺寸 / 格式', '数', 'mip', 'MB', '占比'))
    for r in rows:
        share = (r['total_mb'] / total * 100.0) if total else 0.0
        print('%-24s %-10s %-22s %8d %6s %10.2f %9.1f%%'
              % (r['name'][:24], r['kind'], ('%s / %s' % (r['size'], r['format']))[:22],
                 r['count'], 'Y' if r['mipmap'] else 'N', r['total_mb'], share))

    print()
    warns = [(r['name'], w) for r in rows for w in r['warn']]
    if warns:
        print('提示（不计入 MB 合计，但会决定这批图能不能直接导入）：')
        for n, w in warns:
            print('  · %-24s %s' % (n[:24], w))
        print()
    by_fmt = {}
    for r in rows:
        by_fmt[r['format']] = by_fmt.get(r['format'], 0.0) + r['total_mb']
    print('按格式聚合：')
    for f, v in sorted(by_fmt.items(), key=lambda kv: -kv[1]):
        print('  %-12s %8.2f MB  %5.1f%%' % (f, v, v / total * 100.0 if total else 0.0))

    over = total > target_mb
    print()
    print('合计 %.2f MB ｜ 预算 %.1f MB ｜ 余量 %.2f MB'
          % (total, target_mb, target_mb - total))
    if over:
        need = total - target_mb
        print('❌ 超出预算 %.2f MB。优先处置：① 把 mipmap 从"不必需"的大图关掉；'
              '② 换更省位的压缩格式（ASTC_6x6 / BC1）；③ 降分辨率或合并同族贴图。' % need)
    else:
        print('✅ 在预算内。前三名占 %.1f%%，如需继续压，从它们下手。'
              % (sum(r['total_mb'] for r in rows[:3]) / total * 100.0 if total else 0.0))

    if args.json:
        try:
            with open(args.json, 'w', encoding='utf-8') as fh:
                json.dump({'target_mb': target_mb, 'total_mb': round(total, 3),
                           'over': over, 'assets': rows}, fh, ensure_ascii=False, indent=2)
            print('已写入报告：%s' % args.json)
        except OSError as e:
            print('⚠️ 报告写入失败：%s' % e)
    return 3 if over else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
