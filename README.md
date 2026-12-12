# ClaimDesk

Car insurance claims, minus the misery. A customer app for filing and tracking
claims on a live timeline, an ops desk with a queue that surfaces what matters,
and one backend brain holding every rule.

Built for the SureDrive buildathon scenario (see `docs/`). **Level 1** of a
3-level build: functional core, heuristic triage, no AI.

## Run it

```powershell
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
cd ..
.\start.ps1        # starts backend (:8000) + any apps that exist
# .\stop.ps1       # stops everything
```

The database seeds itself from `data/*.json` on first run and survives restarts.
`POST /api/admin/reset` wipes it and reloads the seed exactly.

**Logins (Level 1 hardcoded auth)**

| App | Email | Password |
|---|---|---|
| Customer (:3000) | `customer@suredrive.in` | `customer123` |
| Ops (:3001) | `ops@suredrive.in` | `ops123` |

## Architecture

```
┌──────────────┐                      ┌──────────────┐
│ CUSTOMER APP  │── file + track ────▶ │              │      ┌──────────┐
│ Next.js :3000 │◀── timeline ──────── │   BACKEND    │─────▶│  SQLite  │
└──────────────┘                      │  FastAPI     │      │ claimdesk│
                                      │     :8000    │◀─────│   .db    │
┌──────────────┐                      │              │      └──────────┘
│ OPS DESK      │── work + decide ───▶ │ all rules    │
│ Next.js :3001 │◀── queue + events ── │ live here    │
└──────────────┘                      └──────────────┘
```

- **Both apps are screens.** Neither decides anything; the backend owns every rule.
- **`claim_events` is append-only** and is the single source for the customer
  timeline, the ops context panel, and the audit trail. One diary, two audiences
  (`visible_to_customer` + `actor: customer|ops|system`).
- **`backend/engine/` is pure** (no DB access): payout math (Part A) and the
  triage ladder R1–R8 + flags + notifications (Part B). Level 2 hardening
  happens inside the engine only.
- Everything tunable (statuses, transitions, doc checklists, depreciation
  table, credentials, SLA thresholds) lives in `backend/config.py`.

## API documentation

Base URL: `http://localhost:8000` — JSON in, JSON out. All timestamps IST, no
timezone suffix. `Authorization: Bearer <token>` required for ops actions.

| Method | Path | What it does |
|---|---|---|
| POST | `/api/auth/login` | `{email, password}` → `{token, role, name}` |
| POST | `/api/validate/policy` | `{policy_no, reg_no}` → verdict + policy details (not found / vehicle mismatch / expired / valid) |
| GET | `/api/garages` | All garages, network flag marks cashless ones |
| POST | `/api/claims` | Create a claim (seed-shape body), run triage → `{claim_id, status, flags, estimated_payable_inr, missing_documents, notifications}` |
| GET | `/api/claims` | Queue list. Filters: `status`, `claim_type`, `garage_id`, `policy_no`, `bookmarked`, `q`. Sort: `oldest` (default, = oldest in current status) / `newest` |
| GET | `/api/claims/{id}` | Full detail: claim + policy + garage + full event history |
| GET | `/api/claims/{id}/events` | Timeline; `?visible=customer` filters to customer-safe events |
| PATCH | `/api/claims/{id}/status` | **ops.** Validated transition + reason; `approved_amount_inr` required for payouts (prefilled from the estimate) |
| POST | `/api/claims/{id}/notes` | **ops.** Internal note (or customer-visible if flagged) |
| POST | `/api/claims/{id}/bookmark` | **ops.** Toggle bookmark |
| POST | `/api/claims/{id}/documents` | Attach documents → triage re-runs automatically |
| POST | `/api/claims/{id}/confirm` | Customer confirms past the NCB advisory (R6) |
| POST | `/api/admin/reset` | Wipe + reload the seed exactly |
| POST | `/api/admin/run-sla` | B5 job: reminders, auto-close, SLA breaches. `{"now": "..."}` |

Example — file a claim:

```bash
curl -X POST http://localhost:8000/api/claims -H "Content-Type: application/json" -d '{
  "policy_no": "MP-1001", "claim_type": "glass", "incident_date": "2026-11-15",
  "reported_at": "2026-12-10T09:00:00", "garage_id": "G-01",
  "description": "Rear windshield cracked by a falling branch.",
  "declarations": {"driver_had_valid_licence": true, "alcohol_involved": false,
                    "commercial_use": false, "cause": "collision"},
  "documents_submitted": ["RC"],
  "estimate": [{"item": "Rear windshield", "part_type": "glass", "amount_inr": 11000},
               {"item": "Labour", "part_type": "labour", "amount_inr": 1500}]
}'
# -> {"claim_id": "CL-0117", "status": "DOCS_PENDING", "flags": ["LATE_INTIMATION"], ...}
```

## Verified

- `backend/test_practice.py` — **7/7** practice claims match `practice_expected.json`
  exactly (run against `:8000`).
- `backend/test_smoke.py` — 31/31 endpoint, auth, validation, transition,
  re-triage and SLA checks.

## What's done / what's next

- [x] Level 1 backend — schema, seeding, auth, triage engine, all endpoints, SLA job
- [x] Level 1 customer app (wizard + timeline)
- [x] Level 1 ops desk (queue + claim workspace)
- [ ] Level 2 — automate the boring stuff (pass `check_practice.py`, scheduled SLA)
- [ ] Level 3 — agent
