"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

const DOC_HINTS = {
  RC: "Registration certificate of the car",
  DRIVING_LICENCE: "Driver's licence (photo or scan)",
  REPAIR_ESTIMATE: "Cost estimate from the garage",
  PHOTOS: "Photos of the damage",
  FIR: "Police report (first information report)",
  BOTH_KEYS: "Both car keys",
};

export default function StepDocuments({ data, set, next, back }) {
  const [checklists, setChecklists] = useState({});
  const required = checklists[data.claim_type] || [];

  useEffect(() => {
    api("/api/claim-types").then((r) => {
      const map = {};
      r.claim_types.forEach((c) => (map[c.type] = c.required_documents));
      setChecklists(map);
    }).catch(() => {});
  }, []);

  const toggle = (doc) => {
    const docs = new Set(data.documents_submitted);
    docs.has(doc) ? docs.delete(doc) : docs.add(doc);
    set({ documents_submitted: [...docs] });
  };

  const missing = required.filter((d) => !data.documents_submitted.includes(d));

  return (
    <div>
      <p className="mb-3 text-sm text-slate-600">
        Tick what you have ready. Missing something? No problem — the claim still
        goes in, we&apos;ll just ask you for the rest later.
      </p>

      <div className="mb-4 space-y-2">
        {required.map((doc) => {
          const have = data.documents_submitted.includes(doc);
          return (
            <label key={doc}
              className={`flex cursor-pointer items-start gap-3 rounded-2xl border-2 p-3.5 transition ${
                have ? "border-emerald-500 bg-emerald-50" : "border-slate-200 bg-white hover:border-slate-300"
              }`}
            >
              <input type="checkbox" checked={have} onChange={() => toggle(doc)}
                className="mt-0.5 h-5 w-5 accent-emerald-600" />
              <div>
                <div className="text-sm font-semibold">{doc.replace(/_/g, " ")}</div>
                <div className="text-xs text-slate-500">{DOC_HINTS[doc] || ""}</div>
              </div>
            </label>
          );
        })}
      </div>

      {missing.length > 0 ? (
        <p className="mb-6 rounded-xl bg-amber-50 px-3 py-2 text-xs text-amber-700">
          You&apos;ll be asked for: {missing.join(", ")}. The claim will start as “documents pending”.
        </p>
      ) : (
        <p className="mb-6 rounded-xl bg-emerald-50 px-3 py-2 text-xs text-emerald-700">
          All documents ready — nice, this can be fast-tracked.
        </p>
      )}

      <div className="flex gap-3">
        <button onClick={back} className="flex-1 rounded-xl border border-slate-300 bg-white py-3 font-semibold">Back</button>
        <button onClick={next}
          className="flex-[2] rounded-xl bg-indigo-600 py-3 font-semibold text-white hover:bg-indigo-700">
          Continue
        </button>
      </div>
    </div>
  );
}
