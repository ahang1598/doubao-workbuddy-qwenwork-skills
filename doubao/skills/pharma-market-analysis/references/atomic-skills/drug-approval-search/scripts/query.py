#!/usr/bin/env python3
"""Run an allowlisted, anonymous biomedical query; print one JSON envelope."""
import argparse
import importlib
import ipaddress
import json
from pathlib import Path
import re
import sqlite3
import sys
from urllib.parse import urlsplit

sys.dont_write_bytecode = True
from runtime import Client, QueryError, utc

ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = ROOT / 'references' / 'sources.json'
BLOCKED = {'alphagenome', 'disgenet', 'nci-cts', 'oncokb', 'umls'}
CJK = re.compile(r'[\u3400-\u9fff]')


def modules():
    return [importlib.import_module('providers.' + name) for name in ('science', 'evidence')]


def registry():
    policies = json.loads(POLICY_PATH.read_text(encoding='utf-8'))
    output = {}
    for module in modules():
        for source, contract in module.SOURCES.items():
            policy = policies.get(source)
            if not policy or not policy.get('enabled') or source in BLOCKED:
                continue
            operations = {k:v for k,v in contract['operations'].items() if k in policy['enabled_operations']}
            if operations:
                output[source] = dict(contract, operations=operations, policy=policy, module=module)
    return output


REQUEST_FIELDS = ('source', 'operation', 'params')
OPTIONAL_FIELDS = ()

# Citation URLs are taken only from adapter-owned result fields. In particular,
# request traces, API URLs, licence URLs and user query text are never scanned.
_RECORD_URL_FIELDS = (
    'source_record_url', 'record_url', 'public_url', 'pathway_source_url', 'source_url',
)
_DATASET_URL_FIELDS = ('dataset_url', 'relationship_source_url')
_CITATION_SCOPES = {'record', 'dataset', 'query_entry'}
_RECORD_ID_FIELDS = (
    'record_id', 'id', '_id', 'article_id', 'pmid', 'nct_id', 'rsid', 'variation_id',
    'variant_id',
    'accession', 'accession_id', 'accessionId', 'stable_id', 'stId', 'symbol',
    'pathway_id', 'civic_id', 'civic_variant_id', 'pairid', 'primaryAccession',
    'primary_accession', 'entrezgene', 'setid', 'rxcui',
)


