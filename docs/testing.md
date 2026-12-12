# ClaimDesk — testing checklist

Backend must be on :8000 (`.\start.ps1` or `cd backend; .venv\Scripts\python.exe -m uvicorn main:app --port 8000`).

## Scripts

```powershell
# Level 2 contract check (7/7): each practice claim vs practice_expected.json
cd backend; .venv\Scripts\python.exe test_practice.py

# Endpoint smoke suite (31 checks): auth, validation, transitions, SLA
cd backend; .venv\Scripts\python.exe test_smoke.py
```

Note: both scripts call `POST /api/admin/reset` — they wipe working data. Run them,
then reset once more for a clean demo DB.

## Customer app (:3000) — manual flow1. `cd customer-app; npm install; npm run dev` → open http://localhost:3000
2. **Login** — prefilled creds sign in; wrong password shows an error
3. **File → Verify**: `MP-1001` / `KA-01-AB-1234` → green card (Arjun, i20, IDV ₹6.5L, zero-dep badge)
   - `MP-1005` / `DL-8C-JK-9090` → "policy has expired" (gated before the form)
   - `MP-1001` / `XX-00` → "registration doesn't match"
4. **Incident**: pick Accident, date within the covered window, description. Date input is clamped to policy dates
5. **Garage**: list loads from backend; Silk Board shows "Cashless ✓"; pick a non-network garage → Cashless disables
6. **Documents**: checklist shows RC / DRIVING LICENCE / REPAIR_ESTIMATE / PHOTOS; untick some → amber "we'll ask later" note
7. **Estimate**: add "Front bumper / plastic / 5000", total updates; tick "garage will add later" → lines clear
8. **Review + Submit** → result card: generated CL-01xx, status, estimated payout, missing docs → "Track my claim"
9. **Timeline (live)**: poll every 4s. Keep it open, then from an ops tool (or curl) add a note / change status → it appears without refresh
   - DOCS_PENDING claim → "Upload documents now" button → tick a doc → status + timeline update automatically (re-triage)
   - CUSTOMER_CONFIRMATION_PENDING claim → "proceed anyway" button → status flips to MANUAL_REVIEW

Handy pre-seeded claims to track: `CL-0111` (DOCS_PENDING), `CL-0115` (MANUAL_REVIEW),
`CL-0116` (SENIOR_REVIEW, HIGH_VALUE), `CL-0101` (SETTLED).

## Ops desk (:3001) — manual flow

1. `cd ops-app; npm install; npm run dev` → open http://localhost:3001 (ops creds prefilled; customer creds rejected)
2. **Queue**: loads all claims, sorted oldest-in-status first, refreshes every 4s
   - Filters: status dropdown, type dropdown, search box, bookmarked toggle
   - Flag badges per row (HIGH_VALUE, LATE_INTIMATION…), 🔖 appears on bookmarked rows
   - Click a row → claim workspace
3. **Workspace** — one screen: policy & vehicle, documents have/missing, estimate lines + payable, full event history (internal events tagged), status dropdown (only valid transitions offered), add note, bookmark toggle
4. **Realtime**: keep a claim open in ops + its timeline open in the customer app → note/status change appears on both within ~4s
5. **Status change**: try Approve from MANUAL_REVIEW (amount prefilled) → SETTLED; try moving a SETTLED claim → "Terminal status"; customer token gets 403
6. Suggested demo path: `CL-0115` (MANUAL_REVIEW, big estimate) → approve ₹33k → settle → watch customer timeline celebrate

## Quick curl snippets

```powershell
# login (ops)
curl.exe -s -X POST http://localhost:8000/api/auth/login -H "Content-Type: application/json" -d '{\"email\":\"ops@suredrive.in\",\"password\":\"ops123\"}'

# approve CL-0111 (ops token)
curl.exe -s -X PATCH http://localhost:8000/api/claims/CL-0111/status -H "Content-Type: application/json" -H "Authorization: Bearer cd-ops-token" -d '{\"status\":\"APPROVED\",\"reason\":\"docs verified\",\"approved_amount_inr\":16500}'

# run the SLA job at a fixed time
curl.exe -s -X POST http://localhost:8000/api/admin/run-sla -H "Content-Type: application/json" -d '{\"now\":\"2026-12-12T18:00:00\"}'
```

## Known design choices to keep in mind while testing

- Ops-only actions need the ops token; the customer token gets 403
- `SETTLED` / `REJECTED` are terminal; `AUTO_CLOSED` reopens if docs arrive (re-triage)
- The claim POST response is exactly the Level-2 contract shape — the app re-fetches via GET for the timeline
- Approve/settle uses `approved_amount_inr`; defaults to the engine estimate when omitted
