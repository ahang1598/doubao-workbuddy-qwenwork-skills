#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Production tools: source audio analysis, cues, frames and keying."""
import sys
sys.dont_write_bytecode = True
import argparse
from array import array
import json
import hashlib
import math
import re
import statistics
from pathlib import Path
import subprocess
import tempfile
from fractions import Fraction




def probe(video, count=False):
    args = ['ffprobe', '-v', 'error'] + (['-count_frames'] if count else [])
    result = subprocess.run(args + ['-show_streams', '-show_format', '-of', 'json', str(video)], capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def sheet(a):
    if not 1 <= a.samples <= 60 or not 1 <= a.columns <= 12 or not 64 <= a.width <= 1920:
        raise ValueError('samples 1..60, columns 1..12, width 64..1920')
    data = probe(a.video)
    video = next((s for s in data['streams'] if s['codec_type'] == 'video'), None)
    if not video:
        raise ValueError('No video stream')
    duration = float(video.get('duration', data['format']['duration']))
    times = [float(x) for x in a.times.split(',')] if a.times else [duration * (i + .5) / a.samples for i in range(a.samples)]
    if not 1 <= len(times) <= 60 or any(not math.isfinite(t) or not 0 <= t < duration for t in times):
        raise ValueError('times must be within [0, duration), 1..60 samples')
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='video-contact-') as tmp:
        for i, t in enumerate(times):
            frame = Path(tmp) / f'{i:03}.png'
            subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', str(t), '-i', str(a.video), '-frames:v', '1', '-vf', f'scale={a.width}:-2', str(frame)], check=True)
            if not frame.is_file():
                raise ValueError(f'No decoded frame at {t}; choose an earlier sample')
        rows = math.ceil(len(times) / a.columns)
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-framerate', '1', '-i', str(Path(tmp) / '%03d.png'), '-vf', f'tile={a.columns}x{rows}:nb_frames={len(times)}:padding=8:margin=8:color=0x181818', '-frames:v', '1', str(a.out)], check=True)
    print(json.dumps(dict(out=str(a.out), times=times)))
    return 0


def keying(a):
    """Chroma-key a uniform green/blue screen into an alpha-bearing deliverable.
    Output type follows the target: directory -> PNG sequence, .webm -> VP9 alpha,
    .mov -> ProRes 4444 alpha."""
    color = a.color.lstrip('#')
    if not re.fullmatch(r'[0-9A-Fa-f]{6}', color):
        raise ValueError('--color must be 6 hex digits, e.g. 00FF00 or 0000FF')
    if not 0.01 <= a.similarity <= 1 or not 0 <= a.blend <= 1:
        raise ValueError('similarity must lie in 0.01..1 and blend in 0..1')
    if not a.input.is_file():
        raise ValueError(f'input not found: {a.input}')
    vf = f'colorkey=0x{color}:{a.similarity}:{a.blend}'
    out = a.out
    suffix = out.suffix.lower()
    cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(a.input)]
    if out.is_dir() or suffix == '':
        out.mkdir(parents=True, exist_ok=True)
        cmd += ['-vf', vf, '-an', str(out / 'frame-%08d.png')]
        kind = 'png sequence'
    elif suffix == '.webm':
        # yuva420p keeps the alpha plane; auto-alt-ref must be off or libvpx
        # uses alternate reference frames that discard transparency.
        cmd += ['-vf', vf, '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p',
                '-auto-alt-ref', '0', '-b:v', '0', '-crf', '32',
                '-c:a', 'libopus', '-b:a', '128k', str(out)]
        kind = 'vp9 alpha webm'
    elif suffix == '.mov':
        cmd += ['-vf', vf, '-c:v', 'prores_ks', '-profile:v', '4', '-pix_fmt', 'yuva444p10le',
                '-c:a', 'pcm_s16le', str(out)]
        kind = 'prores 4444 alpha mov'
    elif suffix == '.gif':
        raise ValueError('GIF has no alpha channel; use PNG sequence, alpha WebM or ProRes MOV')
    else:
        raise ValueError('output target must be a directory (PNG sequence), .webm or .mov')
    subprocess.run(cmd, check=True)
    report = dict(ok=True, out=str(out), kind=kind, color=f'#{color}',
                  similarity=a.similarity, blend=a.blend)
    print(json.dumps(report))
    return 0


