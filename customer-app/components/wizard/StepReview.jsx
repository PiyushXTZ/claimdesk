"use client";

import { useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";

const STATUS_TONE = {
  FAST_TRACK_APPROVED: { emoji: "🎉", text: "Fast-track approved!", tone: "bg-emerald-50 text-emerald-700" },
  DOCS_PENDING: { emoji: "📄", text: "Received — we need some documents", tone: "bg-amber-50 text-amber-700" },
  MANUAL_REVIEW: { emoji: "👀", text: "Received — in review with our team", tone: "bg-sky-50 text-sky-700" },
  SENIOR_REVIEW: { emoji: "🧐", text: "Received — senior review (high value)", tone: "bg-indigo-50 text-indigo-700" },
  CUSTOMER_CONFIRMATION_PENDING: { emoji: "💡", text: "Received — needs your confirmation", tone: "bg-violet-50 text-violet-700" },
  REJECT_RECOMMENDED: { emoji: "⚠️", text: "Received — flagged for review", tone: "bg-rose-50 text-rose-700" },
};

export default function StepReview({ data, set, back }) {
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const p = data.policy;

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      const r = await api("/api/claims", {
        method: "POST",
        body: JSON.stringify({
          policy_no: p.policy_no,
          claim_type: data.claim_type,
          incident_date: data.incident_date,
          reported_at: new Date().toISOString().slice(0, 19),
          garage_id: data.garage.garage_id,
          description: data.description,
          declarations: {
            driver_had_valid_licence: true,
            alcohol_involved: false,
            commercial_use: false,
            cause: "collision",
          },
          documents_submitted: data.documents_submitted,
          estimate: data.estimate,
        }),
      });
      setResult(r);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  if (result) {
    const tone = STATUS_TONE[result.status] || STATUS_TONE.MANUAL_REVIEW;
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-6 text-center shadow-sm">
        <div className="mx-auto mb-3 flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500 to-emerald-500 text-3xl">
          {tone.emoji}
        </div>
        <h2 className="text-lg font-bold">{tone.text}</h2>
        <p className="mt-1 text-sm text-slate-500">Reference <b>{result.claim_id}</b> — keep this to track your claim.</p>

        <div className="mt-4 space-y-2 text-sm">
          <div className={`rounded-xl px-3 py-2 ${tone.tone}`}>{result.status}</div>
          {result.status !== "REJECT_RECOMMENDED" && (
            <div className="flex justify-between rounded-xl bg-slate-50 px-3 py-2">
              <span>Estimated payout</span>
              <b>₹{result.estimated_payable_inr.toLocaleString("en-IN")}</b>
            </div>
          )}
          {result.missing_documents.length > 0 && (
            <div className="rounded-xl bg-amber-50 px-3 py-2 text-left text-amber-700">
              We&apos;ll need: {result.missing_documents.join(", ")}
            </div>
          )}
          {result.flags.length > 0 && (
            <div className="rounded-xl bg-slate-50 px-3 py-2 text-xs text-slate-500">
              Flags: {result.flags.join(", ")}
            </div>
          )}
        </div>

        <Link href={`/claim/${result.claim_id}`}
          className="mt-5 block rounded-xl bg-indigo-600 py-3 font-semibold text-white hover:bg-indigo-700">
          Track my claim live →
        </Link>
      </div>
    );
  }

  const rows = [
    ["Policy", `${p.policy_no} · ${p.holder_first_name}`],
    ["Car", `${p.vehicle.make_model} (${p.vehicle.reg_no})`],
    ["Incident", `${data.claim_type} on ${data.incident_date}`],
    ["Garage", `${data.garage.name} (${data.payment_method})`],
    ["Documents ready", data.documents_submitted.length ? data.documents_submitted.join(", ") : "none yet"],
    ["Estimate", data.garage_later ? "garage will add later" : `${data.estimate.length} item(s), ₹${data.estimate.reduce((s, l) => s + (parseInt(l.amount_inr) || 0), 0).toLocaleString("en-IN")}`],
  ];

  return (
    <div>
      <div className="mb-5 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
        {rows.map(([label, value], i) => (
          <div key={label} className={`flex justify-between gap-4 px-4 py-3 text-sm ${i % 2 ? "bg-slate-50" : ""}`}>
            <span className="shrink-0 text-slate-500">{label}</span>
            <span className="text-right font-medium">{value}</span>
          </div>
        ))}
      </div>

      <p className="mb-4 text-xs text-slate-500">
        Your estimated payout is calculated on submission — depreciation, deductible and IDV all applied —
        so there are no surprises at the end.
      </p>

      {error && <p className="mb-3 rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{error}</p>}

      <div className="flex gap-3">
        <button onClick={back} disabled={busy}
          className="flex-1 rounded-xl border border-slate-300 bg-white py-3 font-semibold">Back</button>
        <button onClick={submit} disabled={busy}
          className="flex-[2] rounded-xl bg-indigo-600 py-3 font-semibold text-white hover:bg-indigo-700 disabled:opacity-50">
          {busy ? "Submitting…" : "Submit claim"}
        </button>
      </div>
    </div>
  );
}
