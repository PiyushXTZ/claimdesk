"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { api, useAuth, usePolling } from "@/lib/api";
import { FLAG_BADGE, PRIORITY_COLORS, ageSince, inr } from "@/lib/ui";
import StatusDropdown from "@/components/StatusDropdown";
import EventHistory from "@/components/EventHistory";

export default function ClaimWorkspace() {
  useAuth();
  const { claimId } = useParams();
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const [noteVisible, setNoteVisible] = useState(false);
  const [noteError, setNoteError] = useState(null);

  const { data } = usePolling(() => api(`/api/claims/${claimId}`), 4000);

  if (!data) return <p className="text-sm text-slate-500">Loading…</p>;
  if (!data.claim) return <p className="text-sm text-rose-600">Claim not found. <Link href="/queue" className="underline">Back to queue</Link></p>;

  const { claim, policy, garage, events } = data;
  const payable = claim.approved_amount_inr ?? claim.estimated_payable_inr;
  const gross = (claim.estimate || []).reduce((s, l) => s + (l.amount_inr || 0), 0);

  const toggleBookmark = async () => {
    setBusy(true);
    try { await api(`/api/claims/${claimId}/bookmark`, { method: "POST", body: JSON.stringify({}) }); }
    finally { setBusy(false); }
  };

  const addNote = async () => {
    if (!note.trim()) return;
    setBusy(true);
    setNoteError(null);
    try {
      await api(`/api/claims/${claimId}/notes`, {
        method: "POST",
        body: JSON.stringify({ note: note.trim(), visible_to_customer: noteVisible }),
      });
      setNote("");
    } catch (e) {
      setNoteError(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-center gap-3">
        <Link href="/queue" className="text-sm text-slate-500 hover:text-indigo-600">← Queue</Link>
        <h1 className="text-xl font-bold">{claim.claim_id}</h1>
        <span className="text-sm text-slate-500">
          {policy.holder_first_name} · {policy.vehicle.make_model} · {policy.vehicle.reg_no}
        </span>
        <span className="text-xs text-slate-400">{ageSince(claim.status_updated_at)}</span>
        <button onClick={toggleBookmark} disabled={busy}
          className={`ml-auto rounded-xl px-3 py-1.5 text-sm font-medium ${
            claim.bookmarked ? "bg-amber-500 text-white" : "border border-slate-300 bg-white text-slate-600"
          }`}>
          {claim.bookmarked ? "🔖 Bookmarked" : "🔖 Bookmark"}
        </button>
      </div>

      {(claim.flags || []).length > 0 && (
        <div className="mb-4 flex flex-wrap gap-1.5">
          {claim.flags.map((f) => (
            <span key={f} className={`rounded-lg px-2 py-1 text-xs font-semibold ${FLAG_BADGE[f] || "bg-slate-200 text-slate-600"}`}>
              {f.replace(/_/g, " ")}
            </span>
          ))}
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-3">
        {/* left column: context */}
        <div className="space-y-4 lg:col-span-2">
          {/* policy + vehicle */}
          <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <h3 className="mb-3 font-semibold">Policy & vehicle</h3>
            <div className="grid grid-cols-2 gap-3 text-sm md:grid-cols-3">
              <Info label="Policy" value={policy.policy_no} />
              <Info label="Holder" value={`${policy.holder_first_name} · ${policy.city}`} />
              <Info label="Covered period" value={`${policy.start_date} → ${policy.end_date}`} />
              <Info label="Vehicle" value={`${policy.vehicle.make_model} (${policy.vehicle.reg_no})`} />
              <Info label="IDV" value={inr(policy.idv_inr)} />
              <Info label="Zero-dep" value={policy.zero_dep_addon ? "Yes" : "No"} />
              <Info label="NCB" value={`${policy.ncb_percent}% · ${inr(policy.ncb_at_stake_inr)} at stake`} />
              <Info label="Garage" value={`${garage.name} ${garage.network ? "(network)" : "(non-network)"}`} />
              <Info label="Reported" value={`${claim.reported_at} · incident ${claim.incident_date}`} />
            </div>
            <p className="mt-3 rounded-xl bg-slate-50 p-2.5 text-xs text-slate-600">“{claim.description}”</p>
          </section>

          {/* documents */}
          <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <h3 className="mb-3 font-semibold">Documents</h3>
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div>
                <p className="mb-1.5 text-xs font-semibold uppercase text-emerald-600">Have</p>
                {(claim.documents_submitted || []).map((d) => (
                  <p key={d} className="rounded-lg bg-emerald-50 px-2 py-1 text-emerald-700">✓ {d.replace(/_/g, " ")}</p>
                ))}
                {!claim.documents_submitted?.length && <p className="text-slate-400">none</p>}
              </div>
              <div>
                <p className="mb-1.5 text-xs font-semibold uppercase text-amber-600">Missing</p>
                {(claim.missing_documents || []).map((d) => (
                  <p key={d} className="rounded-lg bg-amber-50 px-2 py-1 text-amber-700">• {d.replace(/_/g, " ")}</p>
                ))}
                {!claim.missing_documents?.length && <p className="text-slate-400">none</p>}
              </div>
            </div>
          </section>

          {/* estimate */}
          <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <h3 className="mb-3 font-semibold">Repair estimate</h3>
            {claim.estimate?.length ? (
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-100 text-left text-xs uppercase text-slate-400">
                    <th className="py-1.5">Item</th><th>Part type</th><th className="text-right">Amount</th>
                  </tr>
                </thead>
                <tbody>
                  {claim.estimate.map((l, i) => (
                    <tr key={i} className="border-b border-slate-50 last:border-0">
                      <td className="py-1.5">{l.item}</td>
                      <td className="capitalize">{l.part_type}</td>
                      <td className="text-right font-medium">{inr(l.amount_inr)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <p className="text-sm text-slate-400">Garage estimate not added yet.</p>
            )}
            <div className="mt-3 flex flex-wrap justify-end gap-4 border-t border-slate-100 pt-2 text-sm">
              <span className="text-slate-500">Gross: <b>{inr(gross)}</b></span>
              <span className="text-slate-500">
                {claim.approved_amount_inr != null ? "Approved:" : "Estimated payable:"}
                <b className="text-emerald-600"> {inr(payable)}</b>
              </span>
              <span className="text-slate-400">Reminders sent: {claim.reminders_sent}</span>
            </div>
          </section>

          {/* event history */}
          <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <h3 className="mb-3 font-semibold">
              Full event history
              <span className="ml-2 inline-block h-2 w-2 animate-pulse rounded-full bg-emerald-500 align-middle" />
            </h3>
            <EventHistory events={events} />
          </section>
        </div>

        {/* right column: actions */}
        <div className="space-y-4">
          {claim.priority && (
            <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="mb-2 flex items-center justify-between">
                <h3 className="font-semibold">Priority</h3>
                <span className={`rounded-lg px-2 py-0.5 text-xs font-bold ${PRIORITY_COLORS[claim.priority.label] || "bg-slate-100"}`}>
                  {claim.priority.label} · {claim.priority.score}/100
                </span>
              </div>
              <table className="w-full text-sm">
                <tbody>
                  {claim.priority.breakdown.map((b) => (
                    <tr key={b.factor} className="border-b border-slate-50 last:border-0">
                      <td className="py-1.5">{b.factor}</td>
                      <td className="py-1.5 text-xs text-slate-400">{b.detail}</td>
                      <td className="py-1.5 text-right font-semibold">+{b.points}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {(claim.priority.reasons || []).length > 0 && (
                <p className="mt-2 text-xs text-slate-500">Why: {claim.priority.reasons.join(", ")}</p>
              )}
            </section>
          )}

          <StatusDropdown claim={claim} />

          <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <h3 className="mb-2 font-semibold">Add note</h3>
            <textarea value={note} onChange={(e) => setNote(e.target.value)} rows={3}
              placeholder="Internal context for the team…"
              className="mb-2 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500" />
            <label className="mb-2 flex cursor-pointer items-center gap-2 text-xs text-slate-600">
              <input type="checkbox" checked={noteVisible} onChange={(e) => setNoteVisible(e.target.checked)}
                className="h-4 w-4 accent-indigo-600" />
              Visible to the customer (appears on their timeline)
            </label>
            {noteError && <p className="mb-2 text-xs text-rose-600">{noteError}</p>}
            <button onClick={addNote} disabled={busy || !note.trim()}
              className="w-full rounded-xl bg-slate-800 py-2.5 text-sm font-semibold text-white hover:bg-slate-900 disabled:opacity-40">
              Save note
            </button>
          </section>
        </div>
      </div>
    </div>
  );
}

function Info({ label, value }) {
  return (
    <div>
      <p className="text-xs text-slate-400">{label}</p>
      <p className="font-medium">{value}</p>
    </div>
  );
}