def analyze_signal(samples, rate, silence=-35, min_pause=.25, bpm=None, offset=None):
    hop = max(1, round(rate * .02))
    energy = [math.sqrt(sum((x / 32768) ** 2 for x in samples[i:i+hop]) / len(samples[i:i+hop])) for i in range(0, len(samples), hop)]
    if not energy:
        raise ValueError('empty audio')
    dt = hop / rate
    duration = len(samples) / rate
    levels = [20 * math.log10(max(v, 1e-6)) for v in energy]
    pauses, start = [], None
    for i, db in enumerate(levels + [0]):
        if db < silence and start is None:
            start = i * dt
        elif db >= silence and start is not None:
            end = min(i * dt, duration)
            if end-start >= min_pause:
                pauses.append(dict(start=round(start, 4), end=round(end, 4)))
            start = None
    novelty = [0] + [max(0, energy[i]-energy[i-1]) for i in range(1, len(energy))]
    onsets = []
    for i in range(1, len(novelty)-1):
        window = novelty[max(0, i-25):min(len(novelty), i+26)]
        threshold = statistics.mean(window) + .5 * statistics.pstdev(window)
        if novelty[i] > max(threshold, .001) and novelty[i] >= novelty[i-1] and novelty[i] > novelty[i+1] and (not onsets or i*dt-onsets[-1] >= .12):
            onsets.append(round(i*dt, 4))
    confidence, estimated = 0, None
    if len(novelty)*dt >= 4:
        scores = []
        for lag in range(max(1, round(60/180/dt)), min(len(novelty)//2, round(60/60/dt))+1):
            left, right = novelty[:-lag], novelty[lag:]
            denominator = math.sqrt(sum(v*v for v in left)*sum(v*v for v in right))
            score = sum(x*y for x,y in zip(left,right))/denominator if denominator else 0
            scores.append((score, lag))
        if scores:
            best = max(score for score, _ in scores)
            tied = [(score, lag) for score, lag in scores if score >= best-.03]
            onset_period = statistics.median(b-a for a,b in zip(onsets,onsets[1:])) if len(onsets)>2 else None
            confidence, lag = min(tied,key=lambda row: abs(row[1]*dt-onset_period) if onset_period else row[1])
            if confidence >= .25:
                estimated = 60/(lag*dt)
    tempo = bpm if bpm is not None else estimated
    beats, phase = [], None
    if tempo is not None and (bpm is not None or confidence >= .35):
        period = 60/tempo
        if offset is not None:
            phase = offset % period
        else:
            bins = max(1, round(period/dt))
            phase_scores = [0.] * bins
            for i,v in enumerate(novelty):
                phase_scores[round((i*dt % period)/period*bins) % bins] += v
            phase = max(range(bins),key=lambda i: phase_scores[i])/bins*period
        beats = [round(phase+i*period, 4) for i in range(math.ceil(duration/period)) if phase+i*period < duration]
    contour = [dict(time=round(i*dt,4), db=round(statistics.mean(levels[i:i+5]),2)) for i in range(0,len(levels),5)]
    return dict(duration=duration, pauses=pauses, energy=contour, onsets=onsets, tempo=dict(bpm=round(tempo,3) if tempo else None, confidence=round(confidence,3), source='manual' if bpm else 'estimated', beatOffset=round(phase,4) if phase is not None else None), beats=beats, timing='candidate_beats_require_review')


def select_cues(targets, candidates, fps, max_shift=.12):
    """Choose nearby attacks only; retain design time in rests/decays.
    This does not certify musical beats or select artistically suitable accents.
    """
    if not math.isfinite(fps) or fps <= 0 or not math.isfinite(max_shift) or max_shift < 0:
        raise ValueError('fps must be positive; max-shift must be nonnegative')
    if not targets or any(not math.isfinite(t) or t < 0 for t in targets):
        raise ValueError('Need finite nonnegative target times')
    frames = [math.floor(t*fps+.5) for t in targets]
    if any(b <= a for a,b in zip(frames,frames[1:])):
        raise ValueError('Target frames must increase strictly')
    attacks = sorted(set(t for t in candidates if isinstance(t,(int,float)) and math.isfinite(t) and t >= 0))
    result = []
    for i,(target,fallback) in enumerate(zip(targets,frames)):
        low = (result[-1]['frame']+1) if result else 0
        high = frames[i+1]-1 if i+1<len(frames) else math.inf
        nearby = [a for a in attacks if abs(a-target)<=max_shift and low<=math.floor(a*fps+.5)<=high]
        chosen = min(nearby,key=lambda a:abs(a-target)) if nearby else None
        frame = math.floor(chosen*fps+.5) if chosen is not None else fallback
        result.append(dict(requestedTime=target, time=frame/fps, frame=frame,
                           candidateTime=chosen, matched=chosen is not None,
                           shift=round(frame/fps-target,6)))
    return result


def cues(a):
    report = json.loads(a.analysis.read_text())
    targets = [float(t) for t in a.targets.split(',')]
    if report.get('duration') is not None and any(t>=report['duration'] for t in targets):
        raise ValueError('Cue target outside analyzed audio')
    rows = select_cues(targets, report['onsets'], a.fps, a.max_shift)
    value = dict(source=report.get('source'), kind='nearby_onset_candidates_not_verified_beats',
                 fps=a.fps, maxShift=a.max_shift, cues=rows)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(out=str(a.out), matched=sum(c['matched'] for c in rows), retained=sum(not c['matched'] for c in rows))))
    return 0


