"""Payout math -- Part A of the SureDrive rulebook. Pure functions, no DB.

M-2 IDV cap, M-3 deductible, M-4 depreciation, M-5 zero-dep, M-9 NCB.
"""

import math
from datetime import date, datetime

from config import DEDUCTIBLE_INR, DEPRECIATION, METAL_DEPRECIATION


def to_date(value):
    """Accepts date, 'YYYY-MM-DD' or 'YYYY-MM-DDTHH:MM:SS'; returns date."""
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    return datetime.fromisoformat(str(value)[:10]).date()


def round_inr(x: float) -> int:
    """Round half up to the nearest rupee (avoid banker's rounding)."""
    return int(math.floor(x + 0.5))


def months_between(first_registration: date, incident: date) -> int:
    """Full months from first registration to incident.

    A month counts as complete only when the day of the month has been
    reached (rulebook M-4).
    """
    months = (incident.year - first_registration.year) * 12 + (incident.month - first_registration.month)
    if incident.day < first_registration.day:
        months -= 1
    return max(0, months)


def metal_depreciation_rate(age_months: int) -> float:
    for bound, rate in METAL_DEPRECIATION:
        if bound is None or age_months <= bound:
            return rate
    return METAL_DEPRECIATION[-1][1]


def ncb_at_stake(policy: dict) -> int:
    """M-9: NCB the customer loses at renewal if this claim is paid."""
    return round_inr((policy.get("ncb_percent") or 0) / 100.0 * (policy.get("base_od_premium_inr") or 0))


def gross_estimate(claim: dict) -> int:
    """Estimate total BEFORE depreciation (used by TOTAL_LOSS_CANDIDATE)."""
    return int(sum(int(line.get("amount_inr") or 0) for line in claim.get("estimate") or []))


def estimated_payable(claim: dict, policy: dict, zero_dep_active: bool) -> int:
    """Sum lines after depreciation, minus the deductible, clamped to [0, IDV]."""
    idv = policy.get("idv_inr") or 0

    # Theft / total loss pays IDV minus the deductible (M-2).
    if claim.get("claim_type") == "theft":
        return max(0, idv - DEDUCTIBLE_INR)

    age = months_between(to_date(policy["first_registration_date"]), to_date(claim["incident_date"]))
    total = 0
    for line in claim.get("estimate") or []:
        amount = float(line.get("amount_inr") or 0)
        part = str(line.get("part_type") or "").lower()
        if part == "metal":
            rate = metal_depreciation_rate(age)
        else:
            # Unknown/'total' part types on non-theft claims: pay as-is (0%).
            rate = DEPRECIATION.get(part, 0.0)
        if zero_dep_active:
            rate = 0.0
        total += round_inr(amount * (1 - rate))

    payout = total - DEDUCTIBLE_INR
    payout = max(0, min(payout, idv))
    return round_inr(payout)
