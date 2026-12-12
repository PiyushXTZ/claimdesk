"""claim_events: the append-only audit trail.

This module is the ONLY place in the codebase allowed to write to
claim_events. There is deliberately no update or delete helper.
"""

from datetime import datetime


def append_event(conn, claim_id, type, message, actor, visible_to_customer=True, timestamp=None):
    if timestamp is None:
        timestamp = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    cur = conn.execute(
        "INSERT INTO claim_events (claim_id, type, message, actor, visible_to_customer, timestamp) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (claim_id, type, message, actor, 1 if visible_to_customer else 0, timestamp),
    )
    return cur.lastrowid


def record_notification(conn, claim_id, template, audience, message, timestamp=None):
    """B4 outbox: every notification we'd send gets a row here.
    audience: 'customer' or 'ops_lead' (SLA breaches go to the ops lead)."""
    if timestamp is None:
        timestamp = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    conn.execute(
        "INSERT INTO notifications (claim_id, template, audience, message, timestamp) "
        "VALUES (?, ?, ?, ?, ?)",
        (claim_id, template, audience, message, timestamp),
    )


def get_events(conn, claim_id, customer_view=False):
    if customer_view:
        rows = conn.execute(
            "SELECT * FROM claim_events WHERE claim_id = ? AND visible_to_customer = 1 "
            "ORDER BY timestamp ASC, id ASC",
            (claim_id,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM claim_events WHERE claim_id = ? ORDER BY timestamp ASC, id ASC",
            (claim_id,),
        ).fetchall()
    events = []
    for r in rows:
        e = dict(r)
        e["visible_to_customer"] = bool(e["visible_to_customer"])
        events.append(e)
    return events


def has_event_since(conn, claim_id, type, since_timestamp):
    """Used by the SLA job to avoid repeating SLA_BREACH on every run."""
    row = conn.execute(
        "SELECT COUNT(*) AS n FROM claim_events "
        "WHERE claim_id = ? AND type = ? AND timestamp >= ?",
        (claim_id, type, since_timestamp),
    ).fetchone()
    return row["n"] > 0