def analyze(a):
    if not math.isfinite(a.silence) or not math.isfinite(a.min_pause) or a.min_pause <= 0:
        raise ValueError('silence must be finite; min-pause must be positive')
    if a.bpm is not None and (not math.isfinite(a.bpm) or a.bpm <= 0):
        raise ValueError('bpm must be positive and finite')
    if a.beat_offset is not None and (a.bpm is None or not math.isfinite(a.beat_offset)):
        raise ValueError('beat-offset requires an explicit bpm and finite seconds')
    result = subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(a.audio),'-vn','-ac','1','-ar','16000','-f','s16le','pipe:1','-vn','-af','ebur128=peak=true','-f','null','-'],capture_output=True,check=True)
    samples = array('h'); samples.frombytes(result.stdout)
    if sys.byteorder != 'little':
        samples.byteswap()
    report = analyze_signal(samples,16000,a.silence,a.min_pause,a.bpm,a.beat_offset)
    digest=hashlib.sha256()
    with a.audio.open('rb') as source:
        for block in iter(lambda: source.read(1024*1024),b''): digest.update(block)
    report['source'] = dict(path=str(a.audio.resolve()), sha256=digest.hexdigest())
    loudness = result.stderr.decode('utf-8',errors='replace')
    def last_number(pattern):
        values=re.findall(pattern,loudness)
        value=float(values[-1]) if values else None
        return value if value is not None and math.isfinite(value) else None
    report['loudness'] = dict(integratedLUFS=last_number(r'I:\s+(-?[\d.]+) LUFS'),truePeakDBFS=last_number(r'Peak:\s+(-?[\d.]+) dBFS'))
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    if a.plot:
        points = ' '.join(f"{20+960*p['time']/report['duration']:.2f},{170-140*(max(-80,p['db'])+80)/80:.2f}" for p in report['energy'])
        beat_lines = ''.join(f'<line x1="{20+960*t/report["duration"]:.2f}" x2="{20+960*t/report["duration"]:.2f}" y1="20" y2="175" stroke="#294c44"/>' for t in report['beats'])
        svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="200" viewBox="0 0 1000 200"><rect width="1000" height="200" fill="#101923"/>{beat_lines}<polyline points="{points}" fill="none" stroke="#70e7b3" stroke-width="2"/><text x="20" y="192" fill="#eaf2f8" font-size="12">Energy (dBFS) / time (seconds); vertical lines: candidate beats</text></svg>'
        a.plot.parent.mkdir(parents=True,exist_ok=True); a.plot.write_text(svg,encoding='utf-8')
    print(json.dumps(dict(out=str(a.out),duration=report['duration'],pauses=len(report['pauses']),onsets=len(report['onsets']),tempo=report['tempo'])))
    return 0

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    s = sub.add_parser('sheet', help='extract actual encoded frames')
    s.add_argument('video', type=Path); s.add_argument('--out', type=Path, required=True)
    s.add_argument('--samples', type=int, default=6); s.add_argument('--columns', type=int, default=3)
    s.add_argument('--width', type=int, default=480); s.add_argument('--times', help='comma-separated seconds')
    n = sub.add_parser('analyze', help='measure audio energy, pauses, loudness and candidate beats')
    n.add_argument('audio', type=Path); n.add_argument('--out', type=Path, required=True); n.add_argument('--plot', type=Path)
    n.add_argument('--silence', type=float, default=-35); n.add_argument('--min-pause', type=float, default=.25)
    n.add_argument('--bpm', type=float); n.add_argument('--beat-offset', type=float)
    c = sub.add_parser('cues', help='select nearby onset candidates without dragging actions across rests')
    c.add_argument('--analysis',type=Path,required=True); c.add_argument('--targets',required=True)
    c.add_argument('--fps',type=float,required=True); c.add_argument('--max-shift',type=float,default=.12)
    c.add_argument('--out',type=Path,required=True)
    k = sub.add_parser('keying', help='chroma-key green/blue screen into alpha')
    k.add_argument('input', type=Path); k.add_argument('out', type=Path)
    k.add_argument('--color', default='00FF00', help='hex key color without #; 00FF00 green, 0000FF blue')
    k.add_argument('--similarity', type=float, default=.30); k.add_argument('--blend', type=float, default=.10)
    a = p.parse_args()
    try:
        status = {'sheet': sheet, 'analyze': analyze, 'cues': cues, 'keying': keying}[a.command](a)
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as e:
        p.error(str(e))
    raise SystemExit(status)


if __name__ == '__main__':
    main()
