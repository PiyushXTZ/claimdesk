"""B5 SLA rules — shared by POST /api/admin/run-sla and the background
scheduler. Deterministic: 'now' is ALWAYS passed in, never the real clock.

  S1 reminder   : DOCS_PENDING, < 3 reminders, >= 72h since last one
  S2 auto-close : DOCS_PENDING, 3 reminders sent, >= 15 days in status
  S3 breach     : MANUAL_REVIEW/SENIOR_REVIEW, > 48h in status (ops lead)
"""

from datetime import datetime, timedelta

from config import AUTO_CLOSE_DAYS, REMINDER_GAP_HOURS, REMINDER_MAX, SLA_BREACH_HOURS
from db import parse_json_cols
from events import append_event, has_event_since, record_notification


def run_sla_now(conn, now: str):
    now_dt = datetime.fromisoformat(now)
    actions = []

    rows = conn.execute("SELECT * FROM claims ORDER BY claim_id").fetchall()
    for row in rows:
        claim = parse_json_cols(dict(row), "flags", "missing_documents")
        claim_id = claim["claim_id"]

        if claim["status"] == "DOCS_PENDING":
            updated = datetime.fromisoformat(claim["status_updated_at"])
            sent = claim["reminders_sent"] or 0

            if sent >= REMINDER_MAX:
                # S2
                if now_dt - updated >= timedelta(days=AUTO_CLOSE_DAYS):
                    conn.execute(
                        "UPDATE claims SET status = 'AUTO_CLOSED', status_updated_at = ? WHERE claim_id = ?",
                        (now, claim_id),
                    )
                    msg = "Claim auto-closed \u2014 required documents weren't received in time."
                    append_event(conn, claim_id, "AUTO_CLOSED", msg, "system", True, now)
                    record_notification(conn, claim_id, "AUTO_CLOSED", "customer", msg, now)
                    actions.append({"claim_id": claim_id, "action": "AUTO_CLOSED"})
            else:
                # S1
                reference = claim["last_reminder_at"] or claim["status_updated_at"]
                if now_dt - datetime.fromisoformat(reference) >= timedelta(hours=REMINDER_GAP_HOURS):
                    missing = ", ".join(claim["missing_documents"]) or "required documents"
                    msg = f"Reminder {sent + 1}: we're still waiting for your documents ({missing})."
                    conn.execute(
                        "UPDATE claims SET reminders_sent = ?, last_reminder_at = ? WHERE claim_id = ?",
                        (sent + 1, now, claim_id),
                    )
                    append_event(conn, claim_id, "REMINDER", msg, "system", True, now)
                    record_notification(conn, claim_id, "REMINDER", "customer", msg, now)
                    actions.append({"claim_id": claim_id, "action": "REMINDER_SENT"})

        elif claim["status"] in ("MANUAL_REVIEW", "SENIOR_REVIEW"):
            # S3
            updated = datetime.fromisoformat(claim["status_updated_at"])
            if now_dt - updated > timedelta(hours=SLA_BREACH_HOURS):
                if not has_event_since(conn, claim_id, "SLA_BREACH", claim["status_updated_at"]):
                    msg = f"SLA breach: claim has been in {claim['status']} for over {SLA_BREACH_HOURS} hours."
                    append_event(conn, claim_id, "SLA_BREACH", msg, "system", False, now)
                    record_notification(conn, claim_id, "SLA_BREACH", "ops_lead", msg, now)
                    actions.append({"claim_id": claim_id, "action": "SLA_BREACH"})

    return actions
