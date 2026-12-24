"""Validate this skill's conservative WeChat GIF delivery profile."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
from PIL import Image, ImageChops


def inspect_gif(path):
    raw = Path(path).read_bytes()
    pos = 0

    def read(count):
        nonlocal pos
        assert pos + count <= len(raw), 'GIF 数据截断'
        value = raw[pos:pos + count]
        pos += count
        return value

    def blocks():
        result = []
        while True:
            count = read(1)[0]
            if not count:
                return result
            result.append(read(count))

    header = read(6)
    assert header[:3] == b'GIF', '不是 GIF 文件'
    width, height, flags, _, _ = struct.unpack('<HHBBB', read(7))
    assert width and height
    global_colors = 2 ** ((flags & 7) + 1) if flags & 128 else 0
    global_table = read(3 * global_colors) if global_colors else b''
    frames, loop, gce = [], None, None
    while True:
        tag = read(1)[0]
        if tag == 0x3b:
            assert pos == len(raw), 'GIF 结束标记后还有额外数据'
            break
        if tag == 0x21:
            label = read(1)[0]
            data = blocks()
            if label == 0xf9:
                assert len(data) == 1 and len(data[0]) == 4
                gce = data[0]
            elif label == 0xff and data and data[0] == b'NETSCAPE2.0':
                assert len(data) == 2 and len(data[1]) == 3 and data[1][0] == 1
                loop = struct.unpack('<H', data[1][1:])[0]
        elif tag == 0x2c:
            x, y, fw, fh, flags = struct.unpack('<HHHHB', read(9))
            local_table = read(3 * 2 ** ((flags & 7) + 1)) if flags & 128 else b''
            read(1)  # LZW minimum code size; independent decoders validate image data.
            blocks()
            assert gce is not None, '缺少帧控制信息'
            frames.append({'rect': [x, y, fw, fh], 'transparent': bool(gce[0] & 1),
                           'disposal': (gce[0] >> 2) & 7,
                           'delay_ms': struct.unpack('<H', gce[1:3])[0] * 10,
                           'interlaced': bool(flags & 64), 'local_palette': bool(flags & 128),
                           'palette_matches_global': not local_table or local_table == global_table})
            gce = None
        else:
            raise AssertionError(f'未知 GIF 区块: {tag}')
    return {'header': header.decode(), 'size': [width, height], 'frames': frames,
            'loop': loop, 'global_colors': global_colors, 'bytes': len(raw),
            'sha256': hashlib.sha256(raw).hexdigest()}


def validate(path, ffmpeg, source_gif=None, expected_seconds=None, fps=None):
    report = inspect_gif(path)
    assert report['header'] == 'GIF89a', '交付要求 GIF89a'
    assert report['bytes'] < 10_000_000, '最终文件超过 10 MB'
    assert report['loop'] == 0 and report['global_colors'], '缺少循环或全局调色板'
    assert len(report['frames']) > 1, '交付文件不是多帧动图'
    width, height = report['size']
    for f in report['frames']:
        assert f['rect'] == [0, 0, width, height], '存在局部帧或偏移帧'
        assert not f['transparent'] and not f['interlaced'], '存在透明或交错编码帧'
        assert f['disposal'] == 1 and f['delay_ms'] > 0, '帧处置或延时异常'
        assert f['palette_matches_global'], '局部调色板与全局调色板不一致'
    with Image.open(path) as im:
        assert im.n_frames == len(report['frames'])
        for index, frame in enumerate(report['frames']):
            im.seek(index)
            im.load()
            assert im.info.get('duration') == frame['delay_ms']
            assert im.convert('RGBA').getchannel('A').getextrema() == (255, 255)
    proc = subprocess.run([ffmpeg, '-hide_banner', '-loglevel', 'error', '-i', str(path),
                           '-f', 'null', '-'], capture_output=True, text=True, check=True)
    assert not proc.stderr, proc.stderr
    duration = sum(f['delay_ms'] for f in report['frames']) / 1000
    if expected_seconds is not None:
        assert fps and fps > 0, '时长校验需指定输出帧率'
        assert abs(duration - expected_seconds) <= 1 / fps + 0.03, '时长与输入不符'
    if source_gif:
        with Image.open(source_gif) as src, Image.open(path) as dst:
            assert src.size == dst.size and src.n_frames == dst.n_frames
            for index in range(src.n_frames):
                src.seek(index)
                dst.seek(index)
                assert src.info.get('duration') == dst.info.get('duration'), '逐帧延时发生变化'
                assert ImageChops.difference(src.convert('RGB'), dst.convert('RGB')).getbbox() is None, '逐帧像素发生变化'
        report['source_gif_pixels_and_timings_identical'] = True
    return {'file': str(path), 'bytes': report['bytes'], 'MB': report['bytes'] / 1_000_000,
            'size': report['size'], 'frames': len(report['frames']), 'duration_seconds': duration,
            'header': report['header'], 'loop': report['loop'], 'profile': 'passed',
            'source_gif_pixels_and_timings_identical': True if source_gif else None, 'sha256': report['sha256']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('gif', type=Path)
    parser.add_argument('--ffmpeg', default=shutil.which('ffmpeg'))
    parser.add_argument('--source-gif', type=Path)
    parser.add_argument('--expected-seconds', type=float)
    parser.add_argument('--fps', type=float)
    args = parser.parse_args()
    if not args.ffmpeg:
        try:
            import imageio_ffmpeg
            args.ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError:
            parser.error('请安装 FFmpeg 或通过 --ffmpeg 指定已验证的完整二进制路径')
    print(json.dumps(validate(args.gif, args.ffmpeg, args.source_gif,
                              args.expected_seconds, args.fps), ensure_ascii=False, indent=2))
