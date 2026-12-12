"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { STATUS_BADGE, TRANSITIONS } from "@/lib/ui";

export default function StatusDropdown({ claim, onDone }) {
  const [status, setStatus] = useState("");
  const [reason, setReason] = useState("");
  const [amount, setAmount] = useState(claim.approved_amount_inr ?? claim.estimated_payable_inr ?? 0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  const allowed = TRANSITIONS[claim.status] || [];
  const needsAmount = ["APPROVED", "SETTLED"].includes(status);

  const apply = async () => {
    if (!status) return;
    setBusy(true);
    setError(null);
    try {
      const body = { status, reason };
      if (needsAmount) body.approved_amount_inr = parseInt(amount) || 0;
      await api(`/api/claims/${claim.claim_id}/status`, {
        method: "PATCH",
        body: JSON.stringify(body),
      });
      setStatus("");
      setReason("");
      onDone?.();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="font-semibold">Move this claim</h3>
        <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${STATUS_BADGE[claim.status] || "bg-slate-100"}`}>
          {claim.status}
        </span>
      </div>

      {claim.status === "REJECT_RECOMMENDED" && (
        <p className="mb-3 rounded-xl bg-rose-50 px-3 py-2 text-xs text-rose-700">
          System recommends rejection. A human (you) must confirm — the customer is not told until you move it to REJECTED.
        </p>
      )}

      {allowed.length === 0 ? (
        <p className="text-sm text-slate-400">Terminal status — no moves allowed.</p>
      ) : (
        <>
          <select value={status} onChange={(e) => setStatus(e.target.value)}
            className="mb-2 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500">
            <option value="">Choose next status…</option>
            {allowed.map((s) => <option key={s}>{s}</option>)}
          </select>
          <input value={reason} onChange={(e) => setReason(e.target.value)}
            placeholder="Reason (appears on the customer timeline)"
            className="mb-2 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500" />
          {needsAmount && (
            <label className="mb-2 block text-sm">
              <span className="mb-1 block font-medium">Approved amount (₹)</span>
              <input type="number" value={amount} min="0"
                onChange={(e) => setAmount(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 outline-none focus:border-indigo-500" />
            </label>
          )}
          {error && <p className="mb-2 rounded-xl bg-rose-50 px-3 py-2 text-xs text-rose-700">{error}</p>}
          <button onClick={apply} disabled={!status || busy}
            className="w-full rounded-xl bg-indigo-600 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-40">
            {busy ? "Applying…" : "Apply status change"}
          </button>
          <p className="mt-2 text-[11px] text-slate-400">Backend validates every transition — invalid moves are refused.</p>
        </>
      )}
    </div>
  );
}
