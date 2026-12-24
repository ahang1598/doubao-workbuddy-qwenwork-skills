#!/usr/bin/env python3
"""Offline CDE source routing and search planning; performs no network requests."""
import argparse
import datetime
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {'intent', 'record_type', 'subject', 'application_number', 'ctr_number',
           'applicant', 'dosage_form', 'strength', 'document_title', 'as_of'}
INTENTS = {'application', 'guidance', 'clinical_trial', 'applicant_private'}
TYPES = {'acceptance': ('受理品种信息', 'acceptance'), 'review_task': ('审评任务公示', 'review_task'),
         'implicit_license': ('临床试验默示许可', 'implicit_license'),
         'priority_review': ('优先审评公示', 'priority_review'),
         'breakthrough': ('突破性治疗公示', 'breakthrough'),
         'raw_material': ('原辅包登记信息', 'raw_material'), 'listed_drug': ('上市药品信息', 'listed_drug')}


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate request key: ' + key)
        result[key] = value
    return result


def validate(request):
    if not isinstance(request, dict) or set(request) - ALLOWED:
        raise ValueError('Use only public identifiers and fields declared by catalog')
    if request.get('intent') not in INTENTS:
        raise ValueError('Select a supported intent')
    for key, value in request.items():
        if not isinstance(value, str) or not value.strip() or len(value) > 300 or any(ord(c) < 32 for c in value):
            raise ValueError('Fields must be nonempty strings of at most 300 characters without control characters')
    if request.get('as_of'):
        datetime.date.fromisoformat(request['as_of'])
    if request['intent'] == 'application' and request.get('record_type') not in TYPES:
        raise ValueError('Application intent requires a supported record_type')
    if request['intent'] != 'application' and 'record_type' in request:
        raise ValueError('record_type is only used with application intent')
    if request['intent'] == 'guidance' and not (request.get('document_title') or request.get('subject')):
        raise ValueError('Guidance needs a title or public topic')
    if request['intent'] == 'clinical_trial' and not (request.get('ctr_number') or request.get('subject')):
        raise ValueError('Clinical trial needs a CTR number or public drug name')
    if request['intent'] == 'application' and not (request.get('application_number') or request.get('subject')):
        raise ValueError('Application needs an application/registration number or public drug name')
    if request['intent'] == 'applicant_private' and set(request) - {'intent', 'as_of'}:
        raise ValueError('Private applicant data are not accepted for public query planning')
    if request['intent'] in {'application', 'guidance'} and 'ctr_number' in request:
        raise ValueError('CTR identity belongs to the clinical_trial branch')
    if request['intent'] == 'application' and 'document_title' in request:
        raise ValueError('Document title belongs to the guidance branch')
    if request['intent'] == 'guidance' and 'application_number' in request:
        raise ValueError('Application identity belongs to the application branch')
    if request['intent'] == 'clinical_trial' and any(k in request for k in ['application_number', 'document_title']):
        raise ValueError('Application/document identities must not be relabelled as CTR identities')
    return request


def plan(request):
    validate(request)
    sources = json.loads((ROOT / 'references/official-sources.json').read_text())['entries']
    by_id = {x['id']: x for x in sources}
    intent = request['intent']
    if intent == 'applicant_private':
        return {'status': 'requires_authorized_records', 'network_accessed': False, 'queries': [],
                'official_entry': by_id['applicant_window']['url'],
                'next_action': 'Use explicitly authorized applicant documents; do not query account data or log in automatically.'}
    identity = request.get('application_number') or request.get('ctr_number') or request.get('document_title') or request.get('subject')
    # Quotes are search syntax, never shell commands. Values are not executed.
    clean = lambda value: value.replace('"', ' ').strip()
    terms = [clean(identity)]
    if request.get('subject') and identity != request['subject']:
        terms.append(clean(request['subject']))
    terms += [clean(request[k]) for k in ['applicant', 'dosage_form', 'strength'] if request.get(k)]
    keyword = ' '.join('"' + t + '"' for t in terms)
    if intent == 'clinical_trial':
        domain = 'chinadrugtrials.org.cn'
        entry_id = 'clinical_trial'
        suffixes = ['']
    elif intent == 'guidance':
        domain = 'cde.org.cn'
        entry_id = 'guidance'
        suffixes = ['指导原则 发布', '征求意见 修订']
    else:
        domain = 'cde.org.cn'
        label, entry_id = TYPES[request['record_type']]
        suffixes = [label]
    queries = [{'query': 'site:' + domain + ' ' + keyword + (' ' + suffix if suffix else ''),
                'domains': [domain]} for suffix in suffixes]
    return {'status': 'plan_only', 'network_accessed': False, 'query_executed': False,
            'intent': intent, 'record_type': request.get('record_type'), 'as_of': request.get('as_of'),
            'queries': queries, 'official_entry': by_id[entry_id]['url'],
            'next_action': 'Use the actual host search/read API; match official details, source dates and evidence scope.',
            'limits': ['No database API or browser operation is performed.',
                       'Search results and entry pages do not prove full database coverage or current approval.',
                       'Unparsed dynamic pages remain an access/read gap, not a negative record result.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['catalog', 'validate', 'plan'])
    parser.add_argument('--json', dest='value')
    args = parser.parse_args()
    try:
        if args.action == 'catalog':
            result = {'intents': sorted(INTENTS), 'application_record_types': sorted(TYPES),
                      'allowed_fields': sorted(ALLOWED), 'actions_offline': ['catalog', 'validate', 'plan'],
                      'network_accessed': False, 'acceptance_browser_workflow': 'references/computer-use-query.md; computer_use_tool'}
        else:
            raw = args.value if args.value is not None else sys.stdin.read(65537)
            if len(raw.encode('utf-8')) > 65536:
                raise ValueError('Request exceeds 64 KiB')
            request = json.loads(raw, object_pairs_hook=strict_object)
            validate(request)
            result = plan(request) if args.action == 'plan' else {'status': 'valid', 'network_accessed': False}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, TypeError, OSError) as error:
        print(json.dumps({'status': 'error', 'network_accessed': False, 'error': str(error)}, ensure_ascii=False))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
