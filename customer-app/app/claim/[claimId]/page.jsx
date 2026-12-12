"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { api, useAuth, usePolling } from "@/lib/api";
import Timeline from "@/components/Timeline";

const STATUS_HEAD = {
  DOCS_PENDING: { label: "We need something from you", tone: "bg-amber-500" },
  MANUAL_REVIEW: { label: "In review with our team", tone: "bg-sky-500" },
  SENIOR_REVIEW: { label: "Senior review — complex or high value", tone: "bg-indigo-500" },
  CUSTOMER_CONFIRMATION_PENDING: { label: "Needs your confirmation", tone: "bg-violet-500" },
  FAST_TRACK_APPROVED: { label: "Fast-track approved 🎉", tone: "bg-emerald-500" },
  APPROVED: { label: "Approved 🎉", tone: "bg-emerald-500" },
  SETTLED: { label: "Settled — money sent 💸", tone: "bg-emerald-600" },
  REJECTED: { label: "Rejected", tone: "bg-rose-500" },
  AUTO_CLOSED: { label: "Auto-closed (documents not received)", tone: "bg-slate-500" },
  REJECT_RECOMMENDED: { label: "In review with our team", tone: "bg-sky-500" },
};

export default function ClaimTimeline() {
  useAuth();
  const { claimId } = useParams();
  const [busy, setBusy] = useState(false);
  const [docPick, setDocPick] = useState(null); // modal state

  const { data } = usePolling(
    () => api(`/api/claims/${claimId}`).catch(() => api(`/api/claims/${claimId}`)),
    4000
  );

  if (!data) return <p className="text-sm text-slate-500">Loading your claim…</p>;
  if (data.error || !data.claim) return <p className="text-sm text-rose-600">Claim not found.</p>;

  const { claim, events } = data;
  const visible = events.filter((e) => e.visible_to_customer);
  const head = STATUS_HEAD[claim.status] || { label: claim.status, tone: "bg-slate-500" };
  const amount = claim.approved_amount_inr ?? claim.estimated_payable_inr;
  const missing = claim.missing_documents || [];

  const confirm = async () => {
    setBusy(true);
    try {
      await api(`/api/claims/${claimId}/confirm`, { method: "POST", body: JSON.stringify({}) });
    } finally {
      setBusy(false);
    }
  };

  const sendDocs = async () => {
    setBusy(true);
    try {
      await api(`/api/claims/${claimId}/documents`, {
        method: "POST",
        body: JSON.stringify({ documents: docPick }),
      });
      setDocPick(null);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      {/* status hero */}
      <div className={`mb-5 rounded-2xl ${head.tone} p-5 text-white shadow-sm`}>
        <p className="text-xs uppercase tracking-wide opacity-80">{claim.claim_id}</p>
        <h1 className="mt-1 text-xl font-bold">{head.label}</h1>
        {claim.status !== "REJECT_RECOMMENDED" && amount != null && (
          <p className="mt-2 text-sm opacity-90">
            {["APPROVED", "SETTLED", "FAST_TRACK_APPROVED"].includes(claim.status) ? "Amount" : "Estimated payout"}:{" "}
            <b>₹{amount.toLocaleString("en-IN")}</b>
          </p>
        )}
      </div>

      {/* customer actions */}
      <div className="mb-5 space-y-2">
        {claim.status === "CUSTOMER_CONFIRMATION_PENDING" && (
          <button onClick={confirm} disabled={busy}
            className="w-full rounded-xl bg-violet-600 py-3 font-semibold text-white hover:bg-violet-700 disabled:opacity-50">
            I understand the NCB impact — proceed with my claim
          </button>
        )}
        {(claim.status === "DOCS_PENDING" || claim.status === "AUTO_CLOSED") && missing.length > 0 && (
          <button onClick={() => setDocPick(missing.filter((d) => true))}
            className="w-full rounded-xl bg-amber-500 py-3 font-semibold text-white hover:bg-amber-600">
            Upload documents now ({missing.length} needed)
          </button>
        )}
      </div>

      {/* doc upload modal */}
      {docPick && (
        <div className="mb-5 rounded-2xl border border-amber-200 bg-amber-50 p-4">
          <p className="mb-2 text-sm font-medium text-amber-800">Which do you have ready?</p>
          <div className="space-y-1.5">
            {docPick.map((doc) => (
              <label key={doc} className="flex cursor-pointer items-center gap-2 text-sm text-slate-800">
                <input type="checkbox" defaultChecked
                  onChange={(e) =>
                    setDocPick((prev) =>
                      e.target.checked ? [...new Set([...prev, doc])] : prev.filter((d) => d !== doc)
                    )
                  }
                  className="h-4 w-4 accent-amber-600" />
                {doc.replace(/_/g, " ")}
              </label>
            ))}
          </div>
          <div className="mt-3 flex gap-2">
            <button onClick={() => setDocPick(null)}
              className="flex-1 rounded-xl border border-amber-300 py-2 text-sm font-medium">Cancel</button>
            <button onClick={sendDocs} disabled={busy || docPick.length === 0}
              className="flex-1 rounded-xl bg-amber-600 py-2 text-sm font-semibold text-white disabled:opacity-50">
              Send to claims team
            </button>
          </div>
        </div>
      )}

      {/* the live timeline */}
      <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-700">
        Timeline <span className="inline-block h-2 w-2 animate-pulse rounded-full bg-emerald-500" /> live
      </h2>
      <Timeline events={visible} />
    </div>
  );
}
