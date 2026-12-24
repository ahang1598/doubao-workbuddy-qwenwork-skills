#!/usr/bin/env python3
"""Run declared independent production commands concurrently, then render once."""
import argparse
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import threading


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for data in iter(lambda: stream.read(1024*1024), b''):
            h.update(data)
    return h.hexdigest()


def paths(root, values):
    result = []
    for value in values:
        path = (root / value).resolve()
        if not path.is_relative_to(root):
            raise ValueError('Task files must be inside the project: ' + value)
        result.append(path)
    return result


def fingerprint(root, task):
    files = paths(root, task.get('inputs', []))
    # Commands, environment overrides and all declared inputs govern reuse.
    data = [task, [(str(p.relative_to(root)), sha(p)) for p in files]]
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


class ExternalState:
    """Durable external attempts; an interrupted submission is never silently repeated."""
    def __init__(self, path):
        self.path = path
        self.lock = threading.Lock()
        self.data = json.loads(path.read_text()) if path.exists() else {}

    def get(self, key):
        with self.lock:
            return dict(self.data.get(key, {}))

    def put(self, key, value):
        with self.lock:
            self.data[key] = value
            temp = self.path.with_suffix('.tmp')
            temp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2)+'\n')
            temp.replace(self.path)


def execute(root, task, log_dir, previous, resume, external_state=None):
    started = time.time()
    outputs = paths(root, task.get('outputs', []))
    external = task.get('external', False)
    cacheable = task.get('cache', False) and bool(outputs)
    identity = {k: task[k] for k in ('argv','env','inputs','outputs','requestId') if k in task} if external else task
    key = fingerprint(root, identity) if external or cacheable else None
    saved = external_state.get(task['id']) if external else previous
    def result(**values):
        return {'started': started, 'finished': time.time(), 'seconds': time.time()-started,
                'fingerprint': key, 'reused': False, **({'requestId':task['requestId']} if external else {}), **values}
    def hashes():
        return {str(p.relative_to(root)): sha(p) for p in outputs if p.is_file()}
    same = saved.get('fingerprint') == key
    if (external or resume and cacheable) and same and saved.get('status') == 'success':
        actual = hashes()
        if len(actual) == len(outputs) and actual == saved.get('outputHashes'):
            return {**saved, **result(status='success', reused=True), 'outputHashes': actual}
        if external:
            return result(status='failed', error='External result changed or is missing; receive the original job result, do not submit again', attempts=saved.get('attempts', 0))
    same_request = external and saved.get('requestId') == task['requestId']
    attempts = saved.get('attempts', 0) if same_request else 0
    if same_request and not same and saved.get('status') == 'success':
        return result(status='failed', error='Inputs changed after successful external work; a new authorized request needs a new requestId', attempts=attempts)
    if same_request and saved.get('status') in ('running', 'unresolved'):
        return result(status='failed', error='External command was interrupted; resolve the original job before continuing', attempts=attempts)
    if external and attempts >= 2:
        return result(status='failed', error='External attempt limit reached; requires a new explicit user request', attempts=attempts)
    target = log_dir / (task['id'] + '.log')
    with target.open('ab' if external else 'wb') as log:
        while True:
            attempts += 1
            if external:
                external_state.put(task['id'], result(status='running', attempts=attempts))
            try:
                child = subprocess.run(task['argv'], cwd=root, env={**os.environ, **task.get('env', {}), **({'CVS_EXTERNAL_ATTEMPT': str(attempts)} if external else {})}, stdout=log, stderr=subprocess.STDOUT)
            except OSError as error:
                # No remote command ran; keep this execution failure separate from a completed request.
                value = result(status='failed', error=str(error), attempts=attempts-1, outputHashes={}, log=str(target))
                if external: external_state.put(task['id'], value)
                return value
            missing = [str(p.relative_to(root)) for p in outputs if not p.is_file()]
            success = child.returncode == 0 and not missing
            if external and child.returncode == 0 and missing:
                value = result(status='unresolved', exitCode=0, attempts=attempts, missingOutputs=missing,
                               error='External command returned success without its result receipt; resolve the original job', log=str(target))
                external_state.put(task['id'], value)
                return value
            value = result(status='success' if success else 'failed', exitCode=child.returncode,
                           missingOutputs=missing, attempts=attempts, outputHashes=hashes() if external or cacheable else {}, log=str(target))
            if external: external_state.put(task['id'], value)
            if success or not external or attempts >= 2:
                return value
            # One retry only. Async wrappers must first resolve any real job ID already returned.


