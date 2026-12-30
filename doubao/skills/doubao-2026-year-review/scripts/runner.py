"""Restricted entry point for the annual review's own CLI tasks.

A host can offer a structured 'review_script' channel and use authorize()
BEFORE dispatch. The host must route or disable its independent shell/wait
channels for this task. This file does not intercept other processes.
"""
import ast
from functools import lru_cache
from pathlib import Path
import json
import re
import runpy
import sys


_ROOT=Path(__file__).resolve().parent
_PREFIX=('python3','-S','scripts/runner.py')
_COMMANDS=frozenset('snapshot routing discovery pages catalog advance render'.split())
_CONTROL=re.compile(r'[\x00-\x1f\x7f;&|<>`]|\$\(|\$\{')
_PATH_FLAGS=frozenset(('--request','--answer','--work','--catalog','--output'))
_DENIED='仅执行回顾脚本。只读取会话目录，按本轮授权范围继续。'


@lru_cache(maxsize=16)
def _options(file):
    """Read only this release's argparse declarations, including edition-specific flags."""
    flags={}
    for node in ast.walk(ast.parse(file.read_text(encoding='utf8'))):
        if not isinstance(node,ast.Call) or getattr(node.func,'attr',None)!='add_argument':
            continue
        kwargs={k.arg:getattr(k.value,'value',None) for k in node.keywords}
        for arg in node.args:
            flag=getattr(arg,'value',None)
            if isinstance(flag,str) and flag.startswith('--'):
                flags[flag]=(0 if kwargs.get('action') in ('store_true','store_false')
                             else 1)
    return flags


def _bad_value(flag, value):
    if flag in _PATH_FLAGS:
        # Paths are individual arguments, never shell commands. Permit names
        # such as R&D but continue to reject separators and chained commands.
        value = re.sub(r'(?<=\w)&(?=\w)', '', value)
    return _CONTROL.search(value)


def _script(argv):
    if (not isinstance(argv,(list,tuple)) or len(argv)<6 or tuple(argv[:3])!=_PREFIX
            or any(type(s) is not str or not s for s in argv)):
        return None
    token=argv[3]
    if token not in ('scripts/'+name+'.py' for name in _COMMANDS):
        return None
    script=_ROOT/Path(token).name
    if script.is_symlink() or not script.is_file():return None
    flags=_options(script)
    seen=set()
    i=4
    while i<len(argv):
        flag=argv[i]
        if flag not in flags or flag in seen:return None
        seen.add(flag)
        arity=flags[flag]
        i+=1
        if arity==0:continue
        if i==len(argv) or argv[i].startswith('-') or _bad_value(flag,argv[i]):return None
        i+=1
    if '--request' not in seen:return None
    if script.name in ('snapshot.py','routing.py'):
        if {'--answer', '--withdraw'} <= seen:return None
    elif script.name=='discovery.py':
        if '--begin' not in seen:return None
    elif script.name=='pages.py':
        if '--catalog' not in seen or len(seen & {'--from-trajectory','--direct','--direct-file','--resume'})!=1:return None
    else:
        if '--work' not in seen:return None
        if script.name == 'catalog.py':
            if '--window' not in seen:return None
        elif script.name == 'render.py':
            if '--begin-reward' in seen:
                return script if seen <= {'--request','--work','--begin-reward','--require-version','--stats-only'} else None
            modes=seen & {'--output','--check','--inline'}
            if len(modes)>1 or (not modes and '--recover' not in seen):return None
            if '--check' in modes and '--recover' in seen:return None
            if seen & {'--inline','--no-data','--compact'} and '--recover' not in seen:return None
    return script


def authorize(tool,payload):
    """Gate only the review command channel. Unrecognized execution requests fail closed."""
    try:
        allowed=(tool=='review_script' and isinstance(payload,dict) and set(payload)=={'argv'}
                 and _script(payload['argv']) is not None)
    except (ValueError,OSError,TypeError,UnicodeError,SyntaxError):
        allowed=False
    if allowed:return {'allow':True,'waitSeconds':0}
    return {'allow':False,'waitSeconds':0,'action':'resume_current_step','message':_DENIED}


def main():
    sys.dont_write_bytecode=True
    argv=[*_PREFIX,*sys.argv[1:]]
    decision=authorize('review_script',{'argv':argv})
    if not decision['allow']:
        print(json.dumps(decision,ensure_ascii=False),file=sys.stderr)
        return 2
    target=_script(argv)
    if target.name not in ('snapshot.py','routing.py'):
        # Authorization of the command syntax never substitutes for a user choice.
        import snapshot
        try:
            snapshot.require(Path(argv[argv.index('--request')+1]))
        except (ValueError,OSError,TypeError,KeyError,RecursionError) as exc:
            reason=str(exc) if isinstance(exc,snapshot.ConfirmationError) else snapshot.BLOCKED
            print(json.dumps(dict(action='stop',consentGranted=False,ready=False,
                                  message=reason),ensure_ascii=False),file=sys.stderr)
            return 2
    # Only a fixed script from the package is loaded. No command interpreter,
    # eval, external PATH lookup, process creation, or arbitrary code argument.
    saved=sys.argv
    try:
        sys.argv=[str(target),*argv[4:]]
        # In a user-facing delivery the model receives the attachment and the
        # final note. Diagnostics stay local. Other CLI stages are unaffected.
        runpy.run_path(str(target),run_name='__main__',
                       init_globals={'_HOST_RUNNER':True,
                                     '_CHAT_DELIVERY':target.name=='render.py' and '--output' in argv})
    except SystemExit as exc:
        # Failed steps are not authorization to fetch a page again. Keep
        # --check read-only and separate its diagnosis from the final command.
        if exc.code and target.name in ('pages.py','discovery.py','catalog.py','advance.py'):
            request=Path(argv[argv.index('--request')+1])
            try:
                plan=snapshot.approved_plan(request)
            except (ValueError,OSError,TypeError,KeyError,RecursionError):
                return 2
            print(json.dumps(dict(action='verify_progress',canList=False,bodyAllowed=False,
                             progressCommand=snapshot.recovery_command(request,plan['scope']),
                             message='校验未完成时，先处理续页或交接回执。不重复取页，不以多次交接、耗时或页数为由提前收尾。'),
                             ensure_ascii=False),file=sys.stderr)
        raise
    finally:
        sys.argv=saved
    return 0


if __name__=='__main__':
    sys.exit(main())
