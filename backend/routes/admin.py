"""Admin endpoints: reset (contract), SLA job (B5), notification outbox view."""

from fastapi import APIRouter, Depends, HTTPException

import seed
from auth import require_ops
from db import get_db
from schemas import RunSlaIn
from sla import run_sla_now

router = APIRouter()


@router.post("/api/admin/reset")
def reset():
    with get_db() as conn:
        return seed.load_seed(conn)


@router.post("/api/admin/run-sla")
def run_sla(body: RunSlaIn):
    """'now' is required — this endpoint never falls back to the real clock."""
    now = body.now
    if not now:
        raise HTTPException(status_code=400, detail="'now' is required, e.g. {\"now\": \"2026-12-12T18:00:00\"}")
    with get_db() as conn:
        actions = run_sla_now(conn, now)
    return {"actions": actions, "now": now}


@router.get("/api/admin/notifications")
def list_notifications(audience: str = None, user=Depends(require_ops)):
    """Ops view of the B4 outbox. Filter: ?audience=customer|ops_lead."""
    sql = "SELECT * FROM notifications"
    params = []
    if audience in ("customer", "ops_lead"):
        sql += " WHERE audience = ?"
        params.append(audience)
    sql += " ORDER BY id DESC"
    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
    return {"notifications": [dict(r) for r in rows]}
