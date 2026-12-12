"use client";

import { useState } from "react";
import Link from "next/link";
import { api, useAuth, usePolling } from "@/lib/api";
import { CLAIM_TYPES, FLAG_BADGE, STATUSES, STATUS_BADGE, ageSince, inr } from "@/lib/ui";

export default function Queue() {
  useAuth();
  const [status, setStatus] = useState("");
  const [type, setType] = useState("");
  const [q, setQ] = useState("");
  const [bookmarkedOnly, setBookmarkedOnly] = useState(false);

  const params = new URLSearchParams();
  if (status) params.set("status", status);
  if (type) params.set("claim_type", type);
  if (q) params.set("q", q);
  if (bookmarkedOnly) params.set("bookmarked", "true");
  const url = `/api/claims?${params.toString()}`;

  const { data } = usePolling(() => api(url), 4000);
  const claims = data?.claims || [];

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-center gap-2">
        <h1 className="mr-auto text-xl font-bold">
          Claims queue
          <span className="ml-2 inline-block h-2 w-2 animate-pulse rounded-full bg-emerald-500 align-middle" />
        </h1>

        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search id, name, policy…"
          className="w-48 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-indigo-500" />
        <select value={status} onChange={(e) => setStatus(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-2 py-2 text-sm">
          <option value="">All statuses</option>
          {STATUSES.map((s) => <option key={s}>{s}</option>)}
        </select>
        <select value={type} onChange={(e) => setType(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-2 py-2 text-sm">
          <option value="">All types</option>
          {CLAIM_TYPES.map((t) => <option key={t}>{t}</option>)}
        </select>
        <button onClick={() => setBookmarkedOnly((b) => !b)}
          className={`rounded-xl px-3 py-2 text-sm font-medium ${
            bookmarkedOnly ? "bg-amber-500 text-white" : "border border-slate-300 bg-white text-slate-600"
          }`}>
          🔖 Bookmarked
        </button>
      </div>

      <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-sm">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-200 text-left text-xs uppercase tracking-wide text-slate-500">
              <th className="px-4 py-3">Claim</th>
              <th className="px-4 py-3">Customer</th>
              <th className="px-4 py-3">Type</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Amount</th>
              <th className="px-4 py-3">Garage</th>
              <th className="px-4 py-3">In status</th>
              <th className="px-4 py-3">Flags</th>
            </tr>
          </thead>
          <tbody>
            {claims.map((c) => (
              <tr key={c.claim_id} className="group cursor-pointer border-b border-slate-100 last:border-0 hover:bg-indigo-50/50"
                onClick={() => (window.location.href = `/claim/${c.claim_id}`)}>
                <td className="whitespace-nowrap px-4 py-3 font-semibold text-indigo-700 group-hover:underline">
                  {c.bookmarked ? "🔖 " : ""}{c.claim_id}
                </td>
                <td className="px-4 py-3">
                  <div>{c.holder_first_name}</div>
                  <div className="text-xs text-slate-400">{c.policy_no}</div>
                </td>
                <td className="px-4 py-3 capitalize">{c.claim_type}</td>
                <td className="px-4 py-3">
                  <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${STATUS_BADGE[c.status] || "bg-slate-100"}`}>
                    {c.status}
                  </span>
                </td>
                <td className="whitespace-nowrap px-4 py-3 font-medium">{inr(c.amount_inr)}</td>
                <td className="px-4 py-3">
                  <div>{c.garage_name}</div>
                  <div className="text-xs text-slate-400">{c.network ? "network" : "non-network"}</div>
                </td>
                <td className="whitespace-nowrap px-4 py-3 text-slate-600">
                  <div>{c.status_updated_at}</div>
                  <div className="text-xs text-slate-400">{ageSince(c.status_updated_at)}</div>
                </td>
                <td className="px-4 py-3">
                  <div className="flex max-w-48 flex-wrap gap-1">
                    {(c.flags || []).map((f) => (
                      <span key={f} className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${FLAG_BADGE[f] || "bg-slate-100 text-slate-500"}`}>
                        {f.replace(/_/g, " ")}
                      </span>
                    ))}
                  </div>
                </td>
              </tr>
            ))}
            {claims.length === 0 && (
              <tr><td colSpan="8" className="px-4 py-10 text-center text-slate-400">No claims match these filters.</td></tr>
            )}
          </tbody>
        </table>
      </div>
      <p className="mt-2 text-xs text-slate-500">
        {data?.count ?? 0} claims · sorted oldest-in-status first · refreshes every 4s
      </p>
    </div>
  );
}
