"""Hardcoded token auth (Level 1). Two users, two roles, config.py is the
only source of truth. Contract endpoints (claims POST, reset, run-sla) stay
open because the judges' script calls them without headers."""

from fastapi import Header, HTTPException

from config import USERS


def user_from_token(authorization: str = Header(default=None)):
    """Resolve the Bearer token to a user dict, or None if absent/unknown."""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization.strip()[7:]
    for user in USERS:
        if user["token"] == token:
            return user
    return None


def require_user(authorization: str = Header(default=None)):
    user = user_from_token(authorization)
    if user is None:
        raise HTTPException(status_code=401, detail="Valid Bearer token required")
    return user


def require_ops(authorization: str = Header(default=None)):
    user = require_user(authorization)
    if user["role"] != "ops":
        raise HTTPException(status_code=403, detail="Ops role required")
    return user
