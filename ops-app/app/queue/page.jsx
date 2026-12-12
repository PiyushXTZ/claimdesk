"use client";

import { useState } from "react";
import { api, useAuth, usePolling } from "@/lib/api";
import { CLAIM_TYPES, FLAG_BADGE, PRIORITY_COLORS, STATUSES, STATUS_BADGE, ageSince, inr } from "@/lib/ui";

const PRIORITY_LEVELS = ["CRITICAL", "HIGH", "MEDIUM", "LOW"];

export default function Queue() {
  useAuth();
  const [status, setStatus] = useState("");
  const [type, setType] = useState("");
  const [q, setQ] = useState("");
  const [bookmarkedOnly, setBookmarkedOnly] = useState(false);
  const [sortBy, setSortBy] = useState("priority"); // priority | oldest
  const [priorityFilter, setPriorityFilter] = useState("");

  const params = new URLSearchParams();
  if (status) params.set("status", status);
  if (type) params.set("claim_type", type);
  if (q) params.set("q", q);
  if (bookmarkedOnly) params.set("bookmarked", "true");
  const url = `/api/claims?${params.toString()}`;

  const { data } = usePolling(() => api(url), 4000);
  let claims = data?.claims || [];

  // priority summary over the full, unfiltered list
  const all = claims;
  const summary = {
    critical: all.filter((c) => c.priority?.label === "CRITICAL").length,
    high: all.filter((c) => c.priority?.label === "HIGH").length,
    breached: all.filter((c) => c.priority?.reasons?.includes("SLA breached")).length,
  };

  if (priorityFilter) claims = claims.filter((c) => c.priority?.label === priorityFilter);
  if (sortBy === "priority") claims = [...claims].sort((a, b) => (b.priority?.score || 0) - (a.priority?.score || 0));

  return (
    <div>
      {/* summary strip */}
      <div className="mb-4 grid grid-cols-3 gap-3">
        <Stat label="Critical" value={summary.critical} tone="bg-rose-600" />
        <Stat label="High priority" value={summary.high} tone="bg-orange-500" />
        <Stat label="SLA breaches" value={summary.breached} tone="bg-slate-700" />
      </div>

      <div className="mb-4 flex flex-wrap items-center gap-2">
        <h1 className="mr-auto text-xl font-bold">
          Claims queue
          <span className="ml-2 inline-block h-2 w-2 animate-pulse rounded-full bg-emerald-500 align-middle" />
        </h1>

        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search id, name, policy…"
          className="w-44 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-indigo-500" />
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
        <select value={sortBy} onChange={(e) => setSortBy(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-2 py-2 text-sm">
          <option value="priority">Sort: priority</option>
          <option value="oldest">Sort: oldest in status</option>
        </select>
        <button onClick={() => setBookmarkedOnly((b) => !b)}
          className={`rounded-xl px-3 py-2 text-sm font-medium ${
            bookmarkedOnly ? "bg-amber-500 text-white" : "border border-slate-300 bg-white text-slate-600"
          }`}>
          🔖
        </button>
      </div>

      {/* priority filter chips */}
      <div className="mb-3 flex gap-2">
        <button onClick={() => setPriorityFilter("")}
          className={`rounded-full px-3 py-1 text-xs font-semibold ${!priorityFilter ? "bg-slate-800 text-white" : "bg-white text-slate-500 ring-1 ring-slate-200"}`}>
          ALL
        </button>
        {PRIORITY_LEVELS.map((p) => (
          <button key={p} onClick={() => setPriorityFilter(p)}
            className={`rounded-full px-3 py-1 text-xs font-semibold ${
              priorityFilter === p ? PRIORITY_COLORS[p] : "bg-white text-slate-500 ring-1 ring-slate-200"
            }`}>
            {p}
          </button>
        ))}
      </div>

      <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-sm">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-200 text-left text-xs uppercase tracking-wide text-slate-500">
              <th className="px-4 py-3">Claim</th>
              <th className="px-4 py-3">Customer</th>
              <th className="px-4 py-3">Type</th>
              <th className="px-4 py-3">Priority</th>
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
                  <span className={`inline-block rounded-lg px-2 py-0.5 text-xs font-bold ${PRIORITY_COLORS[c.priority?.label] || "bg-slate-100"}`}>
                    {c.priority?.label} {c.priority?.score}
                  </span>
                  {(c.priority?.reasons || []).slice(0, 2).map((r) => (
                    <span key={r} className="ml-1 rounded bg-slate-100 px-1.5 py-0.5 text-[10px] text-slate-500">{r}</span>
                  ))}
                </td>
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
                  <div className="flex max-w-44 flex-wrap gap-1">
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
              <tr><td colSpan="9" className="px-4 py-10 text-center text-slate-400">No claims match these filters.</td></tr>
            )}
          </tbody>
        </table>
      </div>
      <p className="mt-2 text-xs text-slate-500">
        {claims.length} shown · {data?.count ?? 0} total · refreshes every 4s · score weights in backend/priority.py
      </p>
    </div>
  );
}

function Stat({ label, value, tone }) {
  return (
    <div className={`rounded-2xl ${tone} px-4 py-3 text-white shadow-sm`}>
      <p className="text-2xl font-bold leading-none">{value}</p>
      <p className="mt-1 text-xs font-medium opacity-80">{label}</p>
    </div>
  );
}
