"""Seed loader: builds the DB from data/*.json and powers POST /api/admin/reset.

Seeded claims keep their historical status exactly as in seed_claims.json.
The engine still computes flags / missing docs / estimated payable for
display, and a starter event history (filed -> ack -> status -> reminders)
is written so timelines are alive from the first run.
"""

import json
import os
from datetime import datetime, timedelta

import db
from engine.triage import evaluate
from events import append_event

DATA_DIR = os.path.normpath(os.path.join(db.BASE_DIR, "..", "data"))


def _load(filename):
    with open(os.path.join(DATA_DIR, filename), encoding="utf-8") as f:
        return json.load(f)


def _policy_row(policy):
    vehicle = policy.get("vehicle") or {}
    return (
        policy["policy_no"],
        policy["holder_first_name"],
        policy.get("city"),
        vehicle.get("make_model"),
        vehicle.get("reg_no"),
        vehicle.get("first_registration_date"),
        policy.get("idv_inr"),
        policy.get("start_date"),
        policy.get("end_date"),
        1 if policy.get("zero_dep_addon") else 0,
        policy.get("ncb_percent"),
        policy.get("base_od_premium_inr"),
    )


def _policy_dict(row):
    return {
        "policy_no": row["policy_no"],
        "holder_first_name": row["holder_first_name"],
        "city": row["city"],
        "zero_dep_addon": bool(row["zero_dep_addon"]),
        "idv_inr": row["idv_inr"],
        "start_date": row["start_date"],
        "end_date": row["end_date"],
        "ncb_percent": row["ncb_percent"],
        "base_od_premium_inr": row["base_od_premium_inr"],
        "first_registration_date": row["first_registration_date"],
        "vehicle": {
            "make_model": row["make_model"],
            "reg_no": row["reg_no"],
            "first_registration_date": row["first_registration_date"],
        },
    }


def _status_message(claim, verdict):
    """Customer-friendly text for the claim's current status."""
    status = claim["status"]
    approved = claim.get("approved_amount_inr")
    missing = ", ".join(verdict["missing_documents"]) or "required documents"
    if status == "SETTLED":
        return f"Claim settled \u20b9{approved:,} paid to you."
    if status == "APPROVED":
        return f"Claim approved \u2014 \u20b9{approved:,} approved for payout."
    if status == "FAST_TRACK_APPROVED":
        return f"Fast-track approved \u2014 \u20b9{approved:,} on its way."
    if status == "REJECTED":
        return "Claim rejected. Our team has recorded the decision."
    if status == "DOCS_PENDING":
        return f"We're waiting for documents: {missing}."
    if status == "MANUAL_REVIEW":
        return "Your claim is in manual review with our claims team."
    if status == "SENIOR_REVIEW":
        return "Your claim needs senior review \u2014 it's complex or high-value."
    if status == "REJECT_RECOMMENDED":
        return "System recommends rejection \u2014 pending human confirmation."
    if status == "CUSTOMER_CONFIRMATION_PENDING":
        return f"Confirm how you'd like to proceed \u2014 claiming may reset your NCB (\u20b9{verdict['ncb_at_stake_inr']:,} at stake)."
    if status == "AUTO_CLOSED":
        return "Claim auto-closed \u2014 required documents weren't received in time."
    return f"Status: {status}."


def _seed_events(conn, claim, verdict):
    cid = claim["claim_id"]

    # 1) The filing itself, at reported_at.
    append_event(
        conn, cid, "CLAIM_FILED",
        f"Claim filed \u2014 {claim['claim_type']} on {claim['incident_date']}. {claim.get('description') or ''}".strip(),
        "customer", True, claim["reported_at"],
    )
    # 2) ACK notification.
    append_event(
        conn, cid, "ACK",
        f"We've received your claim (ref {cid}). Our team is on it.",
        "system", True, claim["reported_at"],
    )
    # 3) Current status, at status_updated_at. Reject recommendations are
    #    ops-only until a human confirms (B4: no automatic customer message).
    visible = claim["status"] != "REJECT_RECOMMENDED"
    append_event(
        conn, cid, "STATUS_CHANGED", _status_message(claim, verdict),
        "system", visible, claim["status_updated_at"],
    )
    # 4) Reminder history, spaced 72h apart ending at last_reminder_at.
    count = claim.get("reminders_sent") or 0
    last = claim.get("last_reminder_at")
    if count and last:
        base = datetime.fromisoformat(last)
        missing = ", ".join(verdict["missing_documents"]) or "required documents"
        for i in range(count):
            ts = base - timedelta(hours=72 * (count - 1 - i))
            append_event(
                conn, cid, "REMINDER",
                f"Reminder {i + 1}: we're still waiting for your documents ({missing}).",
                "system", True, ts.strftime("%Y-%m-%dT%H:%M:%S"),
            )


