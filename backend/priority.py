"""Ops queue priority scoring (display layer only).

Pure heuristic over fields the claims endpoints already return. Scores
0-100 with labels LOW -> CRITICAL plus short reasons. Every weight lives in
the WEIGHTS dict below — the only place to tune.

Deliberately separate from the triage engine: this ranks what ops should
look at next; it never changes claim status, payout, or any API contract.
"""

from datetime import datetime

WEIGHTS = {
    # SLA urgency: breached = full points, approaching = proportional share
    "sla_breach": 35,
    "sla_progress": 25,
    "sla_limits_hours": {"MANUAL_REVIEW": 48, "SENIOR_REVIEW": 48, "DOCS_PENDING": 360},
    # Claim amount tiers (>= threshold -> points, reason text)
    "amount_tiers": [
        (100000, 25, "\u20b91L+ claim"), (50000, 18, "\u20b950k+ claim"),
        (25000, 12, "\u20b925k+ claim"), (10000, 8, "\u20b910k+ claim"), (0, 3, "small claim"),
    ],
    # Risk flags -> points, capped
    "flags": {
        "POLICY_INACTIVE": 10, "EXCLUSION": 10, "DUPLICATE_SUSPECTED": 10,
        "TOTAL_LOSS_CANDIDATE": 8, "HIGH_VALUE": 5, "EARLY_CLAIM": 5,
        "ZERO_DEP_EXHAUSTED": 4, "LATE_INTIMATION": 4, "NCB_ADVISORY": 3,
    },
    "flags_cap": 25,
    # Status urgency
    "status": {
        "SENIOR_REVIEW": 10, "MANUAL_REVIEW": 8, "REJECT_RECOMMENDED": 7,
        "CUSTOMER_CONFIRMATION_PENDING": 6, "DOCS_PENDING": 5, "FAST_TRACK_APPROVED": 2,
    },
    # Claim age: days since reported -> points
    "age_tiers": [(20, 5), (10, 3), (5, 2)],
    # Score -> label
    "labels": [(75, "CRITICAL"), (50, "HIGH"), (25, "MEDIUM"), (0, "LOW")],
}


def _hours_since(ts):
    if not ts:
        return 0.0
    try:
        return max(0.0, (datetime.now() - datetime.fromisoformat(str(ts).replace(" ", "T"))).total_seconds() / 3600)
    except ValueError:
        return 0.0


def compute_priority(claim):
    breakdown, reasons = [], []

    # 1) SLA urgency
    limit = WEIGHTS["sla_limits_hours"].get(claim.get("status"))
    if limit:
        hours = _hours_since(claim.get("status_updated_at"))
        if hours > limit:
            points, detail = WEIGHTS["sla_breach"], f"{int(hours - limit)}h past {limit}h SLA"
            reasons.append("SLA breached")
        else:
            points = round(WEIGHTS["sla_progress"] * hours / limit)
            detail = f"{int(hours)}h of {limit}h SLA window"
            if hours >= 0.75 * limit:
                reasons.append("approaching SLA")
    else:
        points, detail = 0, "no SLA applies"
    breakdown.append({"factor": "SLA urgency", "points": points, "detail": detail})

    # 2) Claim amount
    amount = (claim.get("amount_inr") or claim.get("approved_amount_inr")
              or claim.get("estimated_payable_inr") or 0)
    for threshold, points, label in WEIGHTS["amount_tiers"]:
        if amount >= threshold:
            breakdown.append({"factor": "Claim amount", "points": points, "detail": label})
            if points >= 18:
                reasons.append(label)
            break

    # 3) Risk flags (capped)
    flag_points, flagged = 0, []
    for flag in claim.get("flags") or []:
        pts = WEIGHTS["flags"].get(flag, 0)
        if pts:
            flag_points += pts
            flagged.append(flag.replace("_", " ").lower())
    flag_points = min(flag_points, WEIGHTS["flags_cap"])
    breakdown.append({"factor": "Risk flags", "points": flag_points,
                      "detail": ", ".join(flagged) or "none"})
    reasons.extend(flagged[:2])

    # 4) Status urgency
    points = WEIGHTS["status"].get(claim.get("status"), 0)
    breakdown.append({"factor": "Status", "points": points, "detail": claim.get("status", "")})

    # 5) Claim age
    age_days = int(_hours_since(claim.get("reported_at")) // 24)
    points, detail = 0, f"{age_days}d old"
    for threshold, pts in WEIGHTS["age_tiers"]:
        if age_days >= threshold:
            points, detail = pts, f"{age_days}d since reported"
            break
    breakdown.append({"factor": "Claim age", "points": points, "detail": detail})

    score = min(100, sum(b["points"] for b in breakdown))
    label = next(lbl for threshold, lbl in WEIGHTS["labels"] if score >= threshold)
    return {"score": score, "label": label, "reasons": reasons, "breakdown": breakdown}
