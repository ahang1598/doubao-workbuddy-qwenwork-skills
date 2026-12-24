#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
序列帧与精灵表规格校验（零依赖，仅用标准库）

用法：
    python frame_check.py <dir> [--fps 12] [--json 报告.json] [--game 2d|3d]

检查项：
    1. 同组（同前缀 + 同版本）帧序号是否连续、有无缺帧与重号
    2. 同组帧尺寸是否完全一致
    3. 尺寸是否为 2 的幂（非 2 幂只提示，不算失败）
    4. 每帧能否解析出宽高（PNG / JPEG）
    5. 输出时长、精灵表行列估算、体积合计

命名约定：<类别前缀>_<对象>_<状态>_<帧号两位以上>[_v<版本>].png
    例：anim_hero_run_01_v1.png / anim_hero_run_02_v1.png

退出码：0 通过 / 1 参数错 / 2 文件或目录问题（含空目录、无可解析帧）/ 3 校验发现不合规
"""

import argparse
import json
import math
import os
import re
import struct
import sys
from collections import Counter

EXTS = ('.png', '.jpg', '.jpeg')
FRAME_RE = re.compile(r'^(?P<base>.+?)_(?P<idx>\d{2,4})(?:_v(?P<ver>\d+))?$')
CATS = ('char', 'mon', 'env', 'ui', 'icon', 'fx', 'anim', 'img', 'tex', 'font')


class ArgParser(argparse.ArgumentParser):
    """参数错误统一退出码为 1，与脚本声明一致。"""

    def error(self, message):
        self.print_usage(sys.stderr)
        sys.stderr.write('参数错误: %s\n' % message)
        sys.exit(1)


def harden_streams():
    """Windows 中文控制台默认 GBK，直接打印符号会 UnicodeEncodeError。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except (AttributeError, ValueError, OSError):
            pass


def png_size(blob):
    if len(blob) < 24 or blob[:8] != b'\x89PNG\r\n\x1a\n':
        return None
    if blob[12:16] != b'IHDR':
        return None
    return struct.unpack('>II', blob[16:24])