def load_seed(conn):
    """Wipe everything and reload the three seed files exactly. Deterministic."""
    policies_file = _load("policies.json")
    garages_file = _load("garages.json")
    claims_file = _load("seed_claims.json")

    for table in ("claim_events", "notifications", "claims", "policies", "garages"):
        conn.execute(f"DELETE FROM {table}")

    # Durability: pause the background scheduler so nothing mutates claims
    # between this reset and any run-sla call made against the fresh seed.
    from config import SLA_PAUSE_AFTER_RESET_MINUTES
    paused_until = (datetime.now() + timedelta(minutes=SLA_PAUSE_AFTER_RESET_MINUTES)).strftime("%Y-%m-%dT%H:%M:%S")
    conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('scheduler_paused_until', ?)", (paused_until,))

    for p in policies_file["policies"]:
        conn.execute(
            "INSERT INTO policies (policy_no, holder_first_name, city, make_model, reg_no, "
            "first_registration_date, idv_inr, start_date, end_date, zero_dep_addon, "
            "ncb_percent, base_od_premium_inr) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            _policy_row(p),
        )

    for g in garages_file["garages"]:
        conn.execute(
            "INSERT INTO garages (garage_id, name, city, network) VALUES (?,?,?,?)",
            (g["garage_id"], g["name"], g.get("city"), 1 if g.get("network") else 0),
        )

    policy_by_no = {p["policy_no"]: p for p in policies_file["policies"]}
    garage_by_id = {g["garage_id"]: g for g in garages_file["garages"]}

    for claim in claims_file["claims"]:
        policy = _policy_dict_row = policy_by_no[claim["policy_no"]]
        garage = garage_by_id[claim["garage_id"]]
        others = [
            o for o in claims_file["claims"]
            if o["policy_no"] == claim["policy_no"] and o["claim_id"] != claim["claim_id"]
        ]
        verdict = evaluate(claim, _flatten_policy(policy), _flatten_garage(garage), others)

        conn.execute(
            "INSERT INTO claims (claim_id, policy_no, claim_type, incident_date, reported_at, "
            "garage_id, description, declarations, documents_submitted, estimate, status, "
            "status_updated_at, reminders_sent, last_reminder_at, approved_amount_inr, "
            "flags, missing_documents, estimated_payable_inr, bookmarked) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,0)",
            (
                claim["claim_id"], claim["policy_no"], claim["claim_type"], claim["incident_date"],
                claim["reported_at"], claim["garage_id"], claim.get("description"),
                json.dumps(claim.get("declarations") or {}),
                json.dumps(claim.get("documents_submitted") or []),
                json.dumps(claim.get("estimate") or []),
                claim["status"], claim["status_updated_at"],
                claim.get("reminders_sent") or 0, claim.get("last_reminder_at"),
                claim.get("approved_amount_inr"),
                json.dumps(verdict["flags"]),
                json.dumps(verdict["missing_documents"]),
                verdict["estimated_payable_inr"],
            ),
        )
        _seed_events(conn, claim, verdict)

    conn.commit()
    return {
        "ok": True,
        "policies": len(policies_file["policies"]),
        "garages": len(garages_file["garages"]),
        "claims": len(claims_file["claims"]),
    }


def _flatten_policy(policy):
    """Seed policy JSON has nested vehicle; the engine expects flat keys."""
    vehicle = policy.get("vehicle") or {}
    flat = {k: v for k, v in policy.items() if k != "vehicle"}
    flat.update(vehicle)
    return flat


def _flatten_garage(garage):
    g = dict(garage)
    g["network"] = bool(g.get("network"))
    return g


def seed_if_empty(conn):
    """Called at startup: load the seed automatically on first run."""
    row = conn.execute("SELECT COUNT(*) AS n FROM claims").fetchone()
    if row["n"] == 0:
        return load_seed(conn)
    return None
