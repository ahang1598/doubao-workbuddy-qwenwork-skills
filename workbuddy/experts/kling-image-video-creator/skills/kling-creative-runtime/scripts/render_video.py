#!/usr/bin/env python3
"""Render local clips, supplied audio and timed captions. No remote generation or network."""
import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


def run(args, **kwargs):
    return subprocess.run([str(x) for x in args], check=True, capture_output=True, text=True, **kwargs).stdout


def probe(path):
    return json.loads(run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', path]))


def number(v, name, minimum=0):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < minimum:
        raise ValueError(f'{name} must be a finite number >= {minimum}')
    return v


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def local_file(base, value):
    if not isinstance(value, str) or '://' in value:
        raise ValueError('Only explicit local media files are supported')
    path = (base / value).resolve(strict=True)
    if not path.is_file():
        raise ValueError('Media must be a file')
    return path


def ass_time(seconds):
    centis = round(seconds * 100)
    return f'{centis//360000}:{centis//6000%60:02}:{centis//100%60:02}.{centis%100:02}'


def prepare(timeline, base):
    width, height, fps = timeline.get('width', 720), timeline.get('height', 1280), timeline.get('fps', 30)
    for name, value in [('width', width), ('height', height), ('fps', fps)]:
        if type(value) is not int or value < 1:
            raise ValueError(name + ' must be a positive integer')
    if width % 2 or height % 2 or width > 4096 or height > 4096 or fps > 60:
        raise ValueError('Use even dimensions <=4096 and fps <=60')
    shots = timeline.get('shots', [])
    if not shots:
        raise ValueError('At least one actual clip is required')
    prepared = []; duration = 0
    for shot in shots:
        path = local_file(base, shot['file']); info = probe(path)
        if not any(s['codec_type'] == 'video' for s in info['streams']):
            raise ValueError('Shot has no video stream')
        available = float(info['format']['duration'])
        start = number(shot.get('in', 0), 'shot.in')
        end = number(shot.get('out', available), 'shot.out')
        if end <= start or end > available + 0.001:
            raise ValueError('Shot trim is outside the source duration')
        keep = shot.get('keep_audio', True)
        if type(keep) is not bool:
            raise ValueError('keep_audio must be boolean')
        # Align each segment to an integral number of video frames.
        frames = int((end - start) * fps + 1e-6)
        if frames < 1:
            raise ValueError('Shot shorter than one output frame')
        length = frames / fps
        prepared.append({'path': path, 'start': start, 'length': length, 'timeline_start': duration,
                         'audio': keep and any(s['codec_type'] == 'audio' for s in info['streams'])})
        duration += length
    tracks = []
    for track in timeline.get('audio', []):
        path = local_file(base, track['file']); info = probe(path)
        if not any(s['codec_type'] == 'audio' for s in info['streams']):
            raise ValueError('Audio input has no audio stream')
        start = number(track.get('start', 0), 'audio.start')
        gain = number(track.get('gain', 1), 'audio.gain')
        source_in = number(track.get('in', 0), 'audio.in')
        if start >= duration or source_in >= float(info['format']['duration']) or gain > 4:
            raise ValueError('Audio offset/gain outside supported range')
        tracks.append({'path': path, 'start': start, 'source_in': source_in, 'gain': gain})
    captions = timeline.get('captions', [])
    for cap in captions:
        a = number(cap['start'], 'caption.start'); b = number(cap['end'], 'caption.end')
        if a >= b or b > duration + 0.001 or not isinstance(cap['text'], str) or not cap['text'].strip():
            raise ValueError('Caption needs non-empty text and a time window within the output')
        if any(ord(c) < 32 and c != '\n' for c in cap['text']):
            raise ValueError('Caption contains unsupported control characters')
    return width, height, fps, prepared, tracks, captions, duration


def render(timeline_path, output):
    for tool in ['ffmpeg', 'ffprobe']:
        if not shutil.which(tool):
            raise ValueError(tool + ' unavailable; keep the timeline as pending, do not claim a rendered video')
    timeline_path = Path(timeline_path).resolve(strict=True); output = Path(output).resolve()
    report_path = output.with_suffix('.delivery.json')
    if output.exists() or report_path.exists():
        raise ValueError('Use a new version filename; output already exists')
    raw = json.loads(timeline_path.read_text())
    mute = raw.get('mute', False)
    if type(mute) is not bool:
        raise ValueError('mute must be boolean')
    if mute and raw.get('audio'):
        raise ValueError('A muted timeline cannot include added audio tracks')
    width, height, fps, shots, tracks, captions, duration = prepare(raw, timeline_path.parent)
    filters = run(['ffmpeg', '-hide_banner', '-filters'])
    if captions and not re.search(r'\bsubtitles\s', filters):
        raise ValueError('This ffmpeg lacks libass subtitles; captions remain unrendered')
    font = raw.get('font', 'Arial')
    if not isinstance(font, str) or not re.fullmatch(r'[\w .-]{1,80}', font):
        raise ValueError('Unsupported font name')
    if not output.parent.is_dir():
        output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.render-', dir=output.parent) as scratch:
        tmp = Path(scratch)
        for i, shot in enumerate(shots):
            args = ['ffmpeg', '-v', 'error', '-nostdin', '-y', '-ss', shot['start'], '-i', shot['path']]
            if not shot['audio']:
                args += ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo']
            args += ['-t', shot['length'], '-map', '0:v:0', '-map', '0:a:0' if shot['audio'] else '1:a:0',
                     '-vf', f'scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},setpts=PTS-STARTPTS',
                     '-af', 'aresample=48000,apad,asetpts=PTS-STARTPTS', '-c:v', 'libx264', '-preset', 'fast',
                     '-pix_fmt', 'yuv420p', '-c:a', 'pcm_s16le', '-ar', '48000', '-ac', '2', '-video_track_timescale', '90000', tmp/f'{i}.mov']
            run(args)
        (tmp/'clips.txt').write_text(''.join(f"file '{i}.mov'\n" for i in range(len(shots))))
        run(['ffmpeg', '-v', 'error', '-nostdin', '-y', '-f', 'concat', '-safe', '1', '-i', 'clips.txt', '-c', 'copy', 'joined.mov'], cwd=tmp)
        args = ['ffmpeg', '-v', 'error', '-nostdin', '-y', '-i', 'joined.mov']
        for track in tracks:
            args += ['-ss', track['source_in'], '-i', track['path']]
        if tracks:
            graph = ['[0:a]asetpts=PTS-STARTPTS[a0]']
            for i, track in enumerate(tracks, 1):
                graph += [f'[{i}:a]aresample=48000,asetpts=PTS-STARTPTS,volume={track["gain"]},adelay={round(track["start"]*1000)}:all=1[a{i}]']
            graph += [''.join(f'[a{i}]' for i in range(len(tracks)+1))+f'amix=inputs={len(tracks)+1}:duration=first:normalize=0,alimiter=limit=0.95:level=false[mixed]']
            args += ['-filter_complex', ';'.join(graph), '-map', '0:v:0', '-map', '[mixed]']
        else:
            args += ['-map', '0:v:0', '-map', '0:a:0']
        if captions:
            header = f'''[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font},{max(16,round(height*.045))},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,2,0,2,24,24,{round(height*.06)},1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
            for c in captions:
                # Do not allow user text to inject ASS override tags or drawing commands.
                value = c['text'].replace('\\', '＼').replace('{', '｛').replace('}', '｝').replace('\n', '\\N')
                header += f'Dialogue: 0,{ass_time(c["start"])},{ass_time(c["end"])},Default,,0,0,0,,{value}\n'
            (tmp/'captions.ass').write_text(header)
            args += ['-vf', 'subtitles=filename=captions.ass']
        args += ['-t', duration, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'fast', '-c:a', 'aac',
                 '-ar', '48000', '-ac', '2', '-movflags', '+faststart', 'final.mp4']
        if mute:
            args[-1:-1] = ['-an']
        run(args, cwd=tmp)
        info = probe(tmp/'final.mp4')
        video = next(s for s in info['streams'] if s['codec_type'] == 'video')
        if (video['width'], video['height']) != (width, height) or abs(float(info['format']['duration'])-duration) > max(.15,2/fps):
            raise ValueError('Rendered dimensions or duration failed verification')
        if mute and any(s['codec_type'] == 'audio' for s in info['streams']):
            raise ValueError('Muted delivery must not contain an audio stream')
        samples_dir = output.parent/(output.stem+'.frames')
        if samples_dir.exists():
            raise ValueError('Sample directory exists; use a new version filename')
        (tmp/'frames').mkdir()
        cuts = [s['timeline_start'] for s in shots[1:]]
        times = {max(0, min(duration-1/fps, x)) for x in [0, duration/2, duration-1/fps]
                 + [t+offset/fps for t in cuts for offset in (-1, 0, 1)]
                 + [(c['start']+c['end'])/2 for c in captions]}
        for i, time in enumerate(sorted(times)):
            run(['ffmpeg', '-v', 'error', '-nostdin', '-ss', time, '-i', tmp/'final.mp4', '-frames:v', '1', tmp/'frames'/f'{i:03}.png'])
        evidence = {'status': 'rendered_not_creatively_reviewed', 'technical_checks': 'passed',
                    'creative_review': 'pending', 'audio_review': 'pending', 'timeline': str(timeline_path),
                    'timeline_sha256': sha(timeline_path), 'duration': duration, 'probe': info,
                    'sources': [{'file': str(x['path']), 'sha256': sha(x['path'])} for x in shots+tracks],
                    'output': str(output), 'sha256': sha(tmp/'final.mp4'), 'sample_times': sorted(times),
                    'cut_times': cuts, 'muted': mute,
                    'samples': str(samples_dir), 'captions_rendered': len(captions),
                    'note': 'Inspect actual frames, transitions and audio before marking the assembly accepted.'}
        # Exclusive publication prevents overwriting an existing user file, including a race.
        os.link(tmp/'final.mp4', output)
        shutil.move(tmp/'frames', samples_dir)
        with report_path.open('x') as f:
            json.dump(evidence, f, ensure_ascii=False, indent=2);f.write('\n')
        return evidence


def main():
    p = argparse.ArgumentParser(description=__doc__);p.add_argument('timeline');p.add_argument('output')
    a = p.parse_args()
    try:
        result = render(a.timeline, a.output)
        print(json.dumps({k:result[k] for k in ['status','output','samples','duration']},ensure_ascii=False))
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as e:
        message = (e.stderr or str(e))[-1200:] if isinstance(e, subprocess.CalledProcessError) else str(e)
        p.exit(1,message+'\n')

if __name__ == '__main__':main()
