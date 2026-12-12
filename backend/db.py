"""SQLite setup: connection factory, schema, small helpers.

The DB file (claimdesk.db) lives next to this file and survives restarts.
WAL mode keeps the two Next.js apps polling without write-lock pain.
"""

import os
import sqlite3
from contextlib import contextmanager

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "claimdesk.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS policies (
    policy_no               TEXT PRIMARY KEY,
    holder_first_name       TEXT NOT NULL,
    city                    TEXT,
    make_model              TEXT,
    reg_no                  TEXT,
    first_registration_date TEXT,
    idv_inr                 INTEGER,
    start_date              TEXT,
    end_date                TEXT,
    zero_dep_addon          INTEGER,
    ncb_percent             INTEGER,
    base_od_premium_inr     INTEGER
);

CREATE TABLE IF NOT EXISTS garages (
    garage_id TEXT PRIMARY KEY,
    name      TEXT,
    city      TEXT,
    network   INTEGER
);

CREATE TABLE IF NOT EXISTS claims (
    claim_id              TEXT PRIMARY KEY,
    policy_no             TEXT REFERENCES policies(policy_no),
    claim_type            TEXT,
    incident_date         TEXT,
    reported_at           TEXT,
    garage_id             TEXT REFERENCES garages(garage_id),
    description          TEXT,
    declarations          TEXT,
    documents_submitted   TEXT,
    estimate              TEXT,
    status                TEXT,
    status_updated_at     TEXT,
    reminders_sent        INTEGER DEFAULT 0,
    last_reminder_at      TEXT,
    approved_amount_inr   INTEGER,
    flags                 TEXT DEFAULT '[]',
    missing_documents     TEXT DEFAULT '[]',
    estimated_payable_inr INTEGER DEFAULT 0,
    bookmarked            INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS claim_events (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id            TEXT REFERENCES claims(claim_id),
    type                TEXT NOT NULL,
    message             TEXT NOT NULL,
    actor               TEXT NOT NULL CHECK (actor IN ('customer','ops','system')),
    visible_to_customer INTEGER NOT NULL DEFAULT 1,
    timestamp           TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS notifications (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id  TEXT REFERENCES claims(claim_id),
    template  TEXT NOT NULL,
    audience  TEXT NOT NULL CHECK (audience IN ('customer','ops_lead')),
    message   TEXT NOT NULL,
    timestamp TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_claims_status ON claims(status);
CREATE INDEX IF NOT EXISTS idx_events_claim ON claim_events(claim_id);
"""


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def get_db():
    """Yield a connection; commit on success, always close."""
    conn = connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)
        conn.commit()


def row_to_dict(row) -> dict:
    return dict(row) if row is not None else None


def parse_json_cols(record: dict, *cols) -> dict:
    """SQLite stores JSON arrays as text; give API callers real lists."""
    import json

    for col in cols:
        value = record.get(col)
        if isinstance(value, (str, bytes)):
            try:
                record[col] = json.loads(value)
            except (ValueError, TypeError):
                record[col] = []
    return record
