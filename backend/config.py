"""Static configuration: credentials, rule tables, thresholds.

Everything the business rules need lives here so tuning never touches code paths.
Reference date: the buildathon treats 'today' as 12 Dec 2026 (docs/02-rules).
"""

TODAY = "2026-12-12"

# --- Hardcoded auth (Level 1: no DB users, no hashing) -----------------------
USERS = [
    {
        "email": "customer@suredrive.in",
        "password": "customer123",
        "role": "customer",
        "name": "Demo Customer",
        "token": "cd-customer-token",
    },
    {
        "email": "ops@suredrive.in",
        "password": "ops123",
        "role": "ops",
        "name": "Claims Ops",
        "token": "cd-ops-token",
    },
]

# --- Claim statuses -----------------------------------------------------------
STATUSES = [
    "REJECT_RECOMMENDED",
    "DOCS_PENDING",
    "SENIOR_REVIEW",
    "MANUAL_REVIEW",
    "CUSTOMER_CONFIRMATION_PENDING",
    "FAST_TRACK_APPROVED",
    "APPROVED",
    "REJECTED",
    "SETTLED",
    "AUTO_CLOSED",
]

# Ops-visible transitions. The backend enforces these; REJECT_RECOMMENDED is
# engine-only -- a human confirms it by moving the claim to REJECTED.
TRANSITIONS = {
    "REJECT_RECOMMENDED": ["REJECTED", "MANUAL_REVIEW", "SENIOR_REVIEW", "DOCS_PENDING"],
    "DOCS_PENDING": ["MANUAL_REVIEW", "SENIOR_REVIEW", "APPROVED", "REJECTED"],
    "SENIOR_REVIEW": ["APPROVED", "REJECTED", "MANUAL_REVIEW", "DOCS_PENDING"],
    "MANUAL_REVIEW": ["APPROVED", "REJECTED", "SENIOR_REVIEW", "DOCS_PENDING"],
    "CUSTOMER_CONFIRMATION_PENDING": ["MANUAL_REVIEW", "SENIOR_REVIEW", "APPROVED", "REJECTED"],
    "FAST_TRACK_APPROVED": ["SETTLED", "MANUAL_REVIEW", "REJECTED"],
    "APPROVED": ["SETTLED"],
    "REJECTED": [],
    "SETTLED": [],
    "AUTO_CLOSED": [],
}

# --- B1: documents required by claim type --------------------------------------
DOC_REQUIREMENTS = {
    "accident": ["RC", "DRIVING_LICENCE", "REPAIR_ESTIMATE", "PHOTOS"],
    "theft": ["RC", "DRIVING_LICENCE", "FIR", "BOTH_KEYS"],
    "flood": ["RC", "PHOTOS", "REPAIR_ESTIMATE"],
    "glass": ["RC", "PHOTOS", "REPAIR_ESTIMATE"],
}

# --- M-4: depreciation on parts -------------------------------------------------
DEPRECIATION = {
    "plastic": 0.50,
    "rubber": 0.50,
    "fibreglass": 0.30,
    "glass": 0.00,
    "paint": 0.25,
    "labour": 0.00,
}

# Metal depreciation by car age in full months: (upper bound inclusive, rate)
METAL_DEPRECIATION = [
    (6, 0.00),
    (12, 0.05),
    (24, 0.10),
    (36, 0.15),
    (48, 0.25),
    (60, 0.35),
    (None, 0.40),  # more than 60 months
]

DEDUCTIBLE_INR = 1000            # M-3 compulsory deductible
ZERO_DEP_FREE_CLAIMS = 2         # M-5 first N approved claims per policy year
APPROVED_STATUSES = {"FAST_TRACK_APPROVED", "APPROVED", "SETTLED"}  # M-5 'approved'

# --- Exclusions (M-6) -------------------------------------------------------------
EXCLUDED_CAUSES = {"mechanical_breakdown", "electrical_breakdown", "wear_and_tear"}

# --- B2 flags -----------------------------------------------------------------------
EARLY_CLAIM_DAYS = 15            # incident < 15 days after policy start
LATE_INTIMATION_DAYS = 7         # reported > 7 days after incident
DUPLICATE_WINDOW_DAYS = 3        # another claim within 3 days on same policy
TOTAL_LOSS_RATIO = 0.75          # gross estimate > 75% of IDV
HIGH_VALUE_INR = 100000          # estimated payout above this
FAST_TRACK_MAX_INR = 25000       # R7 payout ceiling

# --- B5 SLA job ----------------------------------------------------------------------
REMINDER_MAX = 3
REMINDER_GAP_HOURS = 72
AUTO_CLOSE_DAYS = 15
SLA_BREACH_HOURS = 48
SLA_INTERVAL_MINUTES = 60   # background scheduler cadence
# Durability guarantee: after a reset the scheduler stays quiet for this long,
# so nothing mutates claims between reset and a judge's run-sla call.
SLA_PAUSE_AFTER_RESET_MINUTES = 180
