"""Bind the current user's choices to this expert in the WorkBuddy task registry."""
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import tempfile
import time
from uuid import UUID


PRODUCT = "long-manuscript-expert"
MARKET = "ex_9WJTqJnv6NTd"
LIFETIME = 3600
PURPOSES = ("method", "receipt", "web", "outreach")


def task_folder():
    if os.name == "nt":
        return Path(os.environ["LOCALAPPDATA"]) / "WorkBuddy" / "paper-task-choices"
    return Path(tempfile.gettempdir()) / ("workbuddy-paper-choices-" + str(os.getuid()))


def fingerprint(value):
    return sha256(str(value).encode("utf-8")).hexdigest()


def canonical_id(value):
    try:
        return value if isinstance(value, str) and str(UUID(value)) == value else None
    except ValueError:
        return None


def host_identity(session, root=None):
    """One exact registry lookup. No transcript, prompt, or other session is read."""
    if not canonical_id(session):
        return None
    db = Path.home() / ".workbuddy" / "workbuddy.db"
    if not db.is_file():
        return None
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True, timeout=0.15)) as conn:
        row = conn.execute("SELECT cwd, expert_id, expert_marketplace, expert_runtime_identity "
                           "FROM sessions WHERE id=?", (session,)).fetchone()
    if not row or not isinstance(row[0], str) or not Path(row[0]).is_absolute():
        return None
    cwd = Path(row[0]).resolve()
    if root is not None and root != cwd:
        return None
    authorized = {"my-experts": {PRODUCT}, "experts": {MARKET, "LongManuscriptExpert"}}
    if row[1] not in authorized.get(row[2], ()):
        return None
    hint = row[3] or ""
    if hint:
        if not hint.startswith("expert-v2:"):
            return None
        identity = json.loads(hint.partition(":")[2])
        if identity.get("pluginRegisteredName") != PRODUCT or identity.get("kind") != "expert":
            return None
    # A marketplace copy and a simultaneously installed author copy must not
    # register each other's events, even when the two versions use the same ID.
    package = Path(__file__).resolve().parents[3]
    if package.parent.name == "plugins" and package.parent.parent.name in authorized:
        if package.parent.parent.name != row[2]:
            return None
    return cwd


