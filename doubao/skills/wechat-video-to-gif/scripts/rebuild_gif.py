from pathlib import Path
from PIL import Image, GifImagePlugin, ImageChops
import numpy as np
import json
import sys

assert len(sys.argv) == 3, '用法：python3 rebuild_gif.py input.gif output.gif'
src, target = map(Path, sys.argv[1:3])
assert src.resolve() != target.resolve() and not target.exists(), '输出需另存，不能覆盖现有文件'
raw = src.read_bytes()
assert raw[:3] == b'GIF' and raw[10] & 128
count = 2 ** ((raw[10] & 7) + 1)
palette = raw[13:13 + 3 * count]
colors = np.frombuffer(palette, dtype=np.uint8).reshape(count, 3).astype(np.uint32)
keys = (colors[:, 0] << 16) | (colors[:, 1] << 8) | colors[:, 2]
order = np.argsort(keys)
sorted_keys = keys[order]
frames, durations = [], []
with Image.open(src) as image:
    for index in range(image.n_frames):
        image.seek(index)
        rgba = image.convert('RGBA')
        assert rgba.getchannel('A').getextrema() == (255, 255), '存在真实透明区域，需明确合成背景，不能直接使用此修复器'
        rgb = rgba.convert('RGB')
        array = np.asarray(rgb, dtype=np.uint32)
        pixel_keys = (array[:, :, 0] << 16) | (array[:, :, 1] << 8) | array[:, :, 2]
        locations = np.searchsorted(sorted_keys, pixel_keys)
        assert (locations < count).all(), '合成帧含全局调色板以外的颜色，需重新建立统一调色板'
        assert (sorted_keys[locations] == pixel_keys).all(), '合成帧含全局调色板以外的颜色，需重新建立统一调色板'
        indices = order[locations].astype(np.uint8)
        frame = Image.frombytes('P', rgb.size, indices.tobytes())
        frame.putpalette(palette)
        assert ImageChops.difference(rgb, frame.convert('RGB')).getbbox() is None
        frame.info.clear()
        frames.append(frame)
        durations.append(image.info['duration'])
target.parent.mkdir(exist_ok=True, parents=True)
with target.open('wb') as f:
    for block in GifImagePlugin._get_global_header(frames[0], {'loop': 0, 'duration': durations[0], 'background': raw[11]}):
        f.write(block)
    for frame, duration in zip(frames, durations):
        GifImagePlugin._write_frame_data(f, frame, (0, 0), {'duration': duration, 'disposal': 1, 'optimize': False, 'include_color_table': False})
    f.write(b';')
with Image.open(src) as original, Image.open(target) as repaired:
    assert repaired.n_frames == original.n_frames
    assert repaired.info['version'] == b'GIF89a' and repaired.info['loop'] == 0
    assert repaired.size == original.size
    for index, duration in enumerate(durations):
        original.seek(index)
        repaired.seek(index)
        repaired.load()
        assert repaired.info['duration'] == duration and 'transparency' not in repaired.info
        assert ImageChops.difference(original.convert('RGB'), repaired.convert('RGB')).getbbox() is None
report = {'source': str(src), 'output': str(target), 'bytes': target.stat().st_size,
          'MB': target.stat().st_size / 1_000_000, 'frames': len(frames),
          'size': frames[0].size, 'duration_ms': sum(durations),
          'all_frame_pixels_and_timings_identical': True, 'full_opaque_frames': True,
          'loop': 0, 'header': target.read_bytes()[:6].decode()}
target.with_suffix('.json').write_text(json.dumps(report, ensure_ascii=False, indent=2))
print(json.dumps(report, ensure_ascii=False, indent=2))
