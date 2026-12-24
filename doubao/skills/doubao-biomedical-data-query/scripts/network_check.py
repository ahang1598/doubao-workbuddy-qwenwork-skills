#!/usr/bin/env python3
"""Opt-in host egress + public-example diagnostics. Never silently enable a source."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import sys

sys.dont_write_bytecode = True
from query import execute, registry
from runtime import Client, utc


def egress():
    probes = [('ipapi','https://ipapi.co/json/','ipapi.co'),
              ('ipwho','https://ipwho.is/?fields=success,country_code,connection','ipwho.is')]
    evidence = []
    for name,url,host in probes:
        client = None
        try:
            client = Client('egress-diagnostic',[host],cache=False,timeout=25)
            data=client.json(url,ttl=0,max_bytes=65536)
            evidence.append({'service':name,'country_code':data.get('country_code'),
                             'organization':data.get('org') or (data.get('connection') or {}).get('org'),
                             'tested_at':utc(),'status':'ok'})
        except Exception as exc:
            evidence.append({'service':name,'status':'unavailable','error_type':type(exc).__name__})
        finally:
            if client:
                client.close()
    countries=[r.get('country_code') for r in evidence if r.get('status')=='ok']
    agreed=countries[0] if len(countries)==2 and countries[0] and countries[0]==countries[1] else None
    return {'country_code':agreed,'mainland_exit_observed':agreed=='CN','evidence':evidence,
            'limitation':'Only this execution host/time; explicit proxies disabled, transparent routing/TUN cannot be ruled out. Not a mainland-wide network guarantee.'}


def probe(source,entry):
    operation,spec=next(iter(entry['operations'].items()))
    request={'source':source,'operation':operation,'params':spec['example']}
    # Connectivity diagnostics need the transport trace that ordinary
    # answer-ready query output intentionally omits.
    result=execute(request,no_cache=True,diagnostic=True)
    return {'source':source,'operation':operation,'status':result['status'],
            'query_completed':result['status'] in ('ok','no_results'),
            'returned_count':result.get('returned_count'), 'error':result.get('error'),
            'requests':result.get('requests',[]),
            'scope':'One public example only; does not validate all operations, parameters or medical interpretation.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources',nargs='+',help='Explicit enabled source IDs to probe')
    parser.add_argument('--all-api',action='store_true',help='Opt-in probe all enabled direct sources')
    args=parser.parse_args()
    entries=registry()
    selected=list(entries) if args.all_api else (args.sources or ['pubmed','mygene-info','clinicaltrials-gov','uniprot'])
    unknown=[s for s in selected if s not in entries]
    result={'tested_at_utc':utc(),'egress':egress(),'unknown_or_removed_sources':unknown,'results':[]}
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs=[pool.submit(probe,s,entries[s]) for s in selected if s in entries]
        for job in as_completed(jobs):
            result['results'].append(job.result())
    result['results'].sort(key=lambda r:r['source'])
    result['policy_changed']=False
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 2 if unknown or any(r.get('query_completed') is False for r in result['results']) else 0


if __name__=='__main__':
    sys.exit(main())
