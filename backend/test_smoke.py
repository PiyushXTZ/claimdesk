"""Smoke test: exercises every endpoint once, in demo order.

Server must be running on :8000. Wipes the DB (calls reset), so run it
against a throwaway session, then reset again when done.
"""

import json
import os
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"
OPS = {"Authorization": "Bearer cd-ops-token"}
CUSTOMER = {"Authorization": "Bearer cd-customer-token"}
HERE = os.path.dirname(os.path.abspath(__file__))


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
    mark = "PASS" if cond else "FAIL"
    print(f"{mark}  {name}" + (f"   -> {detail}" if not cond and detail else ""))
    return cond


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ok = True

    # 1. reset
    s, r = call("POST", "/api/admin/reset", {})
    ok &= check("reset seeds 12 policies / 11 garages / 13 claims",
                r.get("policies") == 12 and r.get("garages") == 11 and r.get("claims") == 13, r)

    # 2. auth
    s, r = call("POST", "/api/auth/login", {"email": "ops@suredrive.in", "password": "ops123"})
    ok &= check("ops login", s == 200 and r.get("role") == "ops", r)
    s, r = call("POST", "/api/auth/login", {"email": "customer@suredrive.in", "password": "wrong"})
    ok &= check("bad login rejected", s == 401)

    # 3. validate policy
    s, r = call("POST", "/api/validate/policy", {"policy_no": "MP-1001", "reg_no": "KA-01-AB-1234"})
    ok &= check("valid policy (Arjun, i20)", r.get("valid") is True and r["policy"]["holder_first_name"] == "Arjun", r)
    s, r = call("POST", "/api/validate/policy", {"policy_no": "MP-1001", "reg_no": "XX-00"})
    ok &= check("vehicle mismatch caught", r.get("reason") == "VEHICLE_MISMATCH")
    s, r = call("POST", "/api/validate/policy", {"policy_no": "MP-1005", "reg_no": "DL-8C-JK-9090"})
    ok &= check("expired policy caught (MP-1005)", r.get("reason") == "POLICY_EXPIRED")
    s, r = call("POST", "/api/validate/policy", {"policy_no": "MP-9999", "reg_no": "x"})
    ok &= check("unknown policy caught", r.get("reason") == "POLICY_NOT_FOUND")

    # 4. create a claim without claim_id -> generated, R6 -> CUSTOMER_CONFIRMATION_PENDING
    claim = {
        "policy_no": "MP-1011", "claim_type": "glass", "incident_date": "2026-10-25",
        "reported_at": "2026-10-25T09:30:00", "garage_id": "G-10",
        "description": "Small crack in the windshield from a stone.",
        "declarations": {"driver_had_valid_licence": True, "alcohol_involved": False,
                         "commercial_use": False, "cause": "collision"},
        "documents_submitted": ["RC", "PHOTOS", "REPAIR_ESTIMATE"],
        "estimate": [{"item": "Windshield", "part_type": "glass", "amount_inr": 3500},
                     {"item": "Labour", "part_type": "labour", "amount_inr": 800}],
    }
    s, r = call("POST", "/api/claims", claim)
    new_id = r.get("claim_id", "")
    ok &= check("claim id generated (CL-0117)", new_id == "CL-0117", r)
    ok &= check("R6 -> CUSTOMER_CONFIRMATION_PENDING with NCB_ADVISORY",
                r.get("status") == "CUSTOMER_CONFIRMATION_PENDING" and r.get("flags") == ["NCB_ADVISORY"]
                and r.get("estimated_payable_inr") == 3300, r)
    s, r = call("POST", "/api/claims", {**claim, "claim_id": "CL-0117"})
    ok &= check("duplicate claim_id rejected", s == 409)

    # 5. list + filters
    s, r = call("GET", "/api/claims?status=DOCS_PENDING")
    ids = [c["claim_id"] for c in r.get("claims", [])]
    ok &= check("DOCS_PENDING filter", set(ids) == {"CL-0111", "CL-0112", "CL-0113", "CL-0114"}, ids)
    s, r = call("GET", "/api/claims?q=coconut")
    ok &= check("search 'coconut' finds CL-0114",
                len(r.get("claims", [])) == 1 and r["claims"][0]["claim_id"] == "CL-0114")
    s, r = call("GET", "/api/claims?policy_no=MP-1011")
    ok &= check("policy filter (MP-1011: CL-0110 + CL-0117)",
                {c["claim_id"] for c in r.get("claims", [])} == {"CL-0110", "CL-0117"})
    s, r = call("GET", "/api/claims")
    first = r["claims"][0]
    ok &= check("list sorted oldest-first (CL-0101 first)", first["claim_id"] == "CL-0101")
    ok &= check("list rows carry holder/garage/amount",
                first.get("holder_first_name") == "Priyanka" and first.get("garage_name") == "Salt Lake Garage"
                and first.get("amount_inr") == 18000)

    # 6. detail
    s, r = call("GET", "/api/claims/CL-0116")
    ok &= check("detail joins policy+garage+events",
                r["claim"]["claim_id"] == "CL-0116" and r["policy"]["vehicle"]["make_model"] == "Maruti Baleno"
                and r["garage"]["name"] == "Silk Board Motors" and len(r["events"]) >= 3, list(r.keys()))
    ok &= check("theft claim shows HIGH_VALUE flag", r["claim"]["flags"] == ["HIGH_VALUE"])

    # 7. customer timeline hides ops-only events
    s, r = call("GET", f"/api/claims/{new_id}/events?visible=customer")
    types = {e["type"] for e in r["events"]}
    ok &= check("customer timeline: ACK + STATUS visible, reject reasons hidden",
                "ACK" in types and all(e["visible_to_customer"] for e in r["events"]), r["events"])

    # 8. status change rules
    s, r = call("PATCH", "/api/claims/CL-0111/status",
                {"status": "APPROVED", "reason": "oops"}, headers=CUSTOMER)
    ok &= check("customer token cannot change status", s == 403, r)
    s, r = call("PATCH", "/api/claims/CL-0101/status",
                {"status": "MANUAL_REVIEW", "reason": "reopen"}, headers=OPS)
    ok &= check("terminal SETTLED claim cannot move", s == 400, r)
    s, r = call("PATCH", "/api/claims/CL-0111/status",
                {"status": "APPROVED", "reason": "docs verified"}, headers=OPS)
    ok &= check("DOCS_PENDING -> APPROVED sets approved amount",
                s == 200 and r["claim"]["status"] == "APPROVED" and r["claim"]["approved_amount_inr"] == 16500, r)
    s, r = call("PATCH", "/api/claims/CL-0111/status", {"status": "SETTLED", "reason": "paid"}, headers=OPS)
    ok &= check("APPROVED -> SETTLED ok", s == 200 and r["claim"]["status"] == "SETTLED")

    # 9. notes + bookmark
    s, r = call("POST", "/api/claims/CL-0115/notes", {"note": "Customer called, sending photos by evening."}, headers=OPS)
    ok &= check("ops note stored invisible to customer", s == 200 and r.get("visible_to_customer") is False)
    s, r = call("GET", "/api/claims/CL-0115/events?visible=customer")
    ok &= check("note hidden from customer timeline", all(e["type"] != "NOTE_ADDED" for e in r["events"]))
    s, r = call("POST", "/api/claims/CL-0115/bookmark", headers=OPS)
    ok &= check("bookmark on", r.get("bookmarked") is True)
    s, r = call("GET", "/api/claims?bookmarked=true")
    ok &= check("bookmark filter", [c["claim_id"] for c in r["claims"]] == ["CL-0115"])
    s, r = call("POST", "/api/claims/CL-0115/bookmark", headers=OPS)
    ok &= check("bookmark toggles off", r.get("bookmarked") is False)

    # 10. documents -> re-triage (CL-0112: glass, docs complete, but 25 days late)
    s, r = call("POST", "/api/claims/CL-0112/documents", {"documents": ["PHOTOS", "REPAIR_ESTIMATE"]})
    ok &= check("docs added -> re-triage (LATE_INTIMATION -> MANUAL_REVIEW)",
                r.get("status") == "MANUAL_REVIEW" and r.get("missing_documents") == []
                and r.get("estimated_payable_inr") == 11500, r)

    # 11. confirm past NCB advisory
    s, r = call("POST", f"/api/claims/{new_id}/confirm")
    ok &= check("customer confirm -> MANUAL_REVIEW", s == 200 and r["claim"]["status"] == "MANUAL_REVIEW", r)

    # 12. SLA job
    s, r = call("POST", "/api/admin/run-sla", {"now": "2026-12-12T18:00:00"})
    acts = {(a["claim_id"], a["action"]) for a in r.get("actions", [])}
    ok &= check("SLA auto-closes CL-0113 (3 reminders, 22 days)",
                ("CL-0113", "AUTO_CLOSED") in acts, r)
    ok &= check("no spurious SLA actions", all(a[1] in ("AUTO_CLOSED", "REMINDER_SENT", "SLA_BREACH") for a in acts), acts)

    # 13. reset again to leave a clean demo DB
    call("POST", "/api/admin/reset", {})

    print("\nALL GOOD" if ok else "\nSOMETHING FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
