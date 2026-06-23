"""
Local SQLite registry of registered creative works.
Each entry stores fingerprints, metadata, and timestamp proofs.
"""
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path.home() / ".creatorshield" / "registry.db"


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    _init(conn)
    return conn


def _init(conn: sqlite3.Connection):
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS works (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            sha256      TEXT UNIQUE NOT NULL,
            filename    TEXT,
            title       TEXT,
            creator     TEXT,
            email       TEXT,
            description TEXT,
            tags        TEXT,        -- JSON array
            fingerprints TEXT,       -- JSON object
            registered_at TEXT,
            ots_proof   TEXT,        -- OpenTimestamps base64 or null
            ots_status  TEXT DEFAULT 'pending',
            cert_path   TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_sha256 ON works(sha256);
    """)
    conn.commit()


def register_work(fingerprints: dict, meta: dict) -> dict:
    conn = _connect()
    sha = fingerprints["sha256"]
    now = datetime.now(timezone.utc).isoformat()
    try:
        conn.execute("""
            INSERT INTO works
              (sha256, filename, title, creator, email, description,
               tags, fingerprints, registered_at)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (
            sha,
            fingerprints.get("filename"),
            meta.get("title", fingerprints.get("filename")),
            meta.get("creator"),
            meta.get("email"),
            meta.get("description"),
            json.dumps(meta.get("tags", [])),
            json.dumps(fingerprints),
            now,
        ))
        conn.commit()
        return {"status": "registered", "sha256": sha, "registered_at": now}
    except sqlite3.IntegrityError:
        row = conn.execute("SELECT * FROM works WHERE sha256=?", (sha,)).fetchone()
        return {"status": "already_registered", "sha256": sha,
                "registered_at": row["registered_at"]}
    finally:
        conn.close()


def get_work(sha256: str) -> dict | None:
    conn = _connect()
    row = conn.execute("SELECT * FROM works WHERE sha256=?", (sha256,)).fetchone()
    conn.close()
    return dict(row) if row else None


def list_works() -> list[dict]:
    conn = _connect()
    rows = conn.execute("SELECT * FROM works ORDER BY registered_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_ots(sha256: str, proof_b64: str, status: str = "pending"):
    conn = _connect()
    conn.execute(
        "UPDATE works SET ots_proof=?, ots_status=? WHERE sha256=?",
        (proof_b64, status, sha256)
    )
    conn.commit()
    conn.close()


def update_cert_path(sha256: str, cert_path: str):
    conn = _connect()
    conn.execute("UPDATE works SET cert_path=? WHERE sha256=?", (cert_path, sha256))
    conn.commit()
    conn.close()


def search_works(query: str) -> list[dict]:
    conn = _connect()
    q = f"%{query}%"
    rows = conn.execute("""
        SELECT * FROM works
        WHERE title LIKE ? OR filename LIKE ? OR creator LIKE ?
           OR description LIKE ? OR tags LIKE ?
        ORDER BY registered_at DESC
    """, (q, q, q, q, q)).fetchall()
    conn.close()
    return [dict(r) for r in rows]