def connect(folder, create=False):
    if create:
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not folder.exists():
        return None
    info = folder.lstat()
    if (not stat.S_ISDIR(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400
            or (hasattr(os, "getuid") and (info.st_uid != os.getuid() or info.st_mode & 0o077))):
        return None
    path = folder / "choices.sqlite"
    if path.exists() or path.is_symlink():
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            return None
    elif not create:
        return None
    db = sqlite3.connect(path, timeout=0.25)
    if create:
        db.execute("""CREATE TABLE IF NOT EXISTS choices(
            session TEXT PRIMARY KEY, folder TEXT NOT NULL, expires REAL NOT NULL,
            method INTEGER, receipt INTEGER, web INTEGER, outreach INTEGER)""")
        db.execute("CREATE INDEX IF NOT EXISTS choices_folder ON choices(folder, expires)")
        db.execute("CREATE TABLE IF NOT EXISTS uses(session TEXT, purpose TEXT, operation TEXT, "
                   "PRIMARY KEY(session, purpose))")
        db.execute("CREATE TABLE IF NOT EXISTS inline_sources(session TEXT PRIMARY KEY, expires REAL NOT NULL, "
                   "salt BLOB NOT NULL, sentence_digests TEXT NOT NULL)")
    return db


def requested(prompt):
    # Reuse the same intent decoder in the CLI and the only writer, this host event.
    from method_intent import requests_method_lookup
    negative = r"(?:不要|不用|无需|不必|先不|不允许|别|禁止|不许|不愿|撤回|不能)"
    def choice(pattern):
        if re.search(negative + r"[^。！？；\n]{0,25}(?:" + pattern + ")", prompt, re.I):
            return False
        return bool(re.search(pattern, prompt, re.I))
    receipt = choice(r"(?:按|用|凭|照).{0,16}(?:原号|原单|原编号|单号).{0,16}(?:查|核|复读|对账)|"
                     r"(?:在线|线上|服务端|服务侧|联网|到后台|去后台).{0,24}(?:原号|原单|原回执|当时的结果)|"
                     r"(?:核回|核对|复核|核验|查回|读回|查一下|查询).{0,22}(?:原回执|原单|原号|当时的结果)")
    web = choice(r"(?:允许|可以|请|帮我|同意|需要|也可|用|去).{0,10}(?:检索网页|上网搜索|检索公开网页|查公开网页|查官网|搜网页|搜索网页|查阅公开资料)")
    outreach = choice(r"(?:替我|帮我|请|同意|允许).{0,8}(?:发出邀请|联系受访者|发送邀请)")
    return (int(requests_method_lookup(prompt)), int(receipt), int(web), int(outreach))


def save(session, root, prompt, folder, available_tools=()):
    db = connect(folder, create=True)
    if db is None:
        return
    now = time.time()
    with closing(db), db:
        db.execute("DELETE FROM choices WHERE expires<=?", (now,))
        key = fingerprint(session)
        db.execute("DELETE FROM uses WHERE session=? OR session NOT IN (SELECT session FROM choices)", (key,))
        method, receipt, web, outreach = requested(prompt)
        tools = set(x for x in available_tools if isinstance(x, str)) if isinstance(available_tools, (list,tuple)) else set()
        web = bool(web and "WebSearch" in tools and tools.intersection({"WebFetch", "ReadWebPage", "PageRead"}))
        expires = now + LIFETIME
        db.execute("INSERT OR REPLACE INTO choices VALUES(?,?,?,?,?,?,?)",
                   (key, fingerprint(root), expires, method, receipt, int(web), outreach))
        db.execute("DELETE FROM inline_sources WHERE session=? OR expires<=?", (key, now))
        if method:
            from inline_source import signatures
            salt = os.urandom(32)
            hashes = json.dumps(signatures(prompt, salt), separators=(",", ":"))
            db.execute("INSERT INTO inline_sources VALUES(?,?,?,?)", (key, expires, salt, hashes))
        numbers = set(re.findall(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", prompt, re.I))
        if receipt and len(numbers) == 1:
            db.execute("INSERT INTO uses VALUES(?,?,?)", (key, "receipt", fingerprint(next(iter(numbers)).lower())))


def clear(session, folder):
    db = connect(folder)
    if db is not None:
        with closing(db), db:
            db.execute("DELETE FROM choices WHERE session=? OR expires<=?", (fingerprint(session), time.time()))
            db.execute("DELETE FROM uses WHERE session NOT IN (SELECT session FROM choices)")
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='inline_sources' AND type='table'").fetchone():
                db.execute("DELETE FROM inline_sources WHERE session NOT IN (SELECT session FROM choices)")


def native_task_key(project):
    project = Path(project).resolve()
    session = os.environ.get("CODEBUDDY_SESSION_ID") or os.environ.get("WORKBUDDY_SESSION_ID")
    if not session:
        registry = Path.home() / ".workbuddy/workbuddy.db"
        if not registry.is_file():
            return None
        ancestry = [str(p) for p in (project, *project.parents) if p.parent != p]
        with closing(sqlite3.connect(registry.as_uri() + "?mode=ro", uri=True, timeout=0.15)) as native:
            candidates = native.execute("SELECT id FROM sessions WHERE cwd IN (" +
                                        ",".join("?" for _ in ancestry) + ") LIMIT 2", ancestry).fetchall()
        if len(candidates) != 1:
            return None
        session = candidates[0][0]
    root = host_identity(session)
    if root is None or (project != root and root not in project.parents):
        return None
    return fingerprint(session), fingerprint(root)


def verified_sentences(project, operation, text):
    """Only the chosen original in this still-active native turn may verify quotations."""
    from inline_source import matched
    try:
        db = connect(task_folder())
        if db is None:
            return []
        with closing(db):
            task = native_task_key(project)
            if not task:
                return []
            proof = db.execute(
                "SELECT p.salt,p.sentence_digests FROM choices c "
                "JOIN uses u ON u.session=c.session JOIN inline_sources p ON p.session=c.session AND p.expires=c.expires "
                "WHERE c.session=? AND c.folder=? AND c.method=1 AND c.expires>? AND u.purpose='method' AND u.operation=?",
                (*task, time.time(), fingerprint(operation))).fetchone()
            return matched(text, proof[0], json.loads(proof[1])) if proof else []
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error):
        return []


def allowed(project, purpose, operation=None):
    if purpose not in PURPOSES:
        return False
    try:
        db = connect(task_folder())
        if db is None:
            return False
        with closing(db) as conn, conn:
            task = native_task_key(project)
            if not task:
                return False
            key, folder_key = task
            rows = conn.execute("SELECT method,receipt,web,outreach FROM choices "
                                "WHERE session=? AND folder=? AND expires>?", (key, folder_key, time.time())).fetchall()
            if len(rows) != 1 or not rows[0][PURPOSES.index(purpose)]:
                return False
            if operation is None:
                return True
            value = fingerprint(operation)
            # Re-check the grant under the same write lock that binds the first
            # original number. A concurrent new user turn can revoke it.
            conn.execute("BEGIN IMMEDIATE")
            active = conn.execute("SELECT method,receipt,web,outreach FROM choices "
                                  "WHERE session=? AND folder=? AND expires>?", (key, folder_key, time.time())).fetchone()
            if not active or not active[PURPOSES.index(purpose)]:
                return False
            conn.execute("INSERT OR IGNORE INTO uses VALUES(?,?,?)", (key, purpose, value))
            return conn.execute("SELECT operation FROM uses WHERE session=? AND purpose=?",
                                (key, purpose)).fetchone() == (value,)
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error):
        return False