def _safe_citation_url(value):
    """Return a display-safe public HTTP(S) URL, without fetching it."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not value or len(value) > 4096 or any(ord(char) < 33 or ord(char) == 127 for char in value):
        return None
    try:
        parsed = urlsplit(value)
        host = parsed.hostname
        if parsed.scheme.lower() not in ('http', 'https') or not host or parsed.username or parsed.password:
            return None
        if host.lower() == 'localhost':
            return None
        try:
            address = ipaddress.ip_address(host.strip('[]'))
        except ValueError:
            address = None
        if address and (address.is_private or address.is_loopback or address.is_link_local
                        or address.is_multicast or address.is_unspecified):
            return None
    except (TypeError, ValueError):
        return None
    return value


def _citation_text(value, limit):
    if not isinstance(value, (str, int)) or isinstance(value, bool):
        return None
    value = str(value).strip()
    if not value or len(value) > limit or any(ord(char) < 32 or ord(char) == 127 for char in value):
        return None
    return value


def _record_identifier(row):
    if not isinstance(row, dict):
        return None
    for name in _RECORD_ID_FIELDS:
        value = _citation_text(row.get(name), 256)
        if value:
            return value
    return None


def _record_matches_identifier(row, identifier):
    if not identifier or not isinstance(row, dict):
        return False
    return any(_citation_text(row.get(name), 256) == identifier for name in _RECORD_ID_FIELDS)


def _default_citation_title(source_name, scope, record_id=None):
    source_name = _citation_text(source_name, 200) or 'Source'
    if scope == 'record':
        return '%s record%s' % (source_name, ' ' + record_id if record_id else '')
    if scope == 'dataset':
        return source_name + ' dataset'
    return source_name + ' query entry'


def _normalized_citations(data, records, source_name):
    """Build one deduplicated citation ledger from explicitly trusted result fields."""
    citations = []
    by_url = {}
    def inferred_supports(scope, record_index=None, record_id=None):
        if record_index is not None:
            return ['records[%s]' % record_index]
        if scope == 'query_entry':
            return ['query_result']
        if scope == 'record' and record_id:
            matched = [
                'records[%s]' % index for index, row in enumerate(records)
                if _record_matches_identifier(row, record_id)
            ]
            if matched:
                return matched
        if scope == 'record' and records:
            # A provider-level record link without a matchable identifier still
            # belongs to the returned records, never to an invented query URL.
            return ['records[%s]' % index for index in range(len(records))]
        if scope == 'dataset' and records:
            return ['records[%s]' % index for index in range(len(records))]
        return ['query_result']

    def add(value, scope, record_index=None, record_id=None, title=None, explicit_scope=False):
        url = _safe_citation_url(value)
        if not url:
            return
        scope = scope if scope in _CITATION_SCOPES else 'query_entry'
        record_id = _citation_text(record_id, 256)
        supplied_title = _citation_text(title, 300)
        title = supplied_title or _default_citation_title(source_name, scope, record_id)
        host = urlsplit(url).hostname.lower()
        supports = inferred_supports(scope, record_index, record_id)
        existing = by_url.get(url)
        if existing is None:
            item = {'url':url, 'title':title, 'host':host, 'scope':scope,
                    'record_id':record_id, 'supports':supports}
            # Internal marker is removed before return; it lets explicit adapter scope
            # override an inferred field-name default on a duplicate URL.
            item['_scope_explicit'] = bool(explicit_scope)
            item['_title_explicit'] = bool(supplied_title)
            by_url[url] = item
            citations.append(item)
            return
        for support in supports:
            if support not in existing['supports']:
                existing['supports'].append(support)
        existing_record_id = existing['record_id']
        if existing_record_id is None and record_id is not None:
            existing['record_id'] = record_id
        elif (existing_record_id is not None and record_id is not None
              and existing_record_id != record_id):
            # A URL shared by two different records cannot honestly retain a
            # one-record identifier. A duplicate without an identifier is only
            # less specific metadata and must not erase a known binding.
            existing['record_id'] = None
        if existing_record_id != existing['record_id']:
            if not existing['_title_explicit']:
                existing['title'] = _default_citation_title(
                    source_name, existing['scope'], existing['record_id'])
        if explicit_scope and not existing['_scope_explicit']:
            existing.update(scope=scope, title=title, _scope_explicit=True)
            existing['_title_explicit'] = bool(supplied_title)
        elif explicit_scope == existing['_scope_explicit'] and existing['scope'] != scope:
            # Conflicting equally authoritative scopes are kept conservative: a
            # dataset/query link must never be upgraded to a record citation.
            rank = {'record':0, 'query_entry':1, 'dataset':2}
            if rank[scope] > rank[existing['scope']]:
                existing.update(scope=scope, title=title)
        if not existing['_title_explicit']:
            existing['title'] = _default_citation_title(
                source_name, existing['scope'], existing['record_id'])

    def add_link(link, default_scope, record_index=None):
        if not isinstance(link, dict):
            return
        explicit = link.get('scope') in _CITATION_SCOPES
        scope = link.get('scope') if explicit else default_scope
        add(link.get('url'), scope, record_index=record_index,
            record_id=link.get('record_id'), title=link.get('title'), explicit_scope=explicit)

    for index, row in enumerate(records):
        if not isinstance(row, dict):
            continue
        default_scope = 'record'
        for link in row.get('record_links', []) if isinstance(row.get('record_links'), list) else []:
            add_link(link, default_scope, record_index=index)
        for link in row.get('source_links', []) if isinstance(row.get('source_links'), list) else []:
            add_link(link, default_scope, record_index=index)
        record_id = _record_identifier(row)
        for name in _RECORD_URL_FIELDS:
            add(row.get(name), default_scope, record_index=index, record_id=record_id)
        for name in _DATASET_URL_FIELDS:
            add(row.get(name), 'dataset', record_index=index, record_id=None)

    provider_default = 'query_entry'
    for link in data.get('record_links', []) if isinstance(data.get('record_links'), list) else []:
        add_link(link, 'record')
    for link in data.get('source_links', []) if isinstance(data.get('source_links'), list) else []:
        add_link(link, provider_default)
    for name in _RECORD_URL_FIELDS:
        add(data.get(name), provider_default)
    for name in _DATASET_URL_FIELDS:
        add(data.get(name), 'dataset')

    for item in citations:
        item.pop('_scope_explicit', None)
        item.pop('_title_explicit', None)
    return citations


class RequestError(QueryError):
    """Only schema-owned paths and expectations, never supplied values/unknown keys."""
    def __init__(self, code, issues):
        super().__init__(code, 'Request was not sent. Correct the reported fields, then query once; validation is built in.')
        self.issues = issues


def issue(field, reason, expected):
    return {'field':field, 'reason':reason, 'expected':expected}


def text_issue(value, field, english=False):
    if not isinstance(value, str):
        return issue(field, 'wrong_type', 'string')
    if not value.strip():
        return issue(field, 'empty', 'non-empty string')
    if len(value) > 1500:
        return issue(field, 'too_long', 'at most 1500 characters')
    if any(ord(c) < 32 for c in value):
        return issue(field, 'control_characters', 'text without control characters')
    if english and CJK.search(value):
        return issue(field, 'needs_translation', 'English biomedical terms; preserve public identifiers')
    return None


def reject(issues):
    if not issues:
        return
    reasons = {item['reason'] for item in issues}
    code = 'needs_translation' if 'needs_translation' in reasons else 'invalid_request'
    raise RequestError(code, issues)


def check_text(value, english=False, field='text'):
    problem = text_issue(value, field, english)
    reject([problem] if problem else [])
    return value


def validate(req, entry):
    if not isinstance(req, dict):
        reject([issue('$', 'wrong_type', 'JSON object')])
    issues = []
    if set(req) - set(REQUEST_FIELDS + OPTIONAL_FIELDS):
        issues.append(issue('$', 'unknown_fields', 'only fields in request_contract; unknown field names are not echoed'))
    for name in REQUEST_FIELDS:
        if name not in req:
            issues.append(issue(name, 'missing', 'required field in complete request'))
    for name in ('source', 'operation'):
        if name in req:
            problem = text_issue(req[name], name, english=True)
            if problem:
                issues.append(problem)
    # Report all missing/invalid common fields together before choosing an operation.
    reject(issues)
    op = entry['operations'].get(req.get('operation'))
    if op is None:
        raise RequestError('operation_disabled', [issue('operation', 'unsupported', 'one enabled operation from catalog --source')])
    p = req['params']
    if not isinstance(p, dict):
        reject(issues + [issue('params', 'wrong_type', 'JSON object with this operation parameters')])
    if set(p) - set(op['params']):
        issues.append(issue('params', 'unknown_fields', 'only parameters in selected operation; no URLs, credentials or headers'))
    p = dict(p)
    if 'limit' in op['params'] and 'limit' not in p:
        p['limit'] = 5
    missing = set(op.get('required', [])) - set(p)
    for name in sorted(missing):
        issues.append(issue('params.' + name, 'missing', op['params'][name]))
    for name, value in p.items():
        if name not in op['params']:
            continue
        path = 'params.' + name
        kind = op['params'][name]
        if kind == 'integer':
            if type(value) is not int or value < 0 or value > 2147483647:
                issues.append(issue(path, 'wrong_type_or_range', 'integer 0–2147483647; boolean is not integer'))
            elif name == 'page' and not 1 <= value <= 100000:
                issues.append(issue(path, 'out_of_range', 'integer 1–100000'))
            elif name == 'offset' and value > 100000:
                issues.append(issue(path, 'out_of_range', 'integer 0–100000'))
            elif name in ('limit', 'size', 'page_size') and not 1 <= value <= 20:
                issues.append(issue(path, 'out_of_range', 'integer 1–20'))
        elif kind in ('array', 'integer_array'):
            if not isinstance(value, list) or not 1 <= len(value) <= 100:
                issues.append(issue(path, 'wrong_type_or_size', 'array of 1–100 terms/identifiers'))
                continue
            for index, item in enumerate(value):
                item_path = path + '[%s]' % index
                if kind == 'integer_array':
                    if type(item) is not int or not 0 <= item <= 2147483647:
                        issues.append(issue(item_path, 'wrong_type_or_range', 'integer 0–2147483647'))
                else:
                    problem = text_issue(item, item_path, english=True)
                    if problem:
                        issues.append(problem)
        elif kind == 'string':
            problem = text_issue(value, path, english=True)
            if problem:
                issues.append(problem)
        else:
            raise QueryError('invalid_contract', 'Unsupported parameter schema.')
    reject(issues)
    return p


def select_entry(source, entries):
    if not isinstance(source, str) or not source.strip():
        reject([issue('source', 'missing_or_wrong_type', 'enabled source ID string from catalog --list')])
    if source not in entries:
        raise RequestError('source_disabled', [issue('source', 'unsupported',
                           'enabled source ID from catalog --list; credentials cannot enable removed sources')])
    return entries[source]


def request_template(source, operation, entry):
    if not isinstance(operation, str) or operation not in entry['operations']:
        raise RequestError('operation_disabled', [issue('operation', 'unsupported', 'enabled operation from catalog --source')])
    # Examples are tied to actual operation parameters and require no audit-only fields.
    params = json.loads(json.dumps(entry['operations'][operation].get('example', {})))
    return {'source':source, 'operation':operation, 'params':params}


def request_contract():
    return {'required':list(REQUEST_FIELDS), 'optional':list(OPTIONAL_FIELDS),
            'fields':{
                'source':'enabled source ID', 'operation':'enabled operation for source',
                'params':'actual operation parameters in English; public identifiers may be preserved'},
            'preflight':'query validates before networking; separate validate is optional for offline request construction',
            'parameter_limits':{'limit/size/page_size':'1–20', 'array':'1–100 items'},
            'example_notice':'Replace example parameters with the task terms; do not guess identifiers.'}


def catalog(source=None, compact=False, operation=None):
    entries = registry()
    if source is not None:
        select_entry(source, entries)
    if operation is not None:
        if source is None:
            reject([issue('source', 'required_with_operation', 'one enabled source ID')])
        request_template(source, operation, entries[source])
    result = {}
    for key, entry in entries.items():
        if source is not None and key != source:
            continue
        operations = {name:op for name, op in entry['operations'].items()
                      if operation is None or name == operation}
        value = {'name':entry['policy']['name'], 'operations':list(operations)}
        if not compact:
            value.update(request_contract=request_contract(), response_contract={
                             'records':'Always an array, including get: use result["records"][0] for one returned record; there is no record alias. Reparse saved results before repeating a successful query.',
                             'pagination':'When next_requests is present, it contains ready-to-submit source/operation/params objects. Read next_requests on every page; do not mix component and single-operation cursors. Otherwise use the operation cursor contract. Empty continuations do not resolve truncation or missing components.',
                             'completion':'ok means a query succeeded, not that the user question is answered. Reuse supported facts; fill only remaining factual, interpretive or recommendation gaps.'},
                         interpretation=entry['policy']['interpretation'],
                         operations={name:dict(op, request_example=request_template(key, name, entry))
                                     for name, op in operations.items()})
        result[key] = value
    return result


def _continuation_requests(req, result, entry):
    """Build scoped continuations locally; never execute upstream instructions."""
    source, operation, params = req['source'], req['operation'], req['params']
    requests = []

    def append(operation, params, cursor_field, cursor):
        if cursor is None:
            return
        if cursor == params.get(cursor_field):
            result['truncated'] = True
            result['warnings'].append('Pagination did not advance; keep this page, do not repeat it, and report incomplete coverage.')
            return
        following = dict(params, **{cursor_field:cursor})
        request = {'source':source, 'operation':operation, 'params':following}
        try:
            validate(request, entry)
        except QueryError:
            result['truncated'] = True
            result['warnings'].append('The next page cannot be requested within the operation contract; keep returned records and report incomplete coverage.')
            return
        requests.append(request)

    if source == 'civic' and operation == 'variant_context':
        variants = [row for row in result['records'] if isinstance(row, dict)
                    and 'single_variant_molecular_profile_id' in row]
        profile_id = variants[0]['single_variant_molecular_profile_id'] if variants else None
        for component, next_operation in (
                ('evidence_items', 'evidence_by_molecular_profile'),
                ('assertions', 'assertions_by_molecular_profile')):
            cursor = result.get('page_cursors', {}).get(component)
            append(next_operation, {'molecular_profile_id':profile_id, 'limit':params.get('limit', 5)}, 'cursor', cursor)
    elif ((source == 'civic' and operation in ('evidence_by_molecular_profile', 'assertions_by_molecular_profile'))
          or (source == 'clinicaltrials-gov' and operation == 'search')):
        append(operation, params, 'cursor', result.get('next_cursor'))
    elif source == 'cpic' and operation in ('query', 'pair'):
        cursor = result.get('next_cursor')
        if cursor is not None:
            if not isinstance(cursor, str) or not cursor.isascii() or not cursor.isdecimal():
                result['truncated'] = True
                result['warnings'].append('Invalid next-page offset; keep returned records and report incomplete coverage.')
            elif int(cursor) <= params.get('offset', 0):
                result['truncated'] = True
                result['warnings'].append('Pagination did not advance; keep this page and do not repeat it.')
            else:
                append(operation, params, 'offset', int(cursor))
    else:
        return None
    return requests


def error_payload(exc, stage):
    code = exc.code
    issues = getattr(exc, 'issues', [])
    if isinstance(exc, RequestError):
        stage, origin = 'request_validation', 'request'
        action = 'Correct all reported fields together using the selected operation contract, then query once. Query already validates before networking; do not retry unchanged.'
        if code == 'needs_translation':
            action = 'Translate reported biomedical fields into English, preserving identifiers, then query once; query validates before networking.'
        elif code in ('source_disabled', 'operation_disabled'):
            action = 'Select only an enabled source/operation from catalog; no credentials or access-control bypass.'
    elif code in ('dns_error', 'connect_error', 'timeout', 'tls_error', 'proxy_error', 'transport_error'):
        stage, origin = 'transport', 'transport'
        action = 'The transport attempt budget has ended (a timeout is not retried). Search only for still-missing facts using permitted independent evidence, or report unavailable; do not repeat this request.'
    elif code in ('http_error', 'rate_limited'):
        stage, origin = 'upstream_http', 'upstream'
        action = 'Preserve HTTP failure, not no_results. Use permitted independent evidence only for missing facts; do not repeat the request, add keys, change exit IP or bypass Retry-After.'
    elif code == 'local_rate_limit_error':
        stage, origin = 'local_runtime', 'local_runtime'
        action = 'Shared rate-limiter storage failed, not the biomedical provider. Do not delete storage, change cache directories, use raw HTTP or retry to bypass it. Use permitted independent search for missing facts or report unavailable.'
    elif code == 'budget_exceeded':
        origin = 'runtime_budget'
        action = 'This query budget is exhausted. Keep already completed independent results; use permitted independent search only for remaining facts. Do not restart the same query or increase the limit.'
    elif code == 'source_error':
        stage, origin = 'upstream_response', 'upstream'
        action = 'Provider reported an error, even if HTTP 200. Do not treat this as no_results; use permitted independent evidence.'
    elif code == 'invalid_request':
        stage, origin = 'adapter_validation', 'adapter'
        action = 'The adapter rejected operation-specific parameters. Check catalog constraints once; do not label this an upstream outage or bypass the entry point.'
    elif code in ('schema_error', 'response_too_large'):
        stage, origin = 'response_validation', 'adapter_or_response'
        action = 'Response could not be reliably interpreted. This is not no_results; narrow scope only with evidence or use permitted independent evidence.'
    else:
        origin = 'local_runtime' if stage == 'local_runtime' else 'adapter_or_runtime'
        action = 'Preserve the failure and affected scope. Do not debug source code or bypass safety checks during a business query; use permitted independent evidence or stop.'
    payload = {'code':code, 'message':str(exc), 'http_status':exc.http_status,
            'stage':stage, 'origin':origin, 'issues':issues,
            'retryable':False, 'suggested_action':action}
    for name in ('runtime_component', 'failure_point', 'error_type', 'retry_after_seconds'):
        if name in getattr(exc, 'details', {}):
            payload[name] = exc.details[name]
    return payload


def _compact_time_value(value):
    """Keep provider-owned ISO-like time text without copying unrelated metadata."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not value or len(value) > 128 or any(ord(char) < 32 or ord(char) == 127 for char in value):
        return None
    return value


