"""Meta endpoints: auth, policy validation, garage list."""

from fastapi import APIRouter, Header, HTTPException

import db
from config import DOC_REQUIREMENTS, TODAY, USERS
from db import get_db
from engine.payout import ncb_at_stake, to_date
from schemas import LoginIn, ValidateIn

router = APIRouter()


@router.post("/api/auth/login")
def login(body: LoginIn):
    for user in USERS:
        if user["email"] == body.email and user["password"] == body.password:
            return {"token": user["token"], "role": user["role"], "name": user["name"]}
    raise HTTPException(status_code=401, detail="Invalid email or password")


@router.get("/api/auth/me")
def me(authorization: str = Header(default=None)):
    """Who am I? Handy for the apps to restore a session from a token."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Valid Bearer token required")
    token = authorization.strip()[7:]
    for user in USERS:
        if user["token"] == token:
            return {"name": user["name"], "role": user["role"]}
    raise HTTPException(status_code=401, detail="Invalid token")


@router.post("/api/validate/policy")
def validate_policy(body: ValidateIn):
    """Step-1 gate of the customer wizard: policy number + registration.

    Returns a verdict + policy details when found, so the app can show the
    car and dates and block clearly on invalid/expired policies.
    """
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM policies WHERE policy_no = ?", (body.policy_no.strip().upper(),)
        ).fetchone()

    if row is None:
        return {"valid": False, "reason": "POLICY_NOT_FOUND", "policy": None}

    policy = _policy_payload(row)
    if (row["reg_no"] or "").replace(" ", "").upper() != body.reg_no.strip().replace(" ", "").upper():
        return {"valid": False, "reason": "VEHICLE_MISMATCH", "policy": policy}
    if to_date(row["end_date"]) < to_date(TODAY):
        return {"valid": False, "reason": "POLICY_EXPIRED", "policy": policy}
    if to_date(row["start_date"]) > to_date(TODAY):
        return {"valid": False, "reason": "POLICY_NOT_STARTED", "policy": policy}

    return {"valid": True, "reason": "OK", "policy": policy, "today": TODAY}


def _policy_payload(row):
    return {
        "policy_no": row["policy_no"],
        "holder_first_name": row["holder_first_name"],
        "city": row["city"],
        "idv_inr": row["idv_inr"],
        "start_date": row["start_date"],
        "end_date": row["end_date"],
        "zero_dep_addon": bool(row["zero_dep_addon"]),
        "ncb_percent": row["ncb_percent"],
        "base_od_premium_inr": row["base_od_premium_inr"],
        "ncb_at_stake_inr": ncb_at_stake(dict(row)),
        "vehicle": {
            "make_model": row["make_model"],
            "reg_no": row["reg_no"],
            "first_registration_date": row["first_registration_date"],
        },
    }


@router.get("/api/garages")
def list_garages():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM garages ORDER BY garage_id").fetchall()
    garages = []
    for r in rows:
        g = dict(r)
        g["network"] = bool(g["network"])
        garages.append(g)
    return {"garages": garages}


@router.get("/api/claim-types")
def claim_types():
    """B1 document checklist per claim type — the wizard's source of truth."""
    return {
        "claim_types": [
            {"type": t, "required_documents": docs} for t, docs in DOC_REQUIREMENTS.items()
        ]
    }


@router.get("/api/health")
def health():
    return {"ok": True, "today": TODAY}
