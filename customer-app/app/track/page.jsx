"use client";

import { useState } from "react";
import Link from "next/link";
import { api, useAuth } from "@/lib/api";

const BADGES = {
  DOCS_PENDING: "bg-amber-100 text-amber-700",
  MANUAL_REVIEW: "bg-sky-100 text-sky-700",
  SENIOR_REVIEW: "bg-indigo-100 text-indigo-700",
  CUSTOMER_CONFIRMATION_PENDING: "bg-violet-100 text-violet-700",
  FAST_TRACK_APPROVED: "bg-emerald-100 text-emerald-700",
  APPROVED: "bg-emerald-100 text-emerald-700",
  SETTLED: "bg-emerald-200 text-emerald-800",
  REJECTED: "bg-rose-100 text-rose-700",
  AUTO_CLOSED: "bg-slate-200 text-slate-600",
  REJECT_RECOMMENDED: "bg-slate-200 text-slate-600",
};

export default function Track() {
  useAuth();
  const [query, setQuery] = useState("");
  const [claims, setClaims] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const search = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setClaims(null);
    const q = query.trim();
    if (!q) return setBusy(false);
    try {
      // Claim ID -> straight to its timeline; otherwise treat it as a policy number.
      const isClaimId = /^(CL|PC)-/i.test(q);
      if (isClaimId) {
        window.location.href = `/claim/${q.toUpperCase()}`;
      } else {
        const r = await api(`/api/claims?policy_no=${encodeURIComponent(q.toUpperCase())}`);
        setClaims(r.claims);
        if (r.claims.length === 0) setError("No claims found for that policy number.");
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <h1 className="mb-1 text-xl font-bold">Track your claim</h1>
      <p className="mb-4 text-sm text-slate-600">
        Enter your claim reference (CL-0117) or policy number (MP-1001).
      </p>

      <form onSubmit={search} className="mb-6 flex gap-2">
        <input value={query} onChange={(e) => setQuery(e.target.value)}
          placeholder="CL-0117 or MP-1001"
          className="flex-1 rounded-xl border border-slate-300 px-3 py-2.5 outline-none focus:border-indigo-500" />
        <button type="submit" disabled={busy}
          className="rounded-xl bg-indigo-600 px-5 font-semibold text-white hover:bg-indigo-700 disabled:opacity-50">
          {busy ? "…" : "Find"}
        </button>
      </form>

      {error && <p className="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{error}</p>}

      {claims?.length > 0 && (
        <div className="space-y-2">
          {claims.map((c) => (
            <Link key={c.claim_id} href={`/claim/${c.claim_id}`}
              className="block rounded-2xl border border-slate-200 bg-white p-4 shadow-sm hover:border-indigo-300">
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-semibold">{c.claim_id}</p>
                  <p className="text-xs text-slate-500">
                    {c.claim_type} · {c.incident_date} · {c.garage_name}
                  </p>
                </div>
                <div className="text-right">
                  <span className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${BADGES[c.status] || "bg-slate-100 text-slate-600"}`}>
                    {c.status}
                  </span>
                  <p className="mt-1 text-xs text-slate-500">₹{(c.amount_inr || 0).toLocaleString("en-IN")}</p>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
