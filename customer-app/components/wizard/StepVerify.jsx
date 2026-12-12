"use client";

import { useState } from "react";
import { api } from "@/lib/api";

const REASONS = {
  POLICY_NOT_FOUND: "We couldn't find a policy with that number. Check the number on your policy document.",
  VEHICLE_MISMATCH: "That registration number doesn't match this policy.",
  POLICY_EXPIRED: "This policy has expired, so a new claim can't be filed on it.",
  POLICY_NOT_STARTED: "This policy hasn't started yet.",
};

export default function StepVerify({ data, set, next }) {
  const [policyNo, setPolicyNo] = useState(data.policy?.policy_no || "");
  const [regNo, setRegNo] = useState("");
  const [result, setResult] = useState(null); // { valid, reason, policy }
  const [busy, setBusy] = useState(false);

  const validate = async (e) => {
    e.preventDefault();
    setBusy(true);
    setResult(null);
    try {
      const r = await api("/api/validate/policy", {
        method: "POST",
        body: JSON.stringify({ policy_no: policyNo.trim(), reg_no: regNo.trim() }),
      });
      setResult(r);
      if (r.valid) set({ policy: r.policy });
    } catch (err) {
      setResult({ valid: false, reason: "POLICY_NOT_FOUND", policy: null, error: err.message });
    } finally {
      setBusy(false);
    }
  };

  const p = result?.policy;

  return (
    <div>
      <form onSubmit={validate} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <label className="mb-1 block text-sm font-medium">Policy number</label>
        <input
          value={policyNo} onChange={(e) => setPolicyNo(e.target.value.toUpperCase())}
          placeholder="MP-1001" className="mb-4 w-full rounded-xl border border-slate-300 px-3 py-2.5 outline-none focus:border-indigo-500"
          required
        />
        <label className="mb-1 block text-sm font-medium">Vehicle registration</label>
        <input
          value={regNo} onChange={(e) => setRegNo(e.target.value.toUpperCase())}
          placeholder="KA-01-AB-1234" className="mb-4 w-full rounded-xl border border-slate-300 px-3 py-2.5 outline-none focus:border-indigo-500"
          required
        />
        <button type="submit" disabled={busy}
          className="w-full rounded-xl bg-indigo-600 py-3 font-semibold text-white hover:bg-indigo-700 disabled:opacity-50">
          {busy ? "Checking…" : "Verify my policy"}
        </button>
      </form>

      {result && !result.valid && (
        <div className="mt-4 rounded-2xl bg-rose-50 p-4 text-sm text-rose-700">
          {REASONS[result.reason] || result.error}
        </div>
      )}

      {result?.valid && p && (
        <div className="mt-4 rounded-2xl border border-emerald-200 bg-emerald-50 p-5">
          <p className="mb-2 font-semibold text-emerald-800">✓ Policy verified</p>
          <div className="grid grid-cols-2 gap-3 text-sm text-slate-700">
            <div><span className="text-slate-500">Holder</span><br /><b>{p.holder_first_name}</b></div>
            <div><span className="text-slate-500">Car</span><br /><b>{p.vehicle.make_model}</b></div>
            <div><span className="text-slate-500">Registration</span><br /><b>{p.vehicle.reg_no}</b></div>
            <div><span className="text-slate-500">City</span><br /><b>{p.city}</b></div>
            <div><span className="text-slate-500">Covered till</span><br /><b>{p.end_date}</b></div>
            <div><span className="text-slate-500">IDV</span><br /><b>₹{p.idv_inr.toLocaleString("en-IN")}</b></div>
          </div>
          <p className="mt-3 inline-block rounded-full bg-white px-2 py-0.5 text-xs font-medium text-emerald-700">
            {p.zero_dep_addon ? "Zero-dep add-on active" : "Standard depreciation"}
          </p>
          <button onClick={next}
            className="mt-4 w-full rounded-xl bg-emerald-600 py-3 font-semibold text-white hover:bg-emerald-700">
            Continue
          </button>
        </div>
      )}
    </div>
  );
}
