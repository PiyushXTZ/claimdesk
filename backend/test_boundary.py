"""Boundary checks for the SLA rules (run with API on :8000, wipes DB).

Rules under test, exactly at the edge:
  reminder   : >= 72h since last reminder, < 3 sent   (71h59m -> no, 72h -> yes)
  auto-close : 3 sent and >= 15 days in status        (14d23h -> no, 15d -> yes)
  breach     : > 48h in review status                 (48h -> no, 48h01m -> yes)
"""
import json
import sys
import urllib.request
from datetime import datetime, timedelta

BASE = "http://127.0.0.1:8000"


def call(method, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode())


def check(name, cond, detail=""):
    print(("PASS  " if cond else "FAIL  ") + name + ("" if cond else f"   -> {detail}"))
    return cond


def actions(now):
    return {(a["claim_id"], a["action"]) for a in call("POST", "/api/admin/run-sla", {"now": now})["actions"]}


def ts(s):
    return datetime.fromisoformat(s)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ok = True

    # --- reminder boundary: a DOCS_PENDING claim with < 3 reminders ---
    call("POST", "/api/admin/reset", {})
    ids = [x["claim_id"] for x in call("GET", "/api/claims?status=DOCS_PENDING")["claims"]]
    c = next(call("GET", f"/api/claims/{i}")["claim"] for i in ids
             if (call("GET", f"/api/claims/{i}")["claim"]["reminders_sent"] or 0) < 3)
    ref = c["last_reminder_at"] or c["status_updated_at"]
    just_under = (ts(ref) + timedelta(hours=71, minutes=59)).strftime("%Y-%m-%dT%H:%M:%S")
    exact = (ts(ref) + timedelta(hours=72)).strftime("%Y-%m-%dT%H:%M:%S")
    ok &= check(f"{c['claim_id']}: 71h59m -> no reminder", (c["claim_id"], "REMINDER_SENT") not in actions(just_under))
    ok &= check(f"{c['claim_id']}: exactly 72h -> reminder ('at least 72h')", (c["claim_id"], "REMINDER_SENT") in actions(exact))

    # --- auto-close boundary: a DOCS_PENDING claim with 3 reminders ---
    call("POST", "/api/admin/reset", {})
    ids = [x["claim_id"] for x in call("GET", "/api/claims?status=DOCS_PENDING")["claims"]]
    c = next(call("GET", f"/api/claims/{i}")["claim"] for i in ids
             if (call("GET", f"/api/claims/{i}")["claim"]["reminders_sent"] or 0) >= 3)
    upd = c["status_updated_at"]
    just_under = (ts(upd) + timedelta(days=14, hours=23, minutes=59)).strftime("%Y-%m-%dT%H:%M:%S")
    exact = (ts(upd) + timedelta(days=15)).strftime("%Y-%m-%dT%H:%M:%S")
    ok &= check(f"{c['claim_id']}: 14d23h59m -> no auto-close", (c["claim_id"], "AUTO_CLOSED") not in actions(just_under))
    ok &= check(f"{c['claim_id']}: exactly 15d -> auto-close ('at least 15 days')", (c["claim_id"], "AUTO_CLOSED") in actions(exact))

    # --- breach boundary: a MANUAL/SENIOR_REVIEW claim ---
    call("POST", "/api/admin/reset", {})
    claims = call("GET", "/api/claims?status=MANUAL_REVIEW")["claims"] \
        or call("GET", "/api/claims?status=SENIOR_REVIEW")["claims"]
    c = claims[0]
    upd = c["status_updated_at"]
    exact = (ts(upd) + timedelta(hours=48)).strftime("%Y-%m-%dT%H:%M:%S")
    just_over = (ts(upd) + timedelta(hours=48, minutes=1)).strftime("%Y-%m-%dT%H:%M:%S")
    ok &= check(f"{c['claim_id']}: exactly 48h -> no breach", (c["claim_id"], "SLA_BREACH") not in actions(exact))
    ok &= check(f"{c['claim_id']}: 48h01m -> breach ('more than 48h')", (c["claim_id"], "SLA_BREACH") in actions(just_over))

    # --- no-claim-id sanity: run-sla response shape is exactly the contract ---
    r = call("POST", "/api/admin/run-sla", {"now": "2026-12-12T18:00:00"})
    ok &= check("response is {actions:[{claim_id, action}]}", all(set(a) == {"claim_id", "action"} for a in r["actions"]), r)

    call("POST", "/api/admin/reset", {})
    print("\nBOUNDARY OK" if ok else "\nSOMETHING FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
