"""Level 2 checks: outbox, required-now SLA, ops access.
API must be running on :8000. Wipes the DB."""

import json
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"
OPS = {"Authorization": "Bearer cd-ops-token"}
CUSTOMER = {"Authorization": "Bearer cd-customer-token"}


def call(method, path, payload=None, headers=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data, headers=headers or {}, method=method)
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode())
        except Exception:
            return e.code, {}


def check(name, cond, detail=""):
    print(("PASS  " if cond else "FAIL  ") + name + (f"   -> {detail}" if not cond else ""))
    return cond


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ok = True

    call("POST", "/api/admin/reset", {})
    s, r = call("GET", "/api/admin/notifications", headers=OPS)
    ok &= check("reset clears the outbox", s == 200 and r["notifications"] == [], r)

    s, r = call("POST", "/api/admin/run-sla", {})
    ok &= check("run-sla without 'now' rejected", s == 400, r)

    s, r = call("POST", "/api/admin/run-sla", {"now": "2026-12-12T18:00:00"})
    acts = {(a["claim_id"], a["action"]) for a in r.get("actions", [])}
    ok &= check("SLA rules at 2026-12-12T18:00 -> CL-0113 auto-closed",
                ("CL-0113", "AUTO_CLOSED") in acts, r)
    s, r = call("GET", "/api/admin/notifications?audience=customer", headers=OPS)
    ok &= check("AUTO_CLOSED notification -> customer outbox",
                any(n["template"] == "AUTO_CLOSED" and n["claim_id"] == "CL-0113"
                    for n in r["notifications"]), r)

    # SLA_BREACH goes to the ops lead: age CL-0115 (MANUAL_REVIEW since 12-10T09:00)
    s, r = call("POST", "/api/admin/run-sla", {"now": "2026-12-13T10:00:00"})
    acts = {(a["claim_id"], a["action"]) for a in r.get("actions", [])}
    ok &= check("CL-0115 breaches after 48h in MANUAL_REVIEW",
                ("CL-0115", "SLA_BREACH") in acts, r)
    s, r = call("GET", "/api/admin/notifications?audience=ops_lead", headers=OPS)
    ok &= check("SLA_BREACH notification -> ops_lead outbox",
                any(n["template"] == "SLA_BREACH" for n in r["notifications"]), r)

    # Claim creation writes an ACK outbox row
    claim = {
        "policy_no": "MP-1001", "claim_type": "glass", "incident_date": "2026-12-05",
        "reported_at": "2026-12-05T10:00:00", "garage_id": "G-01",
        "description": "test", "documents_submitted": ["RC"], "estimate": [],
    }
    call("POST", "/api/claims", claim)
    s, r = call("GET", "/api/admin/notifications?audience=customer", headers=OPS)
    ok &= check("new claim writes ACK + DOCS_MISSING outbox rows",
                any(n["template"] == "ACK" for n in r["notifications"])
                and any(n["template"] == "DOCS_MISSING" for n in r["notifications"]), r)

    s, r = call("GET", "/api/admin/notifications", headers=CUSTOMER)
    ok &= check("outbox view is ops-only (customer token -> 403)", s == 403, r)

    call("POST", "/api/admin/reset", {})
    print("\nLEVEL 2 OK" if ok else "\nSOMETHING FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
