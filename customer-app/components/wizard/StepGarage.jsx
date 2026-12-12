"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export default function StepGarage({ data, set, next, back }) {
  const [garages, setGarages] = useState([]);

  useEffect(() => {
    api("/api/garages").then((r) => setGarages(r.garages)).catch(() => {});
  }, []);

  const select = (g) => {
    const patch = { garage: g };
    if (!g.network) patch.payment_method = "reimbursement";
    set(patch);
  };

  return (
    <div>
      <p className="mb-3 text-sm text-slate-600">
        Pick a repair garage. Network garages offer <b>cashless</b> repair — you pay nothing upfront.
      </p>

      <div className="mb-6 max-h-72 space-y-2 overflow-y-auto pr-1">
        {garages.map((g) => (
          <button key={g.garage_id} type="button" onClick={() => select(g)}
            className={`w-full rounded-2xl border-2 p-3 text-left transition ${
              data.garage?.garage_id === g.garage_id
                ? "border-indigo-600 bg-indigo-50"
                : "border-slate-200 bg-white hover:border-slate-300"
            }`}
          >
            <div className="flex items-center justify-between">
              <span className="font-semibold">{g.name}</span>
              <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                g.network ? "bg-emerald-100 text-emerald-700" : "bg-slate-100 text-slate-500"
              }`}>
                {g.network ? "Cashless ✓" : "Reimburse"}
              </span>
            </div>
            <div className="text-xs text-slate-500">{g.city} · {g.garage_id}</div>
          </button>
        ))}
      </div>

      {data.garage && (
        <div className="mb-6">
          <p className="mb-2 text-sm font-medium">Payment method</p>
          <div className="flex gap-2">
            <button type="button" disabled={!data.garage.network}
              onClick={() => set({ payment_method: "cashless" })}
              className={`flex-1 rounded-xl border-2 py-2.5 text-sm font-medium ${
                data.payment_method === "cashless" ? "border-emerald-600 bg-emerald-50 text-emerald-700" : "border-slate-200 bg-white disabled:opacity-40"
              }`}
            >
              Cashless
            </button>
            <button type="button"
              onClick={() => set({ payment_method: "reimbursement" })}
              className={`flex-1 rounded-xl border-2 py-2.5 text-sm font-medium ${
                data.payment_method === "reimbursement" ? "border-indigo-600 bg-indigo-50 text-indigo-700" : "border-slate-200 bg-white"
              }`}
            >
              Reimbursement
            </button>
          </div>
        </div>
      )}

      <div className="flex gap-3">
        <button onClick={back} className="flex-1 rounded-xl border border-slate-300 bg-white py-3 font-semibold">Back</button>
        <button onClick={next} disabled={!data.garage}
          className="flex-[2] rounded-xl bg-indigo-600 py-3 font-semibold text-white hover:bg-indigo-700 disabled:opacity-40">
          Continue
        </button>
      </div>
    </div>
  );
}
