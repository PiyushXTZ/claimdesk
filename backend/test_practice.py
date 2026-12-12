"""Practice check: each practice claim runs against a freshly reset database
(per docs/practice_expected.json note) and the response is diffed exactly.

Run the server first:  uvicorn main:app --port 8000
Then:                  python test_practice.py
"""

import json
import os
import sys
import urllib.request

BASE = "http://127.0.0.1:8000"
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))


def post(path, payload):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    with open(os.path.join(DATA, "practice_claims.json"), encoding="utf-8") as f:
        claims = json.load(f)["claims"]
    with open(os.path.join(DATA, "practice_expected.json"), encoding="utf-8") as f:
        expected = json.load(f)["expected"]

    keys = ["claim_id", "status", "flags", "estimated_payable_inr", "missing_documents", "notifications"]
    passed = 0
    for claim, exp in zip(claims, expected):
        post("/api/admin/reset", {})
        got = post("/api/claims", claim)
        diffs = [(k, exp[k], got.get(k)) for k in keys if got.get(k) != exp[k]]
        if not diffs:
            passed += 1
            print(f"PASS {exp['claim_id']}: {exp['status']}  \u20b9{exp['estimated_payable_inr']}")
        else:
            print(f"FAIL {exp['claim_id']}")
            for k, want, got_v in diffs:
                print(f"      {k}: expected {want!r}, got {got_v!r}")

    print(f"\n{passed}/{len(expected)} passed")
    sys.exit(0 if passed == len(expected) else 1)


if __name__ == "__main__":
    main()
