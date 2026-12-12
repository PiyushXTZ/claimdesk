"""Triage engine -- Part B of the SureDrive rulebook (heuristic, no AI).

Pure functions only: everything needed is passed in, nothing stored here.
evaluate() returns the Level-2 contract shape plus a couple of extras the
apps use (ncb_at_stake_inr, zero_dep_active).

B3 rule ladder (first matching rule wins):
  R1 policy inactive          -> REJECT_RECOMMENDED + POLICY_INACTIVE, payout 0
  R2 exclusion                -> REJECT_RECOMMENDED + EXCLUSION,      payout 0
  R3 missing documents        -> DOCS_PENDING (+ exact missing list)
  R4 theft / total loss / high value -> SENIOR_REVIEW
  R5 early / late / duplicate -> MANUAL_REVIEW
  R6 NCB at stake > payout    -> CUSTOMER_CONFIRMATION_PENDING + NCB_ADVISORY
  R7 <= 25k at network garage -> FAST_TRACK_APPROVED
  R8 anything else            -> MANUAL_REVIEW
"""

from datetime import date, datetime

from config import (
    APPROVED_STATUSES,
    DOC_REQUIREMENTS,
    DUPLICATE_WINDOW_DAYS,
    EARLY_CLAIM_DAYS,
    EXCLUDED_CAUSES,
    FAST_TRACK_MAX_INR,
    HIGH_VALUE_INR,
    LATE_INTIMATION_DAYS,
    TOTAL_LOSS_RATIO,
    ZERO_DEP_FREE_CLAIMS,
)
from engine.payout import (
    estimated_payable,
    gross_estimate,
    ncb_at_stake,
    to_date,
)


def missing_documents(claim_type, documents_submitted):
    """B1 checklist minus what the customer already sent, in required order."""
    required = DOC_REQUIREMENTS.get(claim_type, [])
    have = set(documents_submitted or [])
    return [doc for doc in required if doc not in have]


def is_excluded(claim) -> bool:
    """M-6 exclusions."""
    d = claim.get("declarations") or {}
    if not d.get("driver_had_valid_licence", True):
        return True
    if d.get("alcohol_involved", False):
        return True
    if d.get("commercial_use", False):
        return True
    if d.get("cause") in EXCLUDED_CAUSES:
        return True
    return False


def policy_active_on(policy, incident_date) -> bool:
    """M-7: incident date must fall within the policy period, inclusive."""
    return to_date(policy["start_date"]) <= to_date(incident_date) <= to_date(policy["end_date"])


def approved_claims_in_policy_year(claim, policy, other_claims):
    """M-5: approved claims (any of the three approved statuses) whose
    incident falls inside this policy year window."""
    start, end = to_date(policy["start_date"]), to_date(policy["end_date"])
    count = 0
    for other in other_claims:
        if other.get("status") not in APPROVED_STATUSES:
            continue
        if start <= to_date(other["incident_date"]) <= end:
            count += 1
    return count


def compute_flags(claim, policy, other_claims, payout, approved_used):
    """B2 flags, in rulebook order."""
    incident = to_date(claim["incident_date"])
    flags = []

    # EARLY_CLAIM: incident less than 15 days after policy start.
    start = to_date(policy["start_date"])
    if 0 <= (incident - start).days < EARLY_CLAIM_DAYS:
        flags.append("EARLY_CLAIM")

    # LATE_INTIMATION: reported more than 7 days after the incident.
    reported = to_date(claim.get("reported_at") or claim["incident_date"])
    if (reported - incident).days > LATE_INTIMATION_DAYS:
        flags.append("LATE_INTIMATION")

    # DUPLICATE_SUSPECTED: sibling claim (not REJECTED/AUTO_CLOSED) within 3 days.
    for other in other_claims:
        if other.get("status") in ("REJECTED", "AUTO_CLOSED"):
            continue
        if abs((to_date(other["incident_date"]) - incident).days) <= DUPLICATE_WINDOW_DAYS:
            flags.append("DUPLICATE_SUSPECTED")
            break

    # TOTAL_LOSS_CANDIDATE: not theft, gross estimate > 75% of IDV.
    idv = policy.get("idv_inr") or 0
    if claim.get("claim_type") != "theft" and idv and gross_estimate(claim) > TOTAL_LOSS_RATIO * idv:
        flags.append("TOTAL_LOSS_CANDIDATE")

    # HIGH_VALUE: estimated payout above 1,00,000.
    if payout > HIGH_VALUE_INR:
        flags.append("HIGH_VALUE")

    # ZERO_DEP_EXHAUSTED: zero-dep policy with 2 approved claims this year.
    if policy.get("zero_dep_addon") and approved_used >= ZERO_DEP_FREE_CLAIMS:
        flags.append("ZERO_DEP_EXHAUSTED")

    return flags


def evaluate(claim, policy, garage, other_claims):
    """claim/policy/garage are plain dicts (policy uses flattened column
    names). other_claims = existing claims on the SAME policy, excluding
    this one. Returns the triage verdict."""

    active = policy_active_on(policy, claim["incident_date"])
    excluded = is_excluded(claim)
    missing = missing_documents(claim.get("claim_type"), claim.get("documents_submitted"))
    approved_used = approved_claims_in_policy_year(claim, policy, other_claims)
    zero_dep = bool(policy.get("zero_dep_addon")) and approved_used < ZERO_DEP_FREE_CLAIMS

    if not active:
        payout = 0
        base_flags = ["POLICY_INACTIVE"]
    elif excluded:
        payout = 0
        base_flags = ["EXCLUSION"]
    else:
        payout = estimated_payable(claim, policy, zero_dep)
        base_flags = []

    flags = base_flags + compute_flags(claim, policy, other_claims, payout, approved_used)

    ncb = ncb_at_stake(policy)

    # --- B3 rule ladder, first match wins ---
    if not active:
        status = "REJECT_RECOMMENDED"
    elif excluded:
        status = "REJECT_RECOMMENDED"
    elif missing:
        status = "DOCS_PENDING"
    elif claim.get("claim_type") == "theft" or "TOTAL_LOSS_CANDIDATE" in flags or "HIGH_VALUE" in flags:
        status = "SENIOR_REVIEW"
    elif any(f in flags for f in ("EARLY_CLAIM", "LATE_INTIMATION", "DUPLICATE_SUSPECTED")):
        status = "MANUAL_REVIEW"
    elif ncb > 0 and payout < ncb:
        status = "CUSTOMER_CONFIRMATION_PENDING"
        flags.append("NCB_ADVISORY")
    elif payout <= FAST_TRACK_MAX_INR and garage and garage.get("network"):
        status = "FAST_TRACK_APPROVED"
    else:
        status = "MANUAL_REVIEW"

    # --- B4 notifications ---
    notifications = ["ACK"]
    if status == "DOCS_PENDING":
        notifications.append("DOCS_MISSING")
    elif status == "FAST_TRACK_APPROVED":
        notifications.append("APPROVED")
    elif status == "CUSTOMER_CONFIRMATION_PENDING":
        notifications.append("NCB_ADVISORY")

    return {
        "status": status,
        "flags": flags,
        "estimated_payable_inr": payout,
        "missing_documents": missing,
        "notifications": notifications,
        "ncb_at_stake_inr": ncb,
        "zero_dep_active": zero_dep,
    }