def jpeg_size(blob):
    if len(blob) < 4 or blob[:2] != b'\xff\xd8':
        return None
    i = 2
    n = len(blob)
    while i + 9 < n:
        if blob[i] != 0xFF:
            i += 1
            continue
        marker = blob[i + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        seg = struct.unpack('>H', blob[i + 2:i + 4])[0]
        # SOF0..SOF15（排除 DHT 0xC4 / JPG 0xC8 / DAC 0xCC）
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            h, w = struct.unpack('>HH', blob[i + 5:i + 9])
            return w, h
        i += 2 + seg
    return None


def image_size(path):
    try:
        with open(path, 'rb') as fh:
            head = fh.read(65536)
    except OSError:
        return None
    return png_size(head) or jpeg_size(head)


def is_pow2(n):
    return n > 0 and (n & (n - 1)) == 0


def scan(d, add):
    files = []
    if not os.path.isdir(d):
        add('FAIL', 'PATH', '目录不存在：%s' % d)
        return files
    for root, dirs, fs in os.walk(d):
        dirs[:] = [x for x in dirs if not x.startswith('_')]
        for f in sorted(fs):
            if f.lower().endswith(EXTS) and not f.startswith('_'):
                files.append(os.path.join(root, f))
    return files


def build_groups(files, base_dir, add):
    """按「目录 + 前缀 + 版本」分组。

    目录必须进键：两个子目录下同名的序列帧（hero/run_01、boss/run_01）各自是一组，
    合并会凭空造出「帧号重复」的误判，也会把两组的帧拼成一组而掩盖真实缺帧。
    """
    groups = {}
    unparsed = []
    unknown_size = []
    versions = {}
    for p in files:
        stem = os.path.splitext(os.path.basename(p))[0]
        m = FRAME_RE.match(stem)
        if not m:
            unparsed.append(p)
            continue
        size = image_size(p)
        if size is None:
            unknown_size.append(p)
            continue
        folder = os.path.dirname(os.path.relpath(p, base_dir)).replace('\\', '/')
        base = m.group('base')
        ver = m.group('ver') or '-'
        groups.setdefault((folder, base, ver), []).append((int(m.group('idx')), p, size))
        versions.setdefault((folder, base), set()).add(ver)
    for (folder, base), vers in sorted(versions.items()):
        if len(vers) > 1:
            add('WARN', 'FRAME_VERSION_MIX',
                '%s%s 同时存在多个版本号 %s：确认是否新旧版混用，混用会导致两组都判缺帧'
                % (folder + '/' if folder else '', base, '/'.join(sorted(vers))))
    if unparsed:
        add('WARN', 'FRAME_UNPARSED',
            '%d 个文件不符合「前缀_对象_状态_帧号」命名，未纳入帧序号检查：%s'
            % (len(unparsed), [os.path.basename(x) for x in unparsed[:5]]))
    if unknown_size:
        add('FAIL', 'FRAME_SIZE_UNREAD',
            '%d 个文件读不出宽高（只支持 PNG / JPEG）：%s'
            % (len(unknown_size), [os.path.basename(x) for x in unknown_size[:5]]))
    return groups


def check_group(key, frames, add, fps, game):
    folder, base, ver = key
    label = '%s%s（版本 %s）' % (folder + '/' if folder else '', base, ver)
    frames = sorted(frames, key=lambda x: x[0])
    idxs = [f[0] for f in frames]
    dups = sorted(i for i, n in Counter(idxs).items() if n > 1)
    if dups:
        add('FAIL', 'FRAME_DUP_INDEX', '%s 帧号重复：%s' % (label, dups))
    lo, hi = idxs[0], idxs[-1]
    seen = Counter(idxs)
    missing = [i for i in range(lo, hi + 1) if i not in seen]
    if missing:
        add('FAIL', 'FRAME_GAP', '%s 缺帧 %d 个：%s' % (label, len(missing), missing[:12]))
    else:
        add('PASS', 'FRAME_SEQ_OK', '%s 帧号连续：%d–%d 共 %d 帧' % (label, lo, hi, len(idxs)))

    sizes = {f[2] for f in frames}
    if len(sizes) > 1:
        add('FAIL', 'FRAME_SIZE_MIX',
            '%s 帧尺寸不一致（播放时抖动）：%s' % (label, sorted(sizes)))
    else:
        w, h = frames[0][2]
        add('PASS', 'FRAME_SIZE_OK', '%s 帧尺寸统一：%dx%d' % (label, w, h))
        if not (is_pow2(w) and is_pow2(h)):
            add('WARN', 'FRAME_NOT_POW2', '%s 尺寸非 2 的幂：%dx%d（部分平台无法压缩）'
                % (label, w, h))

    if len(frames) < 2:
        add('WARN', 'FRAME_TOO_FEW', '%s 只有 1 帧，不构成动画' % label)

    prefix = base.split('_')[0].lower()
    if prefix not in CATS:
        add('WARN', 'FRAME_CATEGORY', '%s 类别前缀「%s」不在约定前缀内：%s'
            % (label, prefix, '/'.join(CATS)))

    if fps > 0:
        secs = len(frames) / float(fps)
        add('INFO', 'FRAME_DURATION', '%s 时长 %.2f 秒（%d 帧 / %g fps）'
            % (label, secs, len(frames), fps))
        if game == '2d' and fps not in (8, 12, 15, 24, 30, 60):
            add('WARN', 'FRAME_FPS', '%s 帧率 %g 非常用档位（8/12/15/24/30/60）' % (label, fps))
    return {'group': '%s%s_v%s' % (folder + '/' if folder else '', base, ver),
            'frames': len(frames),
            'size': '%dx%d' % frames[0][2] if len(sizes) == 1 else 'mixed',
            'first': lo, 'last': hi}


def main(argv):
    harden_streams()
    ap = ArgParser(description='序列帧与精灵表规格校验')
    ap.add_argument('dir')
    ap.add_argument('--fps', type=float, default=12.0)
    ap.add_argument('--json')
    ap.add_argument('--game', choices=('2d', '3d'), default='2d')
    args = ap.parse_args(argv)

    # nan / inf 能被 float() 接受，却让下面的 fps > 0 判断为假、时长整段被静默跳过，
    # 于是「什么都没算」还返回 0 —— 属于静默错误，必须显式拒绝。
    if not math.isfinite(args.fps) or args.fps <= 0:
        print('❌ --fps 必须是大于 0 的有限数值，实际是 %s' % args.fps)
        return 1

    res = []

    def add(level, code, msg):
        res.append((level, code, msg))

    files = scan(args.dir, add)
    if any(lv == 'FAIL' for lv, _, _ in res):
        for lv, code, msg in res:
            print('[%s] %s %s' % (lv, code, msg))
        return 2
    if not files:
        print('❌ 目录下没有图片文件：%s（空目录不视为校验通过，请确认路径是否正确）' % args.dir)
        return 2

    groups = build_groups(files, args.dir, add)
    if not groups:
        for lv, code, msg in res:
            print('[%s] %s %s' % (lv, code, msg))
        print('❌ 没有任何文件能解析成「前缀_对象_状态_帧号」格式，无法校验')
        return 2

    summary = [check_group(k, v, add, args.fps, args.game) for k, v in sorted(groups.items())]

    total_bytes = 0
    for p in files:
        try:
            total_bytes += os.path.getsize(p)
        except OSError:
            pass

    print('检查目录：%s' % args.dir)
    print('图片 %d 个 ｜ 分组 %d 组 ｜ 合计 %.1f KB'
          % (len(files), len(groups), total_bytes / 1024.0))
    for lv, code, msg in res:
        print('[%s] %s %s' % (lv, code, msg))

    nfail = len([1 for lv, _, _ in res if lv == 'FAIL'])
    nwarn = len([1 for lv, _, _ in res if lv == 'WARN'])
    print('-- %d 组 ｜ 失败 %d 项 ｜ 提示 %d 项' % (len(summary), nfail, nwarn))
    if nfail == 0:
        print('   通过：帧序号连续、尺寸统一、可按 %g fps 播放' % args.fps)

    if args.json:
        try:
            with open(args.json, 'w', encoding='utf-8') as fh:
                json.dump({'dir': args.dir, 'fps': args.fps, 'groups': summary,
                           'results': [{'level': a, 'code': b, 'message': c}
                                       for a, b, c in res]},
                          fh, ensure_ascii=False, indent=2)
            print('已写入报告：%s' % args.json)
        except OSError as e:
            print('⚠️ 报告写入失败：%s' % e)
    return 3 if nfail else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
