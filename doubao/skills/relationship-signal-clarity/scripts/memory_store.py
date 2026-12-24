#!/usr/bin/env python3
"""Consent-gated local SQLite memory store for read-between Skill.

Default is NO persistence. User must explicitly opt in via `init`.
All writes carry immutable source-provenance tags.
Cross-platform: Windows, macOS, Linux. Python 3.8+ standard library only.
"""

import argparse
import json
import os
import sqlite3
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

# --- Constants ---
PROHIBITED_PATTERNS = [
    (r'\b\d{15,18}\b', 'ID number (15-18 digits)'),
    (r'\b\d{3}-\d{2}-\d{4}\b', 'SSN-like pattern'),
    (r'password|passwd|pwd\s*[:=]', 'Password pattern'),
    (r'\b\d{16,19}\b', 'Credit card number'),
    (r'(?:road|street|路|街|道| Avenue| Lane| Drive)\s+\d+', 'Exact address'),
]

SOURCE_CATEGORIES = (
    'user-confirmed',
    'user-reported-about-other',
    'observed-event',
    'agent-hypothesis',
    'unknown',
)

VALID_CONFIDENCE = ('LOW', 'MEDIUM', 'HIGH')
VALID_STATUS = ('active', 'paused', 'deleted')
VALID_EVENT_TYPES = (
    'contact_initiated', 'date', 'conflict', 'important_conversation',
    'agreement', 'other'
)

