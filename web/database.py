"""SQLite database for job tracking and log persistence."""

import sqlite3
import json
from datetime import datetime, timezone
from pathlib import Path
from contextlib import contextmanager

from web.config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'queued',
    params      TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    started_at  TEXT,
    finished_at TEXT,
    exit_code   INTEGER,
    container_id TEXT,
    output_dir  TEXT
);

CREATE TABLE IF NOT EXISTS job_logs (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id  TEXT NOT NULL REFERENCES jobs(id),
    ts      TEXT NOT NULL,
    line    TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_job_logs_job_id ON job_logs(job_id);
CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);

CREATE TABLE IF NOT EXISTS presets (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    params      TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
"""


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_db() as db:
        db.executescript(SCHEMA)
        # Reset any jobs stuck in "running" from a previous crash
        db.execute(
            "UPDATE jobs SET status = 'failed' WHERE status = 'running'"
        )


@contextmanager
def get_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def now_iso():
    return datetime.now(timezone.utc).isoformat()


# ── Job CRUD ──────────────────────────────────────────────────────────────────

def create_job(job_id: str, name: str, params: dict) -> dict:
    with get_db() as db:
        db.execute(
            "INSERT INTO jobs (id, name, status, params, created_at) VALUES (?, ?, 'queued', ?, ?)",
            (job_id, name, json.dumps(params), now_iso()),
        )
    return get_job(job_id)


def get_job(job_id: str) -> dict | None:
    with get_db() as db:
        row = db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if row:
            d = dict(row)
            d["params"] = json.loads(d["params"])
            return d
    return None


def list_jobs(status: str | None = None, limit: int = 50) -> list[dict]:
    with get_db() as db:
        if status:
            rows = db.execute(
                "SELECT * FROM jobs WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                (status, limit),
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        result = []
        for row in rows:
            d = dict(row)
            d["params"] = json.loads(d["params"])
            result.append(d)
        return result


def update_job(job_id: str, **kwargs):
    with get_db() as db:
        sets = ", ".join(f"{k} = ?" for k in kwargs)
        vals = list(kwargs.values()) + [job_id]
        db.execute(f"UPDATE jobs SET {sets} WHERE id = ?", vals)


def delete_job(job_id: str):
    with get_db() as db:
        db.execute("DELETE FROM job_logs WHERE job_id = ?", (job_id,))
        db.execute("DELETE FROM jobs WHERE id = ?", (job_id,))


# ── Log lines ─────────────────────────────────────────────────────────────────

def append_log(job_id: str, line: str):
    with get_db() as db:
        db.execute(
            "INSERT INTO job_logs (job_id, ts, line) VALUES (?, ?, ?)",
            (job_id, now_iso(), line),
        )


def get_logs(job_id: str, after_id: int = 0, limit: int = 500) -> list[dict]:
    with get_db() as db:
        rows = db.execute(
            "SELECT id, ts, line FROM job_logs WHERE job_id = ? AND id > ? ORDER BY id LIMIT ?",
            (job_id, after_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]


# ── Presets ───────────────────────────────────────────────────────────────────

def save_preset(preset_id: str, name: str, params: dict):
    with get_db() as db:
        db.execute(
            "INSERT OR REPLACE INTO presets (id, name, params, created_at) VALUES (?, ?, ?, ?)",
            (preset_id, name, json.dumps(params), now_iso()),
        )


def list_presets() -> list[dict]:
    with get_db() as db:
        rows = db.execute("SELECT * FROM presets ORDER BY name").fetchall()
        return [dict(r) | {"params": json.loads(r["params"])} for r in rows]


def delete_preset(preset_id: str):
    with get_db() as db:
        db.execute("DELETE FROM presets WHERE id = ?", (preset_id,))
