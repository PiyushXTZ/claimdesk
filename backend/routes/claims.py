"""Claims endpoints: the heart of the API.

POST   /api/claims                    create + triage (Level-2 contract response)
GET    /api/claims                    list with filters (ops queue)
GET    /api/claims/{id}               full detail: claim + policy + garage + events
GET    /api/claims/{id}/events        timeline (?visible=customer filters)
PATCH  /api/claims/{id}/status        validated ops transition (+reason, +amount)
POST   /api/claims/{id}/notes          ops note (visibility flag)
POST   /api/claims/{id}/bookmark      ops bookmark toggle
POST   /api/claims/{id}/documents     attach docs -> triage re-runs automatically
POST   /api/claims/{id}/confirm       customer confirms past the NCB advisory
"""

import json
import re
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException

import db
from auth import require_ops
from config import STATUSES, TRANSITIONS
from db import get_db, parse_json_cols
from engine.triage import evaluate
from events import append_event, get_events, record_notification
from priority import compute_priority
from routes.meta import _policy_payload
from schemas import ClaimIn, DocumentsIn, NoteIn, StatusIn

router = APIRouter()


# ---------------------------------------------------------------- helpers --

def _now():
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def _fetch_claim(conn, claim_id):
    row = conn.execute("SELECT * FROM claims WHERE claim_id = ?", (claim_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Claim not found")
    return parse_json_cols(dict(row), "declarations", "documents_submitted",
                           "estimate", "flags", "missing_documents")


def _fetch_policy(conn, policy_no):
    row = conn.execute("SELECT * FROM policies WHERE policy_no = ?", (policy_no,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Policy {policy_no} not found")
    return dict(row)  # flat columns


def _fetch_garage(conn, garage_id):
    row = conn.execute("SELECT * FROM garages WHERE garage_id = ?", (garage_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Garage {garage_id} not found")
    g = dict(row)
    g["network"] = bool(g["network"])
    return g


def _next_claim_id(conn):
    rows = conn.execute("SELECT claim_id FROM claims").fetchall()
    highest = 0
    for r in rows:
        m = re.match(r"^CL-(\d+)$", r["claim_id"])
        if m:
            highest = max(highest, int(m.group(1)))
    return f"CL-{highest + 1:04d}"


def _other_claims(conn, policy_no, exclude_claim_id=None):
    rows = conn.execute(
        "SELECT * FROM claims WHERE policy_no = ?", (policy_no,)
    ).fetchall()
    others = []
    for r in rows:
        if exclude_claim_id and r["claim_id"] == exclude_claim_id:
            continue
        c = dict(r)
        others.append(parse_json_cols(c, "declarations", "documents_submitted",
                                      "estimate", "flags", "missing_documents"))
    return others


def _run_triage(conn, claim_dict, policy_row, garage, exclude_claim_id):
    verdict = evaluate(claim_dict, dict(policy_row), garage,
                       _other_claims(conn, claim_dict["policy_no"], exclude_claim_id))
    return verdict


def _status_event_message(status, verdict, approved_amount=None):
    if status == "REJECT_RECOMMENDED":
        return "System recommends rejection \u2014 pending human confirmation. Flags: " + ", ".join(verdict["flags"])
    if status == "DOCS_PENDING":
        missing = ", ".join(verdict["missing_documents"]) or "required documents"
        return f"We're waiting for documents: {missing}."
    if status == "SENIOR_REVIEW":
        return "Your claim needs senior review \u2014 it's complex or high-value."
    if status == "MANUAL_REVIEW":
        return "Your claim is in manual review with our claims team."
    if status == "CUSTOMER_CONFIRMATION_PENDING":
        return (f"Confirm how you'd like to proceed \u2014 claiming may reset your NCB "
                f"(\u20b9{verdict['ncb_at_stake_inr']:,} at stake).")
    if status == "FAST_TRACK_APPROVED":
        return f"Fast-track approved \u2014 \u20b9{verdict['estimated_payable_inr']:,} on its way."
    return f"Status: {status}."


def _write_triage_events(conn, claim_id, verdict, timestamp, include_ack):
    """Notification + status events straight from the B4 template table."""
    notifications = verdict["notifications"]
    messages = {
        "ACK": f"We've received your claim (ref {claim_id}). Our team is on it.",
        "DOCS_MISSING": "We need a few documents before we can proceed: "
                        + ", ".join(verdict["missing_documents"]) + ".",
        "APPROVED": f"Good news \u2014 your claim is fast-track approved for "
                    f"\u20b9{verdict['estimated_payable_inr']:,}.",
        "NCB_ADVISORY": (f"Heads-up: estimated payout is \u20b9{verdict['estimated_payable_inr']:,}, "
                         f"less than your NCB at stake (\u20b9{verdict['ncb_at_stake_inr']:,}). "
                         f"Confirm if you'd like to proceed."),
    }
    for template in notifications:
        if template == "ACK" and not include_ack:
            continue
        append_event(conn, claim_id, template, messages[template], "system", True, timestamp)
        record_notification(conn, claim_id, template, "customer", messages[template], timestamp)

    status = verdict["status"]
    visible = status != "REJECT_RECOMMENDED"
    append_event(conn, claim_id, "STATUS_CHANGED", _status_event_message(status, verdict),
                 "system", visible, timestamp)


def _claim_summary(claim):
    """Ops-queue row: everything the table shows."""
    out = dict(claim)
    out["bookmarked"] = bool(claim["bookmarked"])
    amount = claim.get("approved_amount_inr")
    out["amount_inr"] = amount if amount is not None else claim.get("estimated_payable_inr")
    return out


# ------------------------------------------------------------- endpoints --

@router.post("/api/claims")
def create_claim(body: ClaimIn):
    with get_db() as conn:
        policy = _fetch_claim_policy(conn, body)
        garage = _fetch_garage(conn, body.garage_id)

        claim_id = body.claim_id.strip() if body.claim_id and body.claim_id.strip() else _next_claim_id(conn)
        if conn.execute("SELECT 1 FROM claims WHERE claim_id = ?", (claim_id,)).fetchone():
            raise HTTPException(status_code=409, detail=f"Claim {claim_id} already exists")

        reported_at = body.reported_at or _now()
        claim_dict = {
            "claim_id": claim_id,
            "policy_no": body.policy_no,
            "claim_type": body.claim_type,
            "incident_date": body.incident_date,
            "reported_at": reported_at,
            "garage_id": body.garage_id,
            "description": body.description or "",
            "declarations": body.declarations.model_dump(),
            "documents_submitted": body.documents_submitted,
            "estimate": [line.model_dump() for line in body.estimate],
        }

        verdict = _run_triage(conn, claim_dict, policy, garage, exclude_claim_id=claim_id)

        approved_amount = verdict["estimated_payable_inr"] if verdict["status"] == "FAST_TRACK_APPROVED" else None
        conn.execute(
            "INSERT INTO claims (claim_id, policy_no, claim_type, incident_date, reported_at, "
            "garage_id, description, declarations, documents_submitted, estimate, status, "
            "status_updated_at, reminders_sent, last_reminder_at, approved_amount_inr, "
            "flags, missing_documents, estimated_payable_inr, bookmarked) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,0,NULL,?,?,?,?,0)",
            (
                claim_id, body.policy_no, body.claim_type, body.incident_date, reported_at,
                body.garage_id, claim_dict["description"],
                json.dumps(claim_dict["declarations"]),
                json.dumps(claim_dict["documents_submitted"]),
                json.dumps(claim_dict["estimate"]),
                verdict["status"], reported_at, approved_amount,
                json.dumps(verdict["flags"]),
                json.dumps(verdict["missing_documents"]),
                verdict["estimated_payable_inr"],
            ),
        )

        append_event(conn, claim_id, "CLAIM_FILED",
                     f"Claim filed \u2014 {body.claim_type} on {body.incident_date}. {claim_dict['description']}".strip(),
                     "customer", True, reported_at)
        _write_triage_events(conn, claim_id, verdict, reported_at, include_ack=True)

    # Level-2 contract shape, exactly (docs/2-Rules-and-API-Contract Part C)
    return {
        "claim_id": claim_id,
        "status": verdict["status"],
        "flags": verdict["flags"],
        "estimated_payable_inr": verdict["estimated_payable_inr"],
        "missing_documents": verdict["missing_documents"],
        "notifications": verdict["notifications"],
    }


def _fetch_claim_policy(conn, body):
    row = conn.execute("SELECT * FROM policies WHERE policy_no = ?", (body.policy_no,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Policy {body.policy_no} not found")
    return row


@router.get("/api/claims")
def list_claims(
    status: str = None,
    claim_type: str = None,
    garage_id: str = None,
    policy_no: str = None,
    bookmarked: str = None,
    q: str = None,
    sort: str = "oldest",
):
    with get_db() as conn:
        sql = (
            "SELECT c.*, p.holder_first_name, p.city, g.name AS garage_name, g.network "
            "FROM claims c "
            "JOIN policies p ON c.policy_no = p.policy_no "
            "JOIN garages g ON c.garage_id = g.garage_id WHERE 1=1"
        )
        params = []
        if status:
            statuses = [s.strip().upper() for s in status.split(",") if s.strip()]
            sql += f" AND c.status IN ({','.join('?' * len(statuses))})"
            params.extend(statuses)
        if claim_type:
            sql += " AND c.claim_type = ?"
            params.append(claim_type)
        if garage_id:
            sql += " AND c.garage_id = ?"
            params.append(garage_id)
        if policy_no:
            sql += " AND c.policy_no = ?"
            params.append(policy_no.upper())
        if bookmarked and bookmarked.lower() in ("true", "1"):
            sql += " AND c.bookmarked = 1"
        if q:
            like = f"%{q}%"
            sql += " AND (c.claim_id LIKE ? OR c.description LIKE ? OR c.policy_no LIKE ? OR p.holder_first_name LIKE ?)"
            params.extend([like, like, like, like])
        sql += " ORDER BY c.status_updated_at ASC" if sort != "newest" else " ORDER BY c.status_updated_at DESC"

        rows = conn.execute(sql, params).fetchall()

    claims = []
    for r in rows:
        c = parse_json_cols(dict(r), "declarations", "documents_submitted",
                            "estimate", "flags", "missing_documents")
        c["bookmarked"] = bool(c["bookmarked"])
        c["network"] = bool(c["network"])
        amount = c.get("approved_amount_inr")
        c["amount_inr"] = amount if amount is not None else c.get("estimated_payable_inr")
        c["priority"] = compute_priority(c)
        claims.append(c)
    return {"claims": claims, "count": len(claims)}


@router.get("/api/claims/{claim_id}")
def claim_detail(claim_id: str):
    with get_db() as conn:
        claim = _fetch_claim(conn, claim_id)
        policy = conn.execute(
            "SELECT * FROM policies WHERE policy_no = ?", (claim["policy_no"],)
        ).fetchone()
        garage = conn.execute(
            "SELECT * FROM garages WHERE garage_id = ?", (claim["garage_id"],)
        ).fetchone()
        events = get_events(conn, claim_id)
    claim["bookmarked"] = bool(claim["bookmarked"])
    claim["priority"] = compute_priority(claim)
    g = dict(garage)
    g["network"] = bool(g["network"])
    return {"claim": claim, "policy": _policy_payload(policy), "garage": g, "events": events}


@router.get("/api/claims/{claim_id}/events")
def claim_events(claim_id: str, visible: str = None):
    customer_view = (visible or "").lower() == "customer"
    with get_db() as conn:
        if not conn.execute("SELECT 1 FROM claims WHERE claim_id = ?", (claim_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Claim not found")
        events = get_events(conn, claim_id, customer_view=customer_view)
    return {"events": events}


@router.patch("/api/claims/{claim_id}/status")
def update_status(claim_id: str, body: StatusIn, user=Depends(require_ops)):
    new_status = body.status.upper()
    if new_status not in STATUSES:
        raise HTTPException(status_code=400, detail=f"Unknown status {body.status}")
    if new_status == "REJECT_RECOMMENDED":
        raise HTTPException(status_code=400, detail="REJECT_RECOMMENDED is engine-only; confirm with REJECTED")

    with get_db() as conn:
        claim = _fetch_claim(conn, claim_id)
        allowed = TRANSITIONS.get(claim["status"], [])
        if new_status not in allowed:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot move a {claim['status']} claim to {new_status}. Allowed: {allowed or 'none (terminal)'}",
            )

        approved_amount = claim.get("approved_amount_inr")
        if new_status in ("APPROVED", "SETTLED"):
            approved_amount = body.approved_amount_inr if body.approved_amount_inr is not None \
                else claim.get("estimated_payable_inr")
        if new_status == "REJECTED":
            approved_amount = None

        now = _now()
        conn.execute(
            "UPDATE claims SET status = ?, status_updated_at = ?, approved_amount_inr = ? WHERE claim_id = ?",
            (new_status, now, approved_amount, claim_id),
        )

        reason = (body.reason or "").strip()
        if new_status == "SETTLED":
            message = f"Claim settled \u2014 \u20b9{approved_amount:,} paid to you."
        elif new_status == "APPROVED":
            message = f"Claim approved for \u20b9{approved_amount:,}."
        elif new_status == "REJECTED":
            message = f"Claim rejected. Reason: {reason or 'decision recorded after review'}"
        else:
            message = f"Status changed to {new_status}." + (f" {reason}" if reason else "")
        append_event(conn, claim_id, "STATUS_CHANGED", message, "ops", True, now)

        claim = _fetch_claim(conn, claim_id)

    return {"claim": _claim_summary(claim)}


@router.post("/api/claims/{claim_id}/notes")
def add_note(claim_id: str, body: NoteIn, user=Depends(require_ops)):
    with get_db() as conn:
        _fetch_claim(conn, claim_id)
        now = _now()
        event_id = append_event(conn, claim_id, "NOTE_ADDED", body.note.strip(),
                                "ops", bool(body.visible_to_customer), now)
    return {"ok": True, "event_id": event_id, "visible_to_customer": bool(body.visible_to_customer)}


@router.post("/api/claims/{claim_id}/bookmark")
def toggle_bookmark(claim_id: str, user=Depends(require_ops)):
    with get_db() as conn:
        claim = _fetch_claim(conn, claim_id)
        new_value = 0 if claim["bookmarked"] else 1
        conn.execute("UPDATE claims SET bookmarked = ? WHERE claim_id = ?", (new_value, claim_id))
        append_event(conn, claim_id, "BOOKMARKED",
                     "Bookmark added." if new_value else "Bookmark removed.",
                     "ops", False, _now())
    return {"claim_id": claim_id, "bookmarked": bool(new_value)}


@router.post("/api/claims/{claim_id}/documents")
def add_documents(claim_id: str, body: DocumentsIn):
    with get_db() as conn:
        claim = _fetch_claim(conn, claim_id)
        if claim["status"] in ("SETTLED", "REJECTED"):
            raise HTTPException(status_code=400, detail=f"Claim is {claim['status']} (terminal)")

        merged = list(claim["documents_submitted"])
        added = []
        for doc in body.documents:
            if doc not in merged:
                merged.append(doc)
                added.append(doc)
        if not added:
            raise HTTPException(status_code=400, detail="No new documents provided")

        claim["documents_submitted"] = merged
        policy = conn.execute("SELECT * FROM policies WHERE policy_no = ?",
                               (claim["policy_no"],)).fetchone()
        garage = conn.execute("SELECT * FROM garages WHERE garage_id = ?",
                              (claim["garage_id"],)).fetchone()
        verdict = evaluate(claim, dict(policy), {**dict(garage), "network": bool(garage["network"])},
                           _other_claims(conn, claim["policy_no"], exclude_claim_id=claim_id))

        approved_amount = claim.get("approved_amount_inr")
        if verdict["status"] == "FAST_TRACK_APPROVED":
            approved_amount = verdict["estimated_payable_inr"]
        elif verdict["status"] not in ("APPROVED", "SETTLED"):
            approved_amount = None

        now = _now()
        status_changed = verdict["status"] != claim["status"]
        conn.execute(
            "UPDATE claims SET documents_submitted = ?, status = ?, flags = ?, missing_documents = ?, "
            "estimated_payable_inr = ?, approved_amount_inr = ?, status_updated_at = ? WHERE claim_id = ?",
            (
                json.dumps(merged), verdict["status"], json.dumps(verdict["flags"]),
                json.dumps(verdict["missing_documents"]), verdict["estimated_payable_inr"],
                approved_amount, now, claim_id,
            ),
        )

        append_event(conn, claim_id, "DOCUMENTS_UPDATED",
                     f"Documents received: {', '.join(added)}.",
                     "customer", True, now)
        if status_changed:
            _write_triage_events(conn, claim_id, verdict, now, include_ack=False)

    notifications = [n for n in verdict["notifications"] if n != "ACK"]
    return {
        "claim_id": claim_id,
        "status": verdict["status"],
        "flags": verdict["flags"],
        "estimated_payable_inr": verdict["estimated_payable_inr"],
        "missing_documents": verdict["missing_documents"],
        "notifications": notifications,
    }


@router.post("/api/claims/{claim_id}/confirm")
def confirm_claim(claim_id: str):
    """Customer saw the NCB advisory and wants to proceed anyway (R6)."""
    with get_db() as conn:
        claim = _fetch_claim(conn, claim_id)
        if claim["status"] != "CUSTOMER_CONFIRMATION_PENDING":
            raise HTTPException(status_code=400, detail="Claim is not awaiting customer confirmation")
        now = _now()
        conn.execute(
            "UPDATE claims SET status = 'MANUAL_REVIEW', status_updated_at = ? WHERE claim_id = ?",
            (now, claim_id),
        )
        append_event(conn, claim_id, "STATUS_CHANGED",
                     "Customer confirmed to proceed despite the NCB advisory. Claim moved to manual review.",
                     "customer", True, now)
        claim = _fetch_claim(conn, claim_id)
    return {"claim": _claim_summary(claim)}