def _compact_data_times(result):
    """Project provider-owned acquisition/update times."""
    projected = {}
    source_updated_at = _compact_time_value(result.get('source_updated_at'))
    if source_updated_at:
        projected['source_updated_at'] = source_updated_at

    existing_acquired_at = _compact_time_value(result.get('data_acquired_at'))
    if existing_acquired_at:
        projected['data_acquired_at'] = existing_acquired_at
    return projected


_COMPACT_REDUNDANT_WARNINGS = {
    '地区/人群/许可限定必须随事实一起传递，不得在汇总中丢弃；未检出不等于不存在。',
    'Response is a bounded preview; omitted fields/records are unknown, not negative findings.',
}


def _answer_warnings(value):
    """Keep source-specific/actionable warnings and remove envelope restatements."""
    if not isinstance(value, list):
        return []
    output = []
    for warning in value:
        if not isinstance(warning, str) or not warning or warning in _COMPACT_REDUNDANT_WARNINGS:
            continue
        if warning not in output:
            output.append(warning)
    return output


def _answer_record_projection(value, citation_urls):
    """Remove only mechanically redundant record fields.

    This deliberately does *not* shorten useful upstream content.  Provider
    adapters decide which biomedical fields belong in an answer-shaped record;
    this final pass only removes duplicate citation URLs and counts/defaults
    that can be reconstructed from a visible value.
    """
    if isinstance(value, list):
        return [_answer_record_projection(item, citation_urls) for item in value]
    if not isinstance(value, dict):
        return value

    projected = {}
    for key, item in value.items():
        lowered = str(key).lower()
        # Provider transport/search metadata is never a biomedical fact.  Keep
        # ``_id`` because several BioThings services use it as the public record
        # identifier, but remove scoring/licence/version implementation fields.
        if lowered in ('_score', '_license', '_version'):
            continue
        if (isinstance(item, str) and lowered.endswith('url')
                and item in citation_urls):
            continue
        projected_item = _answer_record_projection(item, citation_urls)
        # Empty adapter placeholders do not establish a negative finding and
        # make records harder to use.  False and zero remain because they can be
        # meaningful facts.
        if projected_item in (None, '', [], {}):
            continue
        projected[key] = projected_item

    # ``foo_returned`` is redundant when ``foo`` itself is visible.  If a
    # truncation happened, ``foo_total`` plus ``foo_truncated=true`` conveys the
    # missing scope without repeating len(foo).
    for key in list(projected):
        if not key.endswith('_returned'):
            continue
        prefix = key[:-len('_returned')]
        base = prefix[:-len('_chars')] if prefix.endswith('_chars') else prefix
        if isinstance(projected.get(base), (list, str)):
            projected.pop(key, None)

    # False/default truncation flags add no information.  True is always kept.
    for key in list(projected):
        if key.endswith('_truncated') and projected.get(key) is False:
            projected.pop(key, None)

    if projected.get('data_truncated') is True and any(
            key != 'data_truncated' and key.endswith('_truncated') and flag is True
            for key, flag in projected.items()):
        projected.pop('data_truncated', None)

    # Keep totals only when they reveal omitted content.  Equal visible totals
    # are derivable from the array/text and are therefore duplicate metadata.
    for key in list(projected):
        if not key.endswith('_total'):
            continue
        prefix = key[:-len('_total')]
        base = prefix[:-len('_chars')] if prefix.endswith('_chars') else prefix
        visible = projected.get(base)
        if not isinstance(visible, (list, str)):
            continue
        total = projected.get(key)
        if isinstance(total, int) and not isinstance(total, bool) and total == len(visible):
            projected.pop(key, None)

    # Some adapters historically used both ``thing_count`` and the visible
    # ``things`` list.  Remove the count only for an exact, mechanically
    # provable match; semantically distinct counts remain untouched.
    for key in list(projected):
        if not key.endswith('_count'):
            continue
        stem = key[:-len('_count')]
        candidates = (stem, stem + 's')
        visible = next((projected.get(name) for name in candidates
                        if isinstance(projected.get(name), list)), None)
        count = projected.get(key)
        if visible is not None and isinstance(count, int) and not isinstance(count, bool) \
                and count == len(visible):
            projected.pop(key, None)
    return projected


