"""Small answer-facing responses; evidence and provenance each occur once."""
from urllib.parse import urlsplit


def _pick(value, keys):
    return {key: value[key] for key in keys if key in value}


def _url(value):
    if not isinstance(value, str) or any(ord(c) < 32 for c in value):
        return None
    try:
        parts = urlsplit(value)
        return value if parts.scheme in {'http', 'https'} and parts.hostname and not parts.username and not parts.password else None
    except ValueError:
        return None


def _source(source, discovery=False):
    freshness = source.get('freshness', {})
    card = _pick(source, ('id', 'title'))
    card['url'] = _url(source.get('source_url', source.get('url')))
    for key in ('published_at', 'source_updated_at'):
        card[key] = source.get(key, freshness.get(key))
    if source.get('issued_at'):
        card['issued_at'] = source['issued_at']
    verified = source.get('verified_at', freshness.get('verified_at'))
    if verified:
        card['last_checked_at'] = verified[:10]
    if freshness.get('refresh_recommended'):
        card['refresh_recommended'] = True
    if source.get('coverage_note'):
        card['coverage_note'] = source['coverage_note']
    if discovery:
        card.update(_pick(source, ('kind', 'region_codes', 'insurance_types', 'effective_from', 'effective_to', 'topics')))
    # Unread images/attachments are a real evidence gap, unlike extraction logs.
    for key in ('unindexed_body_images', 'unindexed_attachment_links'):
        if source.get(key):
            card[key] = source[key]
    if source.get('is_public_abridged_version'):
        card['is_public_abridged_version'] = True
    return card


def _record(entry):
    record = _pick(entry, ('id', 'source_id', 'kind', 'title', 'locator'))
    data = entry.get('data', {})
    record.update(_pick(data, ('record_type', 'previous_record_id', 'next_record_id', 'knowledge_record_id', 'pdf_page', 'printed_page', 'scope_note', 'excerpt_scope')))
    if 'text' in entry:
        record['text'] = entry['text']
        record['record_complete'] = True
    else:
        excerpts = entry.get('excerpts', [])
        record['text'] = '\n'.join(e['text'] for e in excerpts)
        record['record_complete'] = bool(excerpts) and all(not e.get('truncated', True) for e in excerpts)
    record['applicability'] = _pick(entry.get('applicability', {}), (
        'region_codes', 'insurance_types', 'effective_from', 'effective_to',
        'temporal_status', 'published_after_service_date',
    ))
    position = entry.get('catalog_position')
    if position:
        record['catalog_position'] = _pick(position, (
            'document_section', 'section_type', 'negotiated_section',
            'negotiated_status_supported_by_section',
        ))
    context_ids = [r['id'] for r in entry.get('context_records', [])]
    if context_ids:
        record['context_ids'] = list(dict.fromkeys(context_ids))
    return record


def _drug_codes(result):
    response = _pick(result, ('operation', 'status', 'queried_at', 'error'))
    response['query_outcome'] = _pick(result.get('query_outcome') or {
        'query_completed': False, 'matching_records': 'unknown',
        'summary': '本次未取得可用查询结果，是否有匹配记录尚未确认。',
    }, ('query_completed', 'matching_records', 'summary'))
    response['sources'] = [{'title': '国家医保药品分类与代码公开查询', 'url': _url(result.get('source', {}).get('url'))}]
    if 'display_rows' in result:
        response['display_rows'] = []
        # Keep distinct public identities, history and mapping fields when available.
        additional = {
            'goodsStandardCode': '药品本位码', 'goodsCodeHistory': '历史品规码',
            'oldApprovalCode': '历史批准文号', 'goodsName': '商品名称',
            'realityMedicinemodel': '实际剂型', 'realityOutlook': '实际规格',
            'materialName': '包装材质', 'productCode': '医保目录编号',
            'productName': '目录药品名称', 'productMedicinemodel': '目录剂型',
            'productInsuranceType': '目录映射类别', 'productRemark': '目录支付限定',
            'version': '来源数据版本', 'marketState': '来源上市状态',
        }
        for display, raw in zip(result['display_rows'], result.get('items', [])):
            row = {k: v for k, v in display.items() if k != '代码字符数'}
            row.update({label: raw[key] for key, label in additional.items() if raw.get(key) not in (None, '')})
            response['display_rows'].append(row)
    page = result.get('pagination')
    if page:
        response['pagination'] = _pick(page, ('requested_page', 'rows_per_page', 'records', 'total_pages', 'returned_rows', 'has_next_page', 'next_page_within_query_budget'))
    response['reimbursement_decision'] = 'not_assessed'
    return response


def compact_response(result):
    if result.get('operation') == 'drug_codes':
        return _drug_codes(result)
    response = _pick(result, ('operation', 'status', 'error', 'missing_fields', 'message'))
    if result.get('status') in {'invalid_input', 'source_unavailable', 'error'}:
        return response
    op = result.get('operation')
    if op == 'status':
        meta = result.get('metadata', {})
        response['source_count'] = meta.get('source_count')
        response['record_count'] = meta.get('record_count')
        response['index_matches_corpus'] = result.get('coverage', {}).get('index_matches_corpus')
        response['available_operations'] = result.get('available_operations', [])
        return response
    entries = result.get('items', []) if op == 'search' else []
    if op == 'get_record':
        entries = [result['record']] if result.get('record') else []
        response['record'] = _record(entries[0]) if entries else None
    elif op == 'search':
        response['items'] = [_record(e) for e in entries]
    contexts = {}
    for entry in entries:
        for context in entry.get('context_records', []):
            contexts.setdefault(context['id'], context)
    # If a context is already a candidate, promote it to its complete text in place.
    # This preserves exception clauses without repeating their body in two arrays.
    entry_ids = {e['id'] for e in entries}
    if op == 'search':
        response['items'] = [_record(contexts[e['id']]) if e['id'] in contexts else _record(e) for e in entries]
    related = [r for rid, r in contexts.items() if rid not in entry_ids]
    if related:
        response['context_records'] = [_record(r) for r in related]
    sources = {s['id']: s for s in result.get('sources', [])}
    for context in contexts.values():
        for source in context.get('sources', []):
            sources.setdefault(source['id'], {**source, 'freshness': context.get('freshness', {})})
    response['sources'] = [_source(s, discovery=op == 'list_sources') for s in sources.values()]
    notes = list(dict.fromkeys(note for e in entries for note in e.get('reading_notes', [])))
    if contexts:
        notes.append('关联原文是制度背景，须核对一般规则及例外；关联不证明文件点名转引，也不决定个人待遇。')
    if notes:
        response['reading_notes'] = notes
    if result.get('pagination'):
        response['pagination'] = _pick(result['pagination'], ('offset', 'limit', 'returned', 'total_matches', 'next_offset', 'out_of_range'))
    if op in {'search', 'get_record'}:
        response['reimbursement_decision'] = 'not_assessed'
    return response