SCHEMA_VERSION = 3
CREATE_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS objects (
        id TEXT PRIMARY KEY,
        code_name TEXT NOT NULL,
        created_at TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'active'
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS events (
        id TEXT PRIMARY KEY,
        object_id TEXT NOT NULL REFERENCES objects(id) ON DELETE CASCADE,
        timestamp TEXT NOT NULL,
        event_type TEXT NOT NULL,
        summary TEXT NOT NULL,
        source TEXT NOT NULL,
        confidence TEXT NOT NULL DEFAULT 'MEDIUM'
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS facts (
        id TEXT PRIMARY KEY,
        object_id TEXT NOT NULL REFERENCES objects(id) ON DELETE CASCADE,
        fact TEXT NOT NULL,
        source_category TEXT NOT NULL,
        verified TEXT NOT NULL DEFAULT 'unverified',
        created_at TEXT NOT NULL,
        superseded_by TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS hypotheses (
        id TEXT PRIMARY KEY,
        object_id TEXT NOT NULL REFERENCES objects(id) ON DELETE CASCADE,
        hypothesis TEXT NOT NULL,
        confidence TEXT NOT NULL DEFAULT 'LOW',
        basis TEXT,
        falsification TEXT,
        created_at TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'active'
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS audit_log (
        id TEXT PRIMARY KEY,
        timestamp TEXT NOT NULL,
        action TEXT NOT NULL,
        object_id TEXT REFERENCES objects(id) ON DELETE CASCADE,
        detail TEXT,
        target_table TEXT,
        target_id TEXT,
        reversible INTEGER NOT NULL DEFAULT 0,
        reversed_at TEXT
    )
    """,
)

AUDIT_MIGRATION_COLUMNS = (
    ("target_table", "TEXT"),
    ("target_id", "TEXT"),
    ("reversible", "INTEGER NOT NULL DEFAULT 0"),
    ("reversed_at", "TEXT"),
)

REVERSIBLE_TABLES = {
    "events": "Event",
    "facts": "Fact",
    "hypotheses": "Hypothesis",
}


class MemoryStoreError(RuntimeError):
    """Raised when a requested memory operation would violate the contract."""


def get_db_paths(db_path_str):
    """Return (db_path, consent_path) as Path objects."""
    db_path = Path(db_path_str).resolve()
    consent_path = db_path.with_suffix('.consent.json')
    return db_path, consent_path


def check_consent(consent_path):
    """Verify consent file exists. Return True if consented."""
    if not consent_path.exists():
        print("ERROR: No consent file found. Run 'init' first to enable memory storage.",
              file=sys.stderr)
        return False
    return True


def check_prohibited(text):
    """Check text for prohibited data patterns. Return list of matched labels."""
    import re
    found = []
    for pattern, label in PROHIBITED_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            found.append(label)
    return found


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def schema_is_current(conn):
    tables = {
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
    }
    required_tables = {"objects", "events", "facts", "hypotheses", "audit_log"}
    if not required_tables.issubset(tables):
        return False
    columns = {row[1] for row in conn.execute("PRAGMA table_info(audit_log)")}
    required_columns = {name for name, _definition in AUDIT_MIGRATION_COLUMNS}
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    return version >= SCHEMA_VERSION and required_columns.issubset(columns)


def migrate_schema(conn):
    """Create or migrate the schema atomically on an already-open connection."""
    if schema_is_current(conn):
        return
    previous_version = conn.execute("PRAGMA user_version").fetchone()[0]
    conn.execute("BEGIN IMMEDIATE")
    try:
        for statement in CREATE_STATEMENTS:
            conn.execute(statement)

        columns = {
            row[1] for row in conn.execute("PRAGMA table_info(audit_log)")
        }
        for name, definition in AUDIT_MIGRATION_COLUMNS:
            if name not in columns:
                conn.execute(
                    f"ALTER TABLE audit_log ADD COLUMN {name} {definition}"
                )

        # Old audit rows did not identify their target record and duplicated
        # sensitive content. Keep action/timestamp/object metadata, remove the
        # copied body, and leave those rows explicitly non-reversible.
        if previous_version < 2:
            conn.execute(
                "UPDATE audit_log SET detail=?, reversible=0 "
                "WHERE target_table IS NULL AND target_id IS NULL",
                ("Legacy audit retained without content; not reversible",),
            )

        # A historical forget implementation could delete an object while
        # foreign keys were disabled, leaving sensitive orphan rows behind.
        # Upgrade restores the promised forget semantics transactionally.
        for table in ("events", "facts", "hypotheses"):
            conn.execute(
                f"DELETE FROM {table} WHERE NOT EXISTS "
                f"(SELECT 1 FROM objects WHERE objects.id={table}.object_id)"
            )
        conn.execute(
            "DELETE FROM audit_log WHERE object_id IS NOT NULL AND NOT EXISTS "
            "(SELECT 1 FROM objects WHERE objects.id=audit_log.object_id)"
        )
        conn.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def connect_database(db_path):
    """Open a database with foreign-key enforcement and current schema."""
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        enabled = conn.execute("PRAGMA foreign_keys").fetchone()[0]
        if enabled != 1:
            raise MemoryStoreError("Could not enable SQLite foreign-key enforcement.")
        conn.execute("PRAGMA busy_timeout=5000")
        migrate_schema(conn)
        return conn
    except Exception:
        conn.close()
        raise


def begin_write(conn):
    conn.execute("BEGIN IMMEDIATE")


def require_object(conn, object_id, required_status=None):
    row = conn.execute(
        "SELECT id, code_name, status FROM objects WHERE id=?", (object_id,)
    ).fetchone()
    if row is None:
        raise MemoryStoreError(f"Object not found: {object_id}")
    if required_status is not None and row[2] != required_status:
        if row[2] == "paused":
            raise MemoryStoreError(
                f"Object {object_id} is paused; resume it before recording data."
            )
        raise MemoryStoreError(
            f"Object {object_id} is {row[2]}; expected {required_status}."
        )
    return row


def insert_audit(
    conn,
    action,
    object_id,
    detail,
    *,
    target_table=None,
    target_id=None,
    reversible=False,
):
    conn.execute(
        "INSERT INTO audit_log "
        "(id, timestamp, action, object_id, detail, target_table, target_id, reversible) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            str(uuid.uuid4()),
            now_iso(),
            action,
            object_id,
            detail,
            target_table,
            target_id,
            1 if reversible else 0,
        ),
    )


def cmd_init(args):
    db_path, consent_path = get_db_paths(args.db_path)

    if db_path.exists():
        print(f"Database already exists: {db_path}")
        print("Use 'destroy' to remove it first, or use a different --db-path.")
        return 1

    # Create parent directory
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Consent gate
    print("=== Structured Memory Consent ===")
    print(f"Database will be stored at: {db_path}")
    print("Data stored: code names, events, facts, hypotheses (see structured-memory.md)")
    print("Data is stored as local SQLite (unencrypted).")
    print("You can pause, view, undo, or delete at any time.")
    print("Type 'yes' to confirm you want to enable structured memory:")

    response = input("> ").strip().lower()
    if response != 'yes':
        print("Consent not given. Memory store NOT created.")
        return 1

    # Create database. Every connection, including this one, enables foreign keys.
    conn = connect_database(db_path)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
    finally:
        conn.close()

    # Write consent file
    consent_data = {
        'db_path': str(db_path),
        'consented_at': now_iso(),
        'scope': 'read-between structured memory mode 2',
        'note': 'Delete this file to revoke consent and disable writes.'
    }
    consent_path.write_text(json.dumps(consent_data, indent=2, ensure_ascii=False),
                            encoding='utf-8')

    # Set restrictive permissions on Windows-equivalent way via warning
    print(f"Memory store initialized: {db_path}")
    print("WARNING: Database is stored as local plaintext SQLite. Do not place in shared or synced folders.")
    return 0


def cmd_status(args):
    db_path, consent_path = get_db_paths(args.db_path)
    if not db_path.exists():
        print("No database found. Run 'init' first.")
        return 1

    conn = connect_database(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    objects = cur.execute("SELECT id, code_name, status, created_at FROM objects WHERE status != 'deleted'").fetchall()
    print(f"=== Memory Store Status ===")
    print(f"Database: {db_path}")
    print(f"Objects: {len(objects)}")

    for obj in objects:
        event_count = cur.execute("SELECT COUNT(*) FROM events WHERE object_id=?", (obj['id'],)).fetchone()[0]
        fact_count = cur.execute("SELECT COUNT(*) FROM facts WHERE object_id=?", (obj['id'],)).fetchone()[0]
        hyp_count = cur.execute("SELECT COUNT(*) FROM hypotheses WHERE object_id=? AND status='active'",
                                (obj['id'],)).fetchone()[0]
        print(f"  [{obj['status']}] {obj['code_name']} — {event_count} events, {fact_count} facts, {hyp_count} hypotheses")

    conn.close()
    return 0


def cmd_add_object(args):
    db_path, consent_path = get_db_paths(args.db_path)
    if not check_consent(consent_path):
        return 1
    if not db_path.exists():
        print("ERROR: Database not found. Run 'init' first.", file=sys.stderr)
        return 1

    # Check prohibited in code_name
    prohibited = check_prohibited(args.code_name)
    if prohibited:
        print(f"ERROR: Code name contains prohibited data: {', '.join(prohibited)}", file=sys.stderr)
        return 1

    obj_id = str(uuid.uuid4())
    conn = connect_database(db_path)
    try:
        begin_write(conn)
        conn.execute(
            "INSERT INTO objects (id, code_name, created_at) VALUES (?, ?, ?)",
            (obj_id, args.code_name, now_iso()),
        )
        insert_audit(conn, "add-object", obj_id, "Object created")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    print(f"Object created: {obj_id} ({args.code_name})")
    return 0


def cmd_add_event(args):
    db_path, consent_path = get_db_paths(args.db_path)
    if not check_consent(consent_path):
        return 1
    if not db_path.exists():
        print("ERROR: Database not found.", file=sys.stderr)
        return 1

    if args.source not in SOURCE_CATEGORIES:
        print(f"ERROR: Invalid source '{args.source}'. Must be one of: {SOURCE_CATEGORIES}", file=sys.stderr)
        return 1
    if args.source == "unknown":
        print("ERROR: Source 'unknown' is not writable; verify provenance first.", file=sys.stderr)
        return 1
    if args.confidence.upper() not in VALID_CONFIDENCE:
        print(f"ERROR: Invalid confidence '{args.confidence}'.", file=sys.stderr)
        return 1

    prohibited = check_prohibited(args.summary)
    if prohibited:
        print(f"ERROR: Summary contains prohibited data: {', '.join(prohibited)}", file=sys.stderr)
        return 1

    event_id = str(uuid.uuid4())
    conn = connect_database(db_path)
    try:
        begin_write(conn)
        require_object(conn, args.object_id, "active")
        conn.execute(
            "INSERT INTO events (id, object_id, timestamp, event_type, summary, source, confidence) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                event_id,
                args.object_id,
                now_iso(),
                args.event_type,
                args.summary,
                args.source,
                args.confidence.upper(),
            ),
        )
        insert_audit(
            conn,
            "add-event",
            args.object_id,
            json.dumps({"event_type": args.event_type}, ensure_ascii=False),
            target_table="events",
            target_id=event_id,
            reversible=True,
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    print(f"Event recorded: {event_id}")
    return 0


def cmd_add_fact(args):
    db_path, consent_path = get_db_paths(args.db_path)
    if not check_consent(consent_path):
        return 1
    if not db_path.exists():
        print("ERROR: Database not found.", file=sys.stderr)
        return 1

    if args.source_category not in SOURCE_CATEGORIES:
        print(f"ERROR: Invalid source_category '{args.source_category}'.", file=sys.stderr)
        return 1
    if args.source_category == "unknown":
        print("ERROR: Source category 'unknown' is not writable; verify provenance first.", file=sys.stderr)
        return 1

    prohibited = check_prohibited(args.fact)
    if prohibited:
        print(f"ERROR: Fact contains prohibited data: {', '.join(prohibited)}", file=sys.stderr)
        return 1

    fact_id = str(uuid.uuid4())
    conn = connect_database(db_path)
    try:
        begin_write(conn)
        require_object(conn, args.object_id, "active")
        conn.execute(
            "INSERT INTO facts (id, object_id, fact, source_category, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (fact_id, args.object_id, args.fact, args.source_category, now_iso()),
        )
        insert_audit(
            conn,
            "add-fact",
            args.object_id,
            json.dumps({"source_category": args.source_category}, ensure_ascii=False),
            target_table="facts",
            target_id=fact_id,
            reversible=True,
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    print(f"Fact recorded: {fact_id}")
    return 0


def cmd_add_hypothesis(args):
    db_path, consent_path = get_db_paths(args.db_path)
    if not check_consent(consent_path):
        return 1
    if not db_path.exists():
        print("ERROR: Database not found.", file=sys.stderr)
        return 1

    if args.confidence.upper() not in VALID_CONFIDENCE:
        print(f"ERROR: Invalid confidence '{args.confidence}'.", file=sys.stderr)
        return 1

    for field_name, value in (
        ("Hypothesis", args.hypothesis),
        ("Basis", args.basis or ""),
        ("Falsification", args.falsification or ""),
    ):
        prohibited = check_prohibited(value)
        if prohibited:
            print(
                f"ERROR: {field_name} contains prohibited data: {', '.join(prohibited)}",
                file=sys.stderr,
            )
            return 1

    hyp_id = str(uuid.uuid4())
    conn = connect_database(db_path)
    try:
        begin_write(conn)
        require_object(conn, args.object_id, "active")
        conn.execute(
            "INSERT INTO hypotheses "
            "(id, object_id, hypothesis, confidence, basis, falsification, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                hyp_id,
                args.object_id,
                args.hypothesis,
                args.confidence.upper(),
                args.basis or "",
                args.falsification or "",
                now_iso(),
            ),
        )
        insert_audit(
            conn,
            "add-hypothesis",
            args.object_id,
            json.dumps({"confidence": args.confidence.upper()}, ensure_ascii=False),
            target_table="hypotheses",
            target_id=hyp_id,
            reversible=True,
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    print(f"Hypothesis recorded: {hyp_id}")
    return 0


def cmd_query(args):
    db_path, _ = get_db_paths(args.db_path)
    if not db_path.exists():
        print("ERROR: Database not found.", file=sys.stderr)
        return 1

    conn = connect_database(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    obj = cur.execute("SELECT * FROM objects WHERE id=?", (args.object_id,)).fetchone()
    if not obj:
        print(json.dumps({'error': 'Object not found'}, ensure_ascii=False))
        conn.close()
        return 1

    events = [dict(r) for r in cur.execute("SELECT * FROM events WHERE object_id=? ORDER BY timestamp DESC LIMIT 50",
                                            (args.object_id,)).fetchall()]
    facts = [dict(r) for r in cur.execute("SELECT * FROM facts WHERE object_id=? AND superseded_by IS NULL",
                                           (args.object_id,)).fetchall()]
    hypotheses = [dict(r) for r in cur.execute("SELECT * FROM hypotheses WHERE object_id=? AND status='active'",
                                                (args.object_id,)).fetchall()]

    result = {
        'object': dict(obj),
        'events': events,
        'facts': facts,
        'hypotheses': hypotheses,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    conn.close()
    return 0


def cmd_pause(args):
    db_path, consent_path = get_db_paths(args.db_path)
    if not check_consent(consent_path):
        return 1
    if not db_path.exists():
        print("ERROR: Database not found.", file=sys.stderr)
        return 1
    conn = connect_database(db_path)
    try:
        begin_write(conn)
        require_object(conn, args.object_id, "active")
        conn.execute(
            "UPDATE objects SET status='paused' WHERE id=?", (args.object_id,)
        )
        insert_audit(conn, "pause", args.object_id, "Object paused")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    print(f"Object {args.object_id} paused.")
    return 0


def cmd_resume(args):
    db_path, consent_path = get_db_paths(args.db_path)
    if not check_consent(consent_path):
        return 1
    if not db_path.exists():
        print("ERROR: Database not found.", file=sys.stderr)
        return 1
    conn = connect_database(db_path)
    try:
        begin_write(conn)
        require_object(conn, args.object_id, "paused")
        conn.execute(
            "UPDATE objects SET status='active' WHERE id=?", (args.object_id,)
        )
        insert_audit(conn, "resume", args.object_id, "Object resumed")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    print(f"Object {args.object_id} resumed.")
    return 0


def cmd_undo_last(args):
    db_path, consent_path = get_db_paths(args.db_path)
    if not check_consent(consent_path):
        return 1
    if not db_path.exists():
        print("ERROR: Database not found.", file=sys.stderr)
        return 1
    conn = connect_database(db_path)
    try:
        begin_write(conn)
        require_object(conn, args.object_id)
        last = conn.execute(
            "SELECT id, timestamp, action, target_table, target_id "
            "FROM audit_log "
            "WHERE object_id=? AND reversible=1 AND reversed_at IS NULL "
            "ORDER BY rowid DESC LIMIT 1",
            (args.object_id,),
        ).fetchone()
        if last is None:
            conn.rollback()
            print("No reversible data writes remain for this object.")
            return 1

        audit_id, timestamp, action, target_table, target_id = last
        if target_table not in REVERSIBLE_TABLES or not target_id:
            raise MemoryStoreError("Latest reversible audit target is invalid.")

        print(
            f"Last reversible write: {action} at {timestamp} "
            f"({target_table}/{target_id})"
        )
        print("Undo this data write? Type 'yes' to confirm:")
        response = input("> ").strip().lower()
        if response != "yes":
            conn.rollback()
            print("Undo cancelled.")
            return 0

        deleted = conn.execute(
            f"DELETE FROM {target_table} WHERE id=? AND object_id=?",
            (target_id, args.object_id),
        )
        if deleted.rowcount != 1:
            raise MemoryStoreError(
                "The audited data record no longer exists; no changes were committed."
            )
        conn.execute(
            "UPDATE audit_log SET reversed_at=?, detail=? WHERE id=?",
            (
                now_iso(),
                json.dumps(
                    {"result": "reversed", "target_table": target_table},
                    ensure_ascii=False,
                ),
                audit_id,
            ),
        )
        insert_audit(
            conn,
            "undo",
            args.object_id,
            json.dumps(
                {"result": "data record deleted", "target_table": target_table},
                ensure_ascii=False,
            ),
            target_table=target_table,
            target_id=target_id,
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    print(f"Last reversible data write removed from {target_table}.")
    return 0


def cmd_forget_object(args):
    db_path, consent_path = get_db_paths(args.db_path)
    if not check_consent(consent_path):
        return 1
    if not db_path.exists():
        print("ERROR: Database not found.", file=sys.stderr)
        return 1

    conn = connect_database(db_path)
    try:
        obj = conn.execute(
            "SELECT id, code_name FROM objects WHERE id=?", (args.object_id,)
        ).fetchone()
    finally:
        conn.close()
    if obj is None:
        print("Object not found.")
        return 1

    print(f"This will DELETE ALL data for object '{obj[1]}' (events, facts, hypotheses, audit log).")
    print("Type 'yes' to confirm permanent deletion:")

    response = input("> ").strip().lower()
    if response != 'yes':
        print("Deletion cancelled.")
        return 0

    # Legacy audit tables may predate the audit foreign-key constraint. Remove
    # those rows explicitly in the same transaction as the cascading delete.
    conn = connect_database(db_path)
    try:
        begin_write(conn)
        require_object(conn, args.object_id)
        conn.execute("DELETE FROM audit_log WHERE object_id=?", (args.object_id,))
        deleted = conn.execute(
            "DELETE FROM objects WHERE id=?", (args.object_id,)
        )
        if deleted.rowcount != 1:
            raise MemoryStoreError("Object disappeared before deletion completed.")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    print(f"Object {args.object_id} and all associated data permanently deleted.")
    return 0


def cmd_destroy(args):
    db_path, consent_path = get_db_paths(args.db_path)
    if not db_path.exists():
        print("No database found to destroy.")
        return 1

    if not args.force:
        print(f"This will PERMANENTLY DELETE the entire database: {db_path}")
        print("Type 'yes' to confirm:")

        response = input("> ").strip().lower()
        if response != 'yes':
            print("Destroy cancelled.")
            return 0

    db_path.unlink(missing_ok=True)
    if consent_path.exists():
        consent_path.unlink(missing_ok=True)

    # Also clean up WAL/SHM files
    for suffix in ('-wal', '-shm'):
        wal_path = db_path.with_name(db_path.name + suffix)
        wal_path.unlink(missing_ok=True)

    print(f"Database destroyed: {db_path}")
    return 0


def cmd_list(args):
    db_path, _ = get_db_paths(args.db_path)
    if not db_path.exists():
        print("No database found.")
        return 1

    conn = connect_database(db_path)
    conn.row_factory = sqlite3.Row
    objects = conn.execute("SELECT id, code_name, status, created_at FROM objects").fetchall()

    if not objects:
        print("No objects stored.")
    else:
        for obj in objects:
            print(f"  {obj['id'][:8]}...  [{obj['status']}]  {obj['code_name']}  ({obj['created_at'][:10]})")
    conn.close()
    return 0


def main():
    parser = argparse.ArgumentParser(
        description='read-between Structured Memory Store (Mode 2)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='Default is no persistence. User must explicitly init and consent.')
    sub = parser.add_subparsers(dest='command', required=True)

    # init
    p = sub.add_parser('init', help='Create database and consent file')
    p.add_argument('--db-path', required=True, help='Path to SQLite database file')

    # status
    p = sub.add_parser('status', help='Show all objects and record counts')
    p.add_argument('--db-path', required=True)

    # list
    p = sub.add_parser('list', help='List all objects')
    p.add_argument('--db-path', required=True)

    # add-object
    p = sub.add_parser('add-object', help='Create a new person object')
    p.add_argument('--db-path', required=True)
    p.add_argument('--code-name', required=True, help='Code name or nickname (NOT real name)')

    # add-event
    p = sub.add_parser('add-event', help='Record an event')
    p.add_argument('--db-path', required=True)
    p.add_argument('--object-id', required=True)
    p.add_argument('--event-type', default='other', choices=VALID_EVENT_TYPES)
    p.add_argument('--summary', required=True)
    p.add_argument('--source', required=True, choices=SOURCE_CATEGORIES)
    p.add_argument('--confidence', default='MEDIUM', choices=[c.lower() for c in VALID_CONFIDENCE] + [c for c in VALID_CONFIDENCE])

    # add-fact
    p = sub.add_parser('add-fact', help='Record a fact')
    p.add_argument('--db-path', required=True)
    p.add_argument('--object-id', required=True)
    p.add_argument('--fact', required=True)
    p.add_argument('--source-category', required=True, choices=SOURCE_CATEGORIES)

    # add-hypothesis
    p = sub.add_parser('add-hypothesis', help='Record a hypothesis (model inference)')
    p.add_argument('--db-path', required=True)
    p.add_argument('--object-id', required=True)
    p.add_argument('--hypothesis', required=True)
    p.add_argument('--confidence', default='LOW', choices=[c.lower() for c in VALID_CONFIDENCE] + [c for c in VALID_CONFIDENCE])
    p.add_argument('--basis', default='')
    p.add_argument('--falsification', default='')

    # query
    p = sub.add_parser('query', help='Query all records for an object (JSON output)')
    p.add_argument('--db-path', required=True)
    p.add_argument('--object-id', required=True)

    # pause / resume
    p = sub.add_parser('pause', help='Pause collection for an object')
    p.add_argument('--db-path', required=True)
    p.add_argument('--object-id', required=True)

    p = sub.add_parser('resume', help='Resume collection for an object')
    p.add_argument('--db-path', required=True)
    p.add_argument('--object-id', required=True)

    # undo-last
    p = sub.add_parser('undo-last', help='Undo last write for an object')
    p.add_argument('--db-path', required=True)
    p.add_argument('--object-id', required=True)

    # forget-object
    p = sub.add_parser('forget-object', help='Cascade delete all data for an object')
    p.add_argument('--db-path', required=True)
    p.add_argument('--object-id', required=True)

    # destroy
    p = sub.add_parser('destroy', help='Permanently delete entire database')
    p.add_argument('--db-path', required=True)
    p.add_argument('--force', action='store_true', help='Skip confirmation prompt')

    args = parser.parse_args()
    cmd_map = {
        'init': cmd_init,
        'status': cmd_status,
        'list': cmd_list,
        'add-object': cmd_add_object,
        'add-event': cmd_add_event,
        'add-fact': cmd_add_fact,
        'add-hypothesis': cmd_add_hypothesis,
        'query': cmd_query,
        'pause': cmd_pause,
        'resume': cmd_resume,
        'undo-last': cmd_undo_last,
        'forget-object': cmd_forget_object,
        'destroy': cmd_destroy,
    }

    try:
        return cmd_map[args.command](args)
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