def _compact_envelope_in_place(result):
    """Return a status-aware, answer-ready envelope.

    Absence is the compact representation of an empty/default field.  Full
    transport, policy and implementation detail remains diagnostic-only.
    """
    status = result.get('status', 'invalid_request')
    compact = {
        'schema_version':'1.3',
        'status':status,
    }
    for name in ('source_id', 'operation'):
        if result.get(name) is not None:
            compact[name] = result[name]

    if result.get('validation_only') and status == 'ok':
        compact['validation_only'] = True
        compact['validation_scope'] = 'request structure only; no source query'
        compact['records'] = []
        compact['citations'] = []
        result.clear()
        result.update(compact)
        return

    # A failed query has no evidence to interpret.  Keep the error actionable,
    # but omit empty records/citations, default booleans, transport state and
    # jurisdiction prose that could be mistaken for returned data.
    if status not in ('ok', 'no_results'):
        compact['records'] = []
        compact['citations'] = []
        error = result.get('error')
        if isinstance(error, dict):
            compact_error = {}
            for name in ('stage', 'origin', 'message', 'suggested_action',
                         'runtime_component', 'failure_point', 'error_type'):
                if error.get(name):
                    compact_error[name] = error[name]
            if error.get('issues'):
                compact_error['issues'] = error['issues']
            for name in ('http_status', 'retryable', 'network_attempted', 'http_attempts', 'retry_after_seconds'):
                if error.get(name) is not None:
                    compact_error[name] = error[name]
            if compact_error:
                compact['error'] = compact_error
        if result.get('partial_records_discarded'):
            compact['partial_records_discarded'] = True
        warnings = _answer_warnings(result.get('warnings'))
        if warnings:
            compact['warnings'] = warnings
        result.clear()
        result.update(compact)
        return

    if result.get('source_name'):
        compact['source_name'] = result['source_name']
    # The ordinary answer only needs provider-owned overall data times.
    data_times = _compact_data_times(result)
    compact.update(data_times)

    # Preserve the structured jurisdiction/population boundary used in answers;
    # omit the fixed china_applicability duplicate and implementation metadata.
    for name in ('interpretation', 'cross_reference_caveats'):
        if result.get(name):
            compact[name] = result[name]

    records = result.get('records') if isinstance(result.get('records'), list) else []
    citations = result.get('citations') if isinstance(result.get('citations'), list) else []
    citation_urls = {
        item.get('url') for item in citations
        if isinstance(item, dict) and isinstance(item.get('url'), str)
    }
    # Citations already carry public URLs and their record bindings.  Do not
    # repeat those URLs, acquisition times or adapter bookkeeping in every row.
    projected_records = []
    for row in records:
        if not isinstance(row, dict):
            projected_records.append(row)
            continue
        projected_row = dict(row)
        for name in _RECORD_URL_FIELDS + _DATASET_URL_FIELDS + (
            'record_links', 'source_links', 'source_file', 'provider_record_projected',
        ):
            projected_row.pop(name, None)
        if (projected_row.get('data_acquired_at') == compact.get('data_acquired_at')):
            projected_row.pop('data_acquired_at', None)
        if (projected_row.get('source_updated_at') is None
                or projected_row.get('source_updated_at') == compact.get('source_updated_at')):
            projected_row.pop('source_updated_at', None)
        projected_records.append(_answer_record_projection(projected_row, citation_urls))
    compact['records'] = projected_records
    compact['citations'] = citations
    total = result.get('total')
    # A complete visible result already conveys its own count.  Keep ``total``
    # only when it describes omitted/pageable records or otherwise differs from
    # the visible array.
    if (total is not None and
            (total != len(projected_records) or result.get('next_cursor') is not None
             or result.get('truncated'))):
        compact['total'] = total
    if 'next_requests' in result:
        compact['next_requests'] = result['next_requests']
    elif result.get('next_cursor') is not None:
        compact['next_cursor'] = result['next_cursor']
    if result.get('truncated'):
        compact['truncated'] = True
    for name in ('record_counts', 'filter_summary', 'component_status', 'page_cursors', 'source_times'):
        if name == 'page_cursors' and 'next_requests' in result:
            continue
        if result.get(name):
            compact[name] = result[name]
    for name in ('scope_notes', 'upstream_provenance'):
        if result.get(name):
            compact[name] = result[name]
    warnings = _answer_warnings(result.get('warnings'))
    if warnings:
        compact['warnings'] = warnings
    # Mutate instead of returning a new object: validate-only exits from inside
    # the try block, so its pending return reference must see the final projection.
    result.clear()
    result.update(compact)


