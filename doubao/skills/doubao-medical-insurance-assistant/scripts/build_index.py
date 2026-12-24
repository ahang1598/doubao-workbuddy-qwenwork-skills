#!/usr/bin/env python3
"""Build an atomic SQLite FTS index from the bundled, reviewed public corpus."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import sqlite3
import tempfile
from pathlib import Path

from insurance_common import (CORPUS_PATH, INDEX_PATH, INDEX_VERSION, KINDS, QueryError,
                              date_value, inherited, insurance_value, region_value, terms)


def _string(value, name):
    if not isinstance(value, str) or not value.strip():
        raise QueryError(f"{name} must be a nonempty string")
    return value


def _regions(value, name):
    if not isinstance(value, list) or not value:
        raise QueryError(f"{name} must contain at least one explicit region")
    return list(dict.fromkeys(region_value(v) for v in value))


def build_index(corpus_path=CORPUS_PATH, index_path=INDEX_PATH):
    corpus_path, index_path = Path(corpus_path), Path(index_path)
    raw = corpus_path.read_bytes()
    corpus = json.loads(raw)
    if corpus.get("schema_version") != "1.0":
        raise QueryError("Unsupported corpus schema_version")
    if not isinstance(corpus.get("sources"), list) or not isinstance(corpus.get("records"), list):
        raise QueryError("Corpus sources and records must be lists")
    sources = {}
    for src in corpus["sources"]:
        sid = _string(src.get("id"), "source.id")
        if sid in sources:
            raise QueryError(f"Duplicate source id: {sid}")
        _string(src.get("title"), f"source {sid}.title")
        url = _string(src.get("source_url"), f"source {sid}.source_url")
        if not url.startswith(("https://", "http://")):
            raise QueryError(f"source {sid} must have an HTTP(S) evidence URL")
        _regions(src.get("region_codes"), f"source {sid}.region_codes")
        start = date_value(src.get("effective_from"), "source.effective_from")
        end = date_value(src.get("effective_to"), "source.effective_to")
        if start and end and start > end:
            raise QueryError(f"Inverted effective date range: {sid}")
        if not isinstance(src.get("insurance_types", []), list):
            raise QueryError("source.insurance_types must be a list")
        for category in src.get("insurance_types", []):
            insurance_value(category)
        sources[sid] = src
    if not sources:
        raise QueryError("Corpus must contain at least one source")
    index_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=index_path.name + ".", suffix=".tmp", dir=index_path.parent)
    os.close(fd)
    conn = None
    try:
        conn = sqlite3.connect(tmp)
        conn.executescript("""
          CREATE TABLE metadata(key TEXT PRIMARY KEY, value TEXT NOT NULL);
          CREATE TABLE sources(id TEXT PRIMARY KEY, raw_json TEXT NOT NULL);
          CREATE TABLE records(id TEXT PRIMARY KEY, source_id TEXT NOT NULL, kind TEXT NOT NULL,
            title TEXT NOT NULL, text TEXT NOT NULL, region_json TEXT NOT NULL,
            insurance_json TEXT NOT NULL, effective_from TEXT, effective_to TEXT,
            raw_json TEXT NOT NULL);
          CREATE INDEX records_source ON records(source_id);
          CREATE INDEX records_kind ON records(kind);
          CREATE VIRTUAL TABLE search_index USING fts5(record_id UNINDEXED, tokens, tokenize='unicode61');
        """)
        for sid, src in sources.items():
            conn.execute("INSERT INTO sources VALUES (?,?)", (sid, json.dumps(src, ensure_ascii=False)))
        ids = set()
        record_types = {}
        for rec in corpus["records"]:
            rid = _string(rec.get("id"), "record.id")
            if rid in ids:
                raise QueryError(f"Duplicate record id: {rid}")
            ids.add(rid)
            if not isinstance(rec.get("data", {}), dict):
                raise QueryError(f"record {rid}.data must be an object")
            record_type = rec.get("data", {}).get("record_type", "evidence_record")
            record_types[record_type] = record_types.get(record_type, 0) + 1
            src = sources.get(rec.get("source_id"))
            if src is None:
                raise QueryError(f"Orphan record source: {rid}")
            kind = rec.get("kind")
            if kind not in KINDS:
                raise QueryError(f"Unsupported record kind: {kind}")
            title = _string(rec.get("title"), f"record {rid}.title")
            body = _string(rec.get("text"), f"record {rid}.text")
            if rec.get("locator") is None:
                raise QueryError(f"Missing original evidence locator: {rid}")
            regions = _regions(inherited(rec, src, "region_codes"), f"record {rid}.region_codes")
            insurances = inherited(rec, src, "insurance_types", [])
            if not isinstance(insurances, list):
                raise QueryError("record.insurance_types must be a list")
            insurances = [insurance_value(v) for v in insurances]
            start = date_value(inherited(rec, src, "effective_from"), "record.effective_from")
            end = date_value(inherited(rec, src, "effective_to"), "record.effective_to")
            if start and end and start > end:
                raise QueryError(f"Inverted effective date range: {rid}")
            search_terms = rec.get("search_terms", [])
            if not isinstance(search_terms, list) or any(not isinstance(v, str) for v in search_terms):
                raise QueryError(f"Invalid search_terms: {rid}")
            conn.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?)", (
                rid, rec["source_id"], kind, title, body, json.dumps(regions),
                json.dumps(insurances), start, end, json.dumps(rec, ensure_ascii=False)))
            tokens = terms(title + " " + body + " " + " ".join(search_terms))
            conn.execute("INSERT INTO search_index VALUES (?,?)", (rid, " ".join(tokens)))
        for rec in corpus["records"]:
            linked = rec.get("data", {}).get("knowledge_record_id")
            if linked and linked not in ids:
                raise QueryError(f"Missing linked knowledge record: {rec['id']} -> {linked}")
            context = rec.get("data", {}).get("context_record_ids", [])
            if not isinstance(context, list) or any(not isinstance(rid, str) or rid not in ids for rid in context):
                raise QueryError(f"Invalid context record references: {rec['id']}")
        metadata = {
            "index_version": INDEX_VERSION,
            "corpus_sha256": hashlib.sha256(raw).hexdigest(),
            "corpus_built_at": corpus.get("built_at"),
            "indexed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source_count": len(sources), "record_count": len(ids),
            "record_types": record_types,
            "tokenization": "Chinese overlapping bigrams plus alphanumeric words; original evidence retained",
        }
        conn.executemany("INSERT INTO metadata VALUES (?,?)", ((k, json.dumps(v)) for k, v in metadata.items()))
        conn.commit()
        if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise QueryError("New SQLite index did not pass integrity_check")
        conn.close()
        conn = None
        os.replace(tmp, index_path)
        return {"status": "ok", "index_path": str(index_path), **metadata}
    finally:
        if conn is not None:
            conn.close()
        if os.path.exists(tmp):
            os.unlink(tmp)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=CORPUS_PATH)
    parser.add_argument("--output", type=Path, default=INDEX_PATH)
    args = parser.parse_args()
    try:
        result = build_index(args.corpus, args.output)
    except (ValueError, OSError, sqlite3.Error) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