def prepare(root, tasks):
    by_id = {}
    for task in tasks:
        key = task.get('id', '')
        if not key or not all(c.isalnum() or c in '-_' for c in key) or key in by_id:
            raise ValueError('Need unique task IDs containing letters, numbers, - or _')
        if not isinstance(task.get('argv'), list) or not task['argv'] or not all(isinstance(v, str) for v in task['argv']):
            raise ValueError('argv must be a nonempty string array: ' + key)
        if not isinstance(task.get('env', {}), dict) or not all(isinstance(k, str) and isinstance(v, str) for k,v in task.get('env', {}).items()):
            raise ValueError('env must contain string values: ' + key)
        for flag in ('external', 'required', 'cache'):
            if flag in task and type(task[flag]) is not bool: raise ValueError(flag + ' must be boolean: ' + key)
        if task.get('external') and (not task.get('inputs') or not task.get('outputs') or not isinstance(task.get('requestId'), str) or not task['requestId']):
            raise ValueError('External tasks need inputs, outputs and a stable requestId: ' + key)
        paths(root, task.get('inputs', []) + task.get('outputs', []) + task.get('writes', []))
        by_id[key] = task
    ancestors = {}
    def visit(key, stack):
        if key not in by_id: raise ValueError('Unknown dependency: ' + key)
        if key in stack: raise ValueError('Cyclic task dependencies: ' + key)
        if key not in ancestors:
            ancestors[key] = set()
            for parent in by_id[key].get('needs', []):
                ancestors[key].add(parent)
                ancestors[key].update(visit(parent, stack | {key}))
        return ancestors[key]
    for key in by_id: visit(key, set())
    def overlap(a,b): return a == b or a.is_relative_to(b) or b.is_relative_to(a)
    keys = list(by_id)
    for i,key in enumerate(keys):
        writes = paths(root, by_id[key].get('outputs', []) + by_id[key].get('writes', []))
        for other in keys[i+1:]:
            other_writes = paths(root, by_id[other].get('outputs', []) + by_id[other].get('writes', []))
            other_reads = paths(root, by_id[other].get('inputs', []))
            reads = paths(root, by_id[key].get('inputs', []))
            conflict = any(overlap(a,b) for a in writes for b in other_writes + other_reads) or any(overlap(a,b) for a in reads for b in other_writes)
            if conflict and other not in ancestors[key] and key not in ancestors[other]:
                raise ValueError('Shared file requires an explicit dependency: ' + key + ' / ' + other)
    return by_id


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=Path('.'))
    parser.add_argument('--jobs', type=Path, help='JSON {tasks:[{id,argv,needs?,inputs?,outputs?,writes?,cache?,env?,required?,external?,requestId?}]}')
    parser.add_argument('--workers', type=int, default=4, help='Concurrent preparation commands; render has its own resource budget')
    parser.add_argument('--resume', action='store_true', help='Reuse opt-in tasks only when input/command/output hashes match')
    parser.add_argument('--render', action='store_true', help='Render after required preparation tasks succeed')
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--replace-audio', type=Path, help='Replace soundtrack only; picture/timeline must be unchanged')
    mode.add_argument('--segments', type=Path, help='Independent complete scene projects for reusable frame assembly')
    mode.add_argument('--stills', nargs='+', help='Combine requested timestamp groups into one render invocation')
    parser.add_argument('--source-video', type=Path, help='Existing unchanged picture for --replace-audio')
    parser.add_argument('--out')
    parser.add_argument('--concurrency', type=int, help='Frame workers; omitted uses automatic resources')
    parser.add_argument('--preset', help='Explicit H.264 encoder preset; omitted preserves project/engine defaults')
    parser.add_argument('--draft', action='store_true', help='Requested working video only')
    parser.add_argument('--scale', type=float, help='Requested still/draft output scale')
    args = parser.parse_args()
    if args.stills and args.draft: parser.error('--draft applies to video output; do not combine it with --stills')
    root = args.project.resolve()
    if not root.is_dir() or args.workers < 1: parser.error('Need an existing project and workers >= 1')
    jobs = (root / args.jobs).resolve() if args.jobs else None
    tasks = json.loads(jobs.read_text())['tasks'] if jobs else []
    if args.render and (args.replace_audio or args.stills or args.segments): parser.error('Choose render, stills or soundtrack replacement')
    output=(root/(args.out or ('out/stills' if args.stills else 'out/main.mp4'))).resolve()
    render_options=[]
    for name in ('concurrency','preset','scale'):
        value=getattr(args,name)
        if value is not None: render_options.extend(['--'+name,str(value)])
    if args.draft: render_options.append('--draft')
    if render_options and not (args.render or args.stills): parser.error('Render options require --render or --stills')
    required_preparation = [t['id'] for t in tasks if t.get('required', True)]
    if args.segments:
        tasks.append({'id':'segments','argv':['python3',str(root/'render_segments.py'),'--project',str(root),'--spec',str((root/args.segments).resolve()),'--out',str(output)],'needs':required_preparation})
    if args.replace_audio:
        if not args.source_video: parser.error('--replace-audio requires --source-video')
        tasks.append({'id':'replace-audio','argv':['python3',str(root/'replace_audio.py'),'--video',str((root/args.source_video).resolve()),'--audio',str((root/args.replace_audio).resolve()),'--out',str(output)],'needs':required_preparation})
    if args.stills:
        # One invocation and one browser/bundle for all currently requested timestamps.
        values=sorted({float(value) for group in args.stills for value in group.split(',')})
        tasks.append({'id':'stills','argv':['node',str(root/'render.mjs'),'--project',str(root),'--stills',','.join(map(str,values)),'--out',str(output),*render_options],'needs':required_preparation})
    if args.render:
        if any(t.get('id') == 'render' for t in tasks): parser.error('The render task ID is reserved with --render')
        tasks.append({'id':'render', 'argv':['node',str(root/'render.mjs'),'--project',str(root),'--out',str(output),*render_options], 'needs':required_preparation})
    if not tasks: parser.error('Supply --jobs and/or an output mode')
    by_id = prepare(root, tasks)
    log_dir = root/'analysis/run'; log_dir.mkdir(parents=True, exist_ok=True)
    receipt = log_dir/'timing.json'
    previous = json.loads(receipt.read_text()).get('tasks', {}) if args.resume and receipt.exists() else {}
    lock = log_dir/'.produce.lock'
    try:
        fd = os.open(lock, os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    except FileExistsError:
        parser.error('A runner owns this project; resolve its state before removing a stale .produce.lock')
    os.write(fd, str(os.getpid()).encode()); os.close(fd)
    try:
        return run_tasks(root, tasks, by_id, log_dir, receipt, previous, args)
    finally:
        lock.unlink()


def run_tasks(root, tasks, by_id, log_dir, receipt, previous, args):
    state = {'started':time.time(), 'tasks':{}}
    external_state = ExternalState(log_dir/'external-state.json')
    required = {key for key,t in by_id.items() if t.get('required', True)}
    def require_parents(key):
        for parent in by_id[key].get('needs', []):
            if parent not in required:
                required.add(parent); require_parents(parent)
    for key in list(required): require_parents(key)
    pending = set(by_id); running = {}
    def save():
        temp = receipt.with_suffix('.tmp'); temp.write_text(json.dumps(state, ensure_ascii=False, indent=2)+'\n'); temp.replace(receipt)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        while pending or running:
            for key in list(pending):
                if len(running) >= args.workers: break
                if all(state['tasks'].get(n, {}).get('status') == 'success' for n in by_id[key].get('needs', [])):
                    running[pool.submit(execute,root,by_id[key],log_dir,previous.get(key,{}),args.resume,external_state)] = key
                    pending.remove(key)
            if not running: break
            done, _ = wait(running, return_when=FIRST_COMPLETED)
            for future in done:
                key = running.pop(future)
                try: result = future.result()
                except Exception as error: result = {'status':'failed','error':str(error)}
                state['tasks'][key] = result
                print(json.dumps({'task':key, **result}, ensure_ascii=False), flush=True)
                save()
    state.update(finished=time.time(), blocked=sorted(pending))
    state['seconds'] = state['finished']-state['started']; save()
    print(json.dumps({'seconds':state['seconds'],'timing':str(receipt)},ensure_ascii=False))
    failed_required = sorted(key for key in required if state['tasks'].get(key, {}).get('status') != 'success')
    state['failedRequired'] = failed_required
    state['optionalFailures'] = sorted(key for key in by_id if key not in required and state['tasks'].get(key, {}).get('status') != 'success')
    save()
    if failed_required: raise SystemExit(1)


if __name__ == '__main__':
    run()