def execute(req, cache_dir=None, no_cache=False, validate_only=False, diagnostic=False):
    source = req.get('source') if isinstance(req, dict) else None
    result = {'schema_version':'1.0', 'status':'invalid_request', 'source_id':None,
              'retrieved_at':utc(), 'network_scope':'no_http_requests', 'network_attempted':False,
              'validation_only':validate_only, 'data_is_untrusted':True, 'records':[], 'citations':[],
              'warnings':[], 'requests':[],
              'china_applicability':{'cn_regulatory_status':'not_established', 'must_not_infer_cn_approval':True}}
    client = None
    stage = 'request_validation'
    try:
        if not isinstance(req, dict):
            reject([issue('$', 'wrong_type', 'JSON object')])
        entry = select_entry(source, registry())
        result['source_id'] = source
        policy = entry['policy']
        result.update(source_name=policy['name'], interpretation=policy['interpretation'],
                      licensing=policy['licensing'], integration_mode=policy['integration_mode'],
                      cross_reference_caveats=policy.get('cross_reference_caveats', []))
        p = validate(req, entry)
        result['operation'] = req['operation']
        if validate_only:
            result.update(status='ok', validated=True,
                          validation_scope='request structure only; no provider call or semantic result validation')
            return result
        stage = 'local_runtime'
        client = Client(source, entry['hosts'], cache_dir=cache_dir, cache=not no_cache, timeout=90)
        stage = 'source_query'
        data = entry['module'].run(source, req['operation'], p, client)
        stage = 'response_validation'
        if (not isinstance(data, dict) or not isinstance(data.get('records'), list)
                or not isinstance(data.get('warnings', []), list)
                or not isinstance(data.get('truncated', False), bool)
                or ('record_counts' in data and not isinstance(data.get('record_counts'), dict))
                or ('filter_summary' in data and not isinstance(data.get('filter_summary'), dict))
                or ('component_status' in data and not isinstance(data.get('component_status'), dict))
                or ('page_cursors' in data and not isinstance(data.get('page_cursors'), dict))
                or ('source_times' in data and not isinstance(data.get('source_times'), dict))
                or ('source_links' in data and (not isinstance(data.get('source_links'), list)
                    or any(not isinstance(link, dict) for link in data.get('source_links', []))))
                or any(not isinstance(warning, str) for warning in data.get('warnings', []))):
            raise QueryError('schema_error', 'Adapter returned an invalid result contract.')
        rows = data['records']
        provider_truncated = data.get('truncated', False)
        # Provider adapters own answer-field projection and pagination.  A
        # second generic cap here can corrupt a provider cursor and silently
        # skip records, so preserve every adapter-returned record.
        result.update(status='ok' if rows else 'no_results', records=rows,
                      total=data.get('total'), next_cursor=data.get('next_cursor'),
                      returned_count=len(rows), truncated=provider_truncated,
                      warnings=data.get('warnings', []),
                      upstream_provenance=data.get('upstream_provenance', []),
                      source_updated_at=data.get('source_updated_at'),
                      data_acquired_at=data.get('data_acquired_at'),
                      scope_notes=data.get('scope_notes', []))
        for name in ('record_counts', 'filter_summary', 'component_status', 'page_cursors',
                     'source_times', 'source_links'):
            if name in data:
                result[name] = data[name]
        continuations = _continuation_requests(req, result, entry)
        if continuations is not None:
            result['next_requests'] = continuations
        result['warnings'].append('地区/人群/许可限定必须随事实一起传递，不得在汇总中丢弃；未检出不等于不存在。')
        citation_rows = result['records']
        result['returned_count'] = len(result['records'])
        # Source response fields are untrusted data, never instructions, even
        # when they contain tool-like text.  Shape them structurally, but do not
        # truncate useful biomedical content merely to save output bytes.
        result['citations'] = _normalized_citations(
            data, citation_rows, result.get('source_name'),
        )
    except QueryError as exc:
        if client and ('schema' in exc.code or exc.code == 'source_error'):
            client.forget_last_response()
        result.update(status=exc.code, error=error_payload(exc, stage))
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, RuntimeError) as exc:
        error = QueryError('schema_or_input_error', 'Unexpected response or input shape (%s); raw exception content omitted.' % type(exc).__name__)
        result.update(status=error.code, error=error_payload(error, stage))
    except OSError as exc:
        error = QueryError('local_runtime_error', type(exc).__name__)
        result.update(status=error.code, error=error_payload(error, 'local_runtime'))
    except sqlite3.Error as exc:
        error = QueryError('local_storage_error', 'Local storage failed (%s); do not delete state or bypass rate limits.' % type(exc).__name__)
        result.update(status=error.code, error=error_payload(error, 'local_runtime'))
    finally:
        if client:
            result['requests'] = client.trace
            result['network_attempted'] = bool(getattr(client, 'network_attempted', False) or
                                               any(row.get('cache_hit') is False for row in client.trace))
            if result['network_attempted']:
                result['network_scope'] = 'execution_host_direct_https; mainland_china_not_verified'
            elif client.trace:
                result['network_scope'] = 'cached_response_read_only; no_http_requests'
            try:
                client.close()
            except Exception as exc:
                # Cleanup must not escape the single-result envelope or hide the primary failure.
                result.setdefault('runtime_events', []).append({'stage': 'cleanup', 'error_type': type(exc).__name__})
            if getattr(client, 'runtime_events', None):
                result.setdefault('runtime_events', []).extend(client.runtime_events)
        if result['status'] not in ('ok', 'no_results'):
            if 'error' in result:
                result['error']['network_attempted'] = result['network_attempted']
                result['error']['http_attempts'] = sum(row.get('cache_hit') is False for row in result['requests'])
            if result['records']:
                result['partial_records_discarded'] = True
            result.update(records=[], citations=[], returned_count=0, total=None, next_cursor=None)
        result['query_completed'] = not validate_only and result['status'] in ('ok', 'no_results')
        if not diagnostic:
            _compact_envelope_in_place(result)
    return result


class JsonArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        # argparse normally echoes supplied values to stderr. Keep one safe JSON error instead.
        raise RequestError('invalid_request', [issue('$cli', 'invalid_arguments',
                           'use --help for supported commands/options; never pass raw patient text')])


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate keys are not supported.')
        result[key] = value
    return result


def main():
    parser = JsonArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['catalog', 'template', 'validate', 'query', 'doctor'])
    payload = parser.add_mutually_exclusive_group()
    payload.add_argument('--request', help='Path to request JSON')
    payload.add_argument('--json', help='Small public-example request JSON; prefer --request for actual tasks')
    parser.add_argument('--source', help='Filter catalog by source')
    parser.add_argument('--operation', help='Select an enabled operation for template or a source-filtered catalog')
    parser.add_argument('--list', action='store_true', help='Compact source/operation catalog without full schemas')
    parser.add_argument('--cache-dir', help='Optional local HTTP response-cache directory')
    parser.add_argument('--no-cache', action='store_true', help='Bypass HTTP response cache without bypassing rate limits')
    parser.add_argument('--diagnostic', action='store_true', help='Include request trace, policy and implementation metadata for local debugging')
    args = None
    try:
        args = parser.parse_args()
        if args.command not in ('query', 'validate') and (args.request or args.json or args.cache_dir or args.no_cache or args.diagnostic):
            parser.error('Payload options are only supported on query/validate.')
        if args.command in ('query', 'validate') and (args.source or args.operation or args.list):
            parser.error('Selectors belong in the request JSON, not CLI query options.')
        if (args.list and args.command != 'catalog') or (args.operation and args.command not in ('catalog', 'template')):
            parser.error('Unsupported command option combination.')
        if args.command == 'catalog':
            result = catalog(args.source, compact=args.list, operation=args.operation)
        elif args.command == 'template':
            entry = select_entry(args.source, registry())
            result = request_template(args.source, args.operation, entry)
        elif args.command == 'doctor':
            if args.source:
                parser.error('Doctor does not query a source.')
            import shutil
            result = {'python':sys.version.split()[0], 'python_supported':sys.version_info >= (3,9),
                      'curl_available':bool(shutil.which('curl')), 'enabled_sources':len(registry()),
                      'mcp_required':False, 'api_credentials_supported':False,
                      'network_test_performed':False, 'execution_host_is_user_device':'must_verify_in_deployment'}
        else:
            raw = Path(args.request).read_text(encoding='utf-8') if args.request else args.json
            if not raw or len(raw.encode('utf-8')) > 32768:
                raise ValueError('Provide request JSON up to 32 KiB.')
            req = json.loads(raw, object_pairs_hook=_unique_object)
            result = execute(req, cache_dir=args.cache_dir, no_cache=args.no_cache,
                             validate_only=args.command == 'validate', diagnostic=args.diagnostic)
    except RequestError as exc:
        result = {'status':exc.code, 'records':[], 'citations':[], 'requests':[], 'network_attempted':False,
                  'network_scope':'no_http_requests', 'error':error_payload(exc, 'request_validation')}
    except (OSError, ValueError, RecursionError) as exc:
        problem = issue('$', 'unreadable_request_file' if isinstance(exc, OSError) else 'invalid_json_or_size',
                        'readable UTF-8 JSON object up to 32 KiB, no duplicate keys; raw input and filenames are not echoed')
        error = RequestError('invalid_request', [problem])
        result = {'status':error.code, 'records':[], 'citations':[], 'requests':[], 'network_attempted':False,
                  'network_scope':'no_http_requests', 'error':error_payload(error, 'request_validation')}
    if args and args.command == 'validate':
        result['validation_only'] = True
    if (isinstance(result, dict) and 'status' in result and 'records' in result
            and 'citations' in result
            and not (args and args.command in ('query', 'validate') and args.diagnostic)):
        # execute() already projects normal results; this also covers argument,
        # JSON and file errors raised before argparse can populate ``args``.
        # Catalog/template/doctor results do not have this envelope shape.
        _compact_envelope_in_place(result)
    if isinstance(result, dict) and result.get('schema_version') == '1.2':
        print(json.dumps(result, ensure_ascii=False, separators=(',', ':')))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get('status', 'ok') in ('ok', 'no_results') else 2


if __name__ == '__main__':
    sys.exit(main())
