"""SQLite persistence for typist accounts, private/public custom templates, and usage credits."""
from contextlib import contextmanager
import hashlib
import hmac
import json
from pathlib import Path
import re
import secrets
import sqlite3
import time

USERNAME_RE = re.compile(r"^[a-z0-9_.-]{3,30}$")
TEMPLATE_ID_RE = re.compile(r"^custom_[a-zA-Z0-9_-]{4,50}$")
ALLOWED_VISIBILITY = {"private", "public"}
SESSION_TTL_SECONDS = 14 * 24 * 3600
CREDITS_PER_PUBLIC_USE = 1


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, salt_hex, hash_hex = stored.split("$", 2)
        if algo != "scrypt":
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
    except ValueError:
        return False
    actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
    return hmac.compare_digest(actual, expected)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@contextmanager
def connect(db_path: str):
    if db_path != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=10.0, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    try:
        yield conn
    finally:
        conn.close()


def init_db(db_path: str) -> None:
    with connect(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS typists (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                shop_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                credits INTEGER NOT NULL DEFAULT 0,
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                typist_id INTEGER NOT NULL REFERENCES typists(id) ON DELETE CASCADE,
                expires_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS custom_templates (
                id TEXT PRIMARY KEY,
                owner_id INTEGER NOT NULL REFERENCES typists(id) ON DELETE CASCADE,
                language TEXT NOT NULL,
                name TEXT NOT NULL,
                visibility TEXT NOT NULL CHECK (visibility IN ('private', 'public')),
                structure_json TEXT NOT NULL,
                uses_count INTEGER NOT NULL DEFAULT 0,
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_custom_templates_lang_vis
                ON custom_templates(language, visibility);

            CREATE INDEX IF NOT EXISTS idx_custom_templates_owner
                ON custom_templates(owner_id);

            CREATE TABLE IF NOT EXISTS credit_events (
                template_id TEXT NOT NULL REFERENCES custom_templates(id) ON DELETE CASCADE,
                typist_id INTEGER NOT NULL REFERENCES typists(id) ON DELETE CASCADE,
                client_doc_id TEXT NOT NULL,
                credits_delta INTEGER NOT NULL,
                created_at INTEGER NOT NULL,
                PRIMARY KEY (template_id, client_doc_id)
            );

            CREATE TABLE IF NOT EXISTS builtin_uses (
                template_id TEXT PRIMARY KEY,
                uses_count INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS builtin_use_events (
                template_id TEXT NOT NULL,
                client_doc_id TEXT NOT NULL,
                created_at INTEGER NOT NULL,
                PRIMARY KEY (template_id, client_doc_id)
            );
            """
        )


def _typist_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "username": row["username"],
        "shop_name": row["shop_name"],
        "credits": row["credits"],
    }


def register_typist(db_path: str, username: str, shop_name: str, password: str) -> dict:
    clean_user = username.strip().lower()
    clean_shop = " ".join(shop_name.split())
    if not USERNAME_RE.match(clean_user):
        raise ValueError("invalid_username")
    if not (2 <= len(clean_shop) <= 60):
        raise ValueError("invalid_shop_name")
    if not (6 <= len(password) <= 128):
        raise ValueError("invalid_password")

    now = int(time.time())
    pw_hash = hash_password(password)
    with connect(db_path) as conn:
        try:
            cur = conn.execute(
                """
                INSERT INTO typists (username, shop_name, password_hash, credits, created_at)
                VALUES (?, ?, ?, 0, ?)
                """,
                (clean_user, clean_shop, pw_hash, now),
            )
        except sqlite3.IntegrityError as error:
            raise ValueError("username_taken") from error
        row = conn.execute(
            "SELECT id, username, shop_name, credits FROM typists WHERE id = ?",
            (cur.lastrowid,),
        ).fetchone()
    return _typist_dict(row)


def authenticate_typist(db_path: str, username: str, password: str) -> dict | None:
    clean_user = username.strip().lower()
    if not clean_user or not password:
        return None
    with connect(db_path) as conn:
        row = conn.execute(
            "SELECT id, username, shop_name, password_hash, credits FROM typists WHERE username = ?",
            (clean_user,),
        ).fetchone()
    if not row or not verify_password(password, row["password_hash"]):
        return None
    return _typist_dict(row)


def create_session(db_path: str, typist_id: int) -> str:
    raw = secrets.token_urlsafe(32)
    expires_at = int(time.time()) + SESSION_TTL_SECONDS
    with connect(db_path) as conn:
        conn.execute(
            "INSERT INTO sessions (token_hash, typist_id, expires_at) VALUES (?, ?, ?)",
            (_hash_token(raw), typist_id, expires_at),
        )
    return raw


def get_typist_by_session(db_path: str, token: str | None) -> dict | None:
    if not token:
        return None
    now = int(time.time())
    with connect(db_path) as conn:
        row = conn.execute(
            """
            SELECT t.id, t.username, t.shop_name, t.credits
            FROM sessions s
            JOIN typists t ON t.id = s.typist_id
            WHERE s.token_hash = ? AND s.expires_at > ?
            """,
            (_hash_token(token), now),
        ).fetchone()
    return _typist_dict(row) if row else None


def delete_session(db_path: str, token: str | None) -> None:
    if not token:
        return
    with connect(db_path) as conn:
        conn.execute("DELETE FROM sessions WHERE token_hash = ?", (_hash_token(token),))


def _template_row_to_dict(row: sqlite3.Row, viewer_id: int | None) -> dict:
    structure = json.loads(row["structure_json"])
    structure.update(
        {
            "id": row["id"],
            "language": row["language"],
            "name": row["name"],
            "visibility": row["visibility"],
            "uses_count": row["uses_count"],
            "shop_name": row["shop_name"],
            "author_username": row["author_username"],
            "is_owner": viewer_id is not None and viewer_id == row["owner_id"],
            "source": "db",
        }
    )
    return structure


def save_template(
    db_path: str,
    owner_id: int,
    template: dict,
    visibility: str = "private",
) -> dict:
    if visibility not in ALLOWED_VISIBILITY:
        raise ValueError("invalid_visibility")
    tpl_id = str(template.get("id", "")).strip()
    if not TEMPLATE_ID_RE.match(tpl_id):
        tpl_id = f"custom_{secrets.token_hex(6)}"
    clean = dict(template)
    clean["id"] = tpl_id
    language = str(clean.get("language", "")).strip()
    name = str(clean.get("name", "")).strip()
    now = int(time.time())
    payload = json.dumps(clean, ensure_ascii=False)

    with connect(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        existing = conn.execute(
            "SELECT owner_id FROM custom_templates WHERE id = ?",
            (tpl_id,),
        ).fetchone()
        if existing and existing["owner_id"] != owner_id:
            conn.execute("ROLLBACK")
            raise PermissionError("not_owner")
        if existing:
            conn.execute(
                """
                UPDATE custom_templates
                SET language = ?, name = ?, visibility = ?, structure_json = ?, updated_at = ?
                WHERE id = ? AND owner_id = ?
                """,
                (language, name, visibility, payload, now, tpl_id, owner_id),
            )
        else:
            conn.execute(
                """
                INSERT INTO custom_templates
                    (id, owner_id, language, name, visibility, structure_json, uses_count, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (tpl_id, owner_id, language, name, visibility, payload, now, now),
            )
        conn.execute("COMMIT")
        row = conn.execute(
            """
            SELECT ct.*, t.shop_name, t.username AS author_username
            FROM custom_templates ct
            JOIN typists t ON t.id = ct.owner_id
            WHERE ct.id = ?
            """,
            (tpl_id,),
        ).fetchone()
    return _template_row_to_dict(row, owner_id)


def list_visible_templates(db_path: str, language: str, viewer_id: int | None) -> list[dict]:
    with connect(db_path) as conn:
        if viewer_id is None:
            rows = conn.execute(
                """
                SELECT ct.*, t.shop_name, t.username AS author_username
                FROM custom_templates ct
                JOIN typists t ON t.id = ct.owner_id
                WHERE ct.language = ? AND ct.visibility = 'public'
                ORDER BY ct.uses_count DESC, ct.updated_at DESC
                """,
                (language,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT ct.*, t.shop_name, t.username AS author_username
                FROM custom_templates ct
                JOIN typists t ON t.id = ct.owner_id
                WHERE ct.language = ? AND (ct.visibility = 'public' OR ct.owner_id = ?)
                ORDER BY (ct.owner_id = ?) DESC, ct.uses_count DESC, ct.updated_at DESC
                """,
                (language, viewer_id, viewer_id),
            ).fetchall()
    return [_template_row_to_dict(row, viewer_id) for row in rows]


def list_owner_templates(db_path: str, owner_id: int) -> list[dict]:
    with connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT ct.*, t.shop_name, t.username AS author_username
            FROM custom_templates ct
            JOIN typists t ON t.id = ct.owner_id
            WHERE ct.owner_id = ?
            ORDER BY ct.updated_at DESC
            """,
            (owner_id,),
        ).fetchall()
    return [_template_row_to_dict(row, owner_id) for row in rows]


def get_template_for_viewer(db_path: str, template_id: str, viewer_id: int | None) -> dict | None:
    with connect(db_path) as conn:
        row = conn.execute(
            """
            SELECT ct.*, t.shop_name, t.username AS author_username
            FROM custom_templates ct
            JOIN typists t ON t.id = ct.owner_id
            WHERE ct.id = ?
            """,
            (template_id,),
        ).fetchone()
    if not row:
        return None
    if row["visibility"] == "private" and row["owner_id"] != viewer_id:
        return None
    return _template_row_to_dict(row, viewer_id)


def update_template_visibility(
    db_path: str, template_id: str, owner_id: int, visibility: str
) -> dict | None:
    if visibility not in ALLOWED_VISIBILITY:
        raise ValueError("invalid_visibility")
    now = int(time.time())
    with connect(db_path) as conn:
        existing = conn.execute(
            "SELECT owner_id FROM custom_templates WHERE id = ?", (template_id,)
        ).fetchone()
        if not existing:
            return None
        if existing["owner_id"] != owner_id:
            raise PermissionError("not_owner")
        conn.execute(
            "UPDATE custom_templates SET visibility = ?, updated_at = ? WHERE id = ? AND owner_id = ?",
            (visibility, now, template_id, owner_id),
        )
        row = conn.execute(
            """
            SELECT ct.*, t.shop_name, t.username AS author_username
            FROM custom_templates ct
            JOIN typists t ON t.id = ct.owner_id
            WHERE ct.id = ?
            """,
            (template_id,),
        ).fetchone()
    return _template_row_to_dict(row, owner_id)


def delete_owned_template(db_path: str, template_id: str, owner_id: int) -> bool:
    with connect(db_path) as conn:
        existing = conn.execute(
            "SELECT owner_id FROM custom_templates WHERE id = ?", (template_id,)
        ).fetchone()
        if not existing:
            return False
        if existing["owner_id"] != owner_id:
            raise PermissionError("not_owner")
        conn.execute(
            "DELETE FROM custom_templates WHERE id = ? AND owner_id = ?",
            (template_id, owner_id),
        )
    return True


def record_public_usage(
    db_path: str,
    template_id: str,
    client_doc_id: str,
    viewer_id: int | None = None,
) -> dict:
    clean_doc_id = str(client_doc_id or "").strip()[:80]
    if not clean_doc_id:
        return {"awarded": 0, "uses_count": 0, "reason": "missing_doc_id"}
    now = int(time.time())
    with connect(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT owner_id, visibility, uses_count FROM custom_templates WHERE id = ?",
            (template_id,),
        ).fetchone()
        if not row:
            conn.execute("ROLLBACK")
            return {"awarded": 0, "uses_count": 0, "reason": "not_found"}
        if row["visibility"] != "public":
            conn.execute("ROLLBACK")
            return {"awarded": 0, "uses_count": row["uses_count"], "reason": "private"}
        if viewer_id is not None and viewer_id == row["owner_id"]:
            conn.execute("ROLLBACK")
            return {"awarded": 0, "uses_count": row["uses_count"], "reason": "self_use"}

        cur = conn.execute(
            """
            INSERT OR IGNORE INTO credit_events
                (template_id, typist_id, client_doc_id, credits_delta, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (template_id, row["owner_id"], clean_doc_id, CREDITS_PER_PUBLIC_USE, now),
        )
        if cur.rowcount == 0:
            conn.execute("ROLLBACK")
            return {"awarded": 0, "uses_count": row["uses_count"], "reason": "already_counted"}

        conn.execute(
            "UPDATE custom_templates SET uses_count = uses_count + 1 WHERE id = ?",
            (template_id,),
        )
        conn.execute(
            "UPDATE typists SET credits = credits + ? WHERE id = ?",
            (CREDITS_PER_PUBLIC_USE, row["owner_id"]),
        )
        new_uses = conn.execute(
            "SELECT uses_count FROM custom_templates WHERE id = ?",
            (template_id,),
        ).fetchone()["uses_count"]
        conn.execute("COMMIT")
    return {"awarded": CREDITS_PER_PUBLIC_USE, "uses_count": new_uses}


def record_builtin_usage(db_path: str, template_id: str, client_doc_id: str) -> dict:
    clean_doc_id = str(client_doc_id or "").strip()[:80]
    if not clean_doc_id:
        return {"uses_count": 0}
    now = int(time.time())
    with connect(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO builtin_use_events (template_id, client_doc_id, created_at)
            VALUES (?, ?, ?)
            """,
            (template_id, clean_doc_id, now),
        )
        if cur.rowcount == 1:
            conn.execute(
                """
                INSERT INTO builtin_uses (template_id, uses_count) VALUES (?, 1)
                ON CONFLICT(template_id) DO UPDATE SET uses_count = uses_count + 1
                """,
                (template_id,),
            )
        row = conn.execute(
            "SELECT uses_count FROM builtin_uses WHERE template_id = ?",
            (template_id,),
        ).fetchone()
        conn.execute("COMMIT")
    return {"uses_count": row["uses_count"] if row else 0}


def list_builtin_uses(db_path: str) -> dict[str, int]:
    with connect(db_path) as conn:
        rows = conn.execute("SELECT template_id, uses_count FROM builtin_uses").fetchall()
    return {row["template_id"]: row["uses_count"] for row in rows}
