#!/usr/bin/env python3
"""Task-scoped front door. catalog/validate are offline; query may access APIs."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
def fail(code,message):
    print(json.dumps({'status':'error','error':{'code':code,'message':message}},ensure_ascii=False))
    return 2
def pairs(values):
    out={}
    for key,value in values:
        if key in out:raise ValueError('duplicate JSON key')
        out[key]=value
    return out
def reject_constant(_):raise ValueError('non-finite JSON value')
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['catalog','validate','query'])
    parser.add_argument('--json',dest='json_input')
    args=parser.parse_args()
    scope=json.loads((ROOT/'references/task-scope.json').read_text())
    if args.action=='catalog':
        print((ROOT/'references/query-contract.json').read_text(),end='')
        return 0
    try:
        raw=args.json_input if args.json_input is not None else sys.stdin.read(65537)
        if len(raw.encode('utf-8'))>65536:raise ValueError('request exceeds 64 KiB')
        request=json.loads(raw,object_pairs_hook=pairs,parse_constant=reject_constant)
        if not isinstance(request,dict):raise ValueError('request must be an object')
        engine=scope['engine']
        if engine=='biomedical':
            if set(request)!={'source','operation','params'}:raise ValueError('use source, operation, params only')
            source=request['source'];operation=request['operation'];params=request['params']
            if not isinstance(source,str) or source not in scope['sources']:raise ValueError('source outside this task')
            if not isinstance(operation,str) or operation not in scope['sources'][source]:raise ValueError('operation outside this task')
            if not isinstance(params,dict):raise ValueError('params must be an object')
            for key,allowed in scope.get('parameter_limits',{}).get(source,{}).items():
                if params.get(key) not in allowed:raise ValueError('parameter outside this task: '+key)
            command=[sys.executable,str(ROOT/'scripts/query.py'),'validate' if args.action=='validate' else 'query','--json',json.dumps(request,ensure_ascii=False)]
        elif engine=='insurance':
            if request.get('operation') not in ['search','get_record','list_sources','status']:raise ValueError('operation outside this task')
            if request['operation'] in ['search','list_sources']:
                if request.get('kind') not in scope['kinds']:raise ValueError('select an allowed evidence kind')
            if args.action=='validate':
                from insurance_query import _validate
                _validate(request)
                print(json.dumps({'status':'valid','network_accessed':False},ensure_ascii=False))
                return 0
            command=[sys.executable,str(ROOT/'scripts/insurance_query.py')]
        elif engine=='drug_codes':
            if request.get('operation')!='drug_codes' or set(request)-{'operation','inputs'}:raise ValueError('use drug_codes and inputs only')
            if not isinstance(request.get('inputs'),dict):raise ValueError('inputs must be an object')
            if args.action=='validate':
                from public_drug_codes import _validate_inputs
                _validate_inputs(request['inputs'])
                print(json.dumps({'status':'valid','network_accessed':False},ensure_ascii=False))
                return 0
            command=[sys.executable,str(ROOT/'scripts/public_drug_codes.py')]
            request=request['inputs']
        elif engine=='calculator':
            if set(request)!={'operation','inputs'} or request.get('operation') not in scope['operations']:raise ValueError('operation outside this task')
            # The original calculator is fully offline; validation executes its
            # field/unit/applicability checks and calculation together.
            command=[sys.executable,str(ROOT/'scripts/medication_calculator.py')]
        else:raise ValueError('unknown task engine')
    except (ValueError,TypeError,KeyError,ImportError) as exc:
        return fail('task_scope_or_input_error',str(exc))
    proc=subprocess.run(command,input=json.dumps(request,ensure_ascii=False),text=True,cwd=ROOT,capture_output=True)
    if proc.stdout:sys.stdout.write(proc.stdout)
    if proc.stderr:sys.stderr.write(proc.stderr)
    return proc.returncode
if __name__=='__main__':raise SystemExit(main())
