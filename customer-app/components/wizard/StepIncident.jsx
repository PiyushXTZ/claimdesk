"use client";

const TYPES = [
  { id: "accident", icon: "💥", label: "Accident", hint: "Collision, scrape, bump" },
  { id: "glass", icon: "🪟", label: "Glass", hint: "Windshield or window" },
  { id: "theft", icon: "🔑", label: "Theft", hint: "Car stolen" },
  { id: "flood", icon: "🌊", label: "Flood", hint: "Water damage" },
];

export default function StepIncident({ data, set, next, back }) {
  const p = data.policy;
  const valid = data.claim_type && data.incident_date;

  return (
    <div>
      <div className="mb-4 grid grid-cols-2 gap-3">
        {TYPES.map((t) => (
          <button key={t.id} type="button"
            onClick={() => set({ claim_type: t.id })}
            className={`rounded-2xl border-2 p-4 text-left transition ${
              data.claim_type === t.id
                ? "border-indigo-600 bg-indigo-50"
                : "border-slate-200 bg-white hover:border-slate-300"
            }`}
          >
            <div className="text-2xl">{t.icon}</div>
            <div className="mt-1 font-semibold">{t.label}</div>
            <div className="text-xs text-slate-500">{t.hint}</div>
          </button>
        ))}
      </div>

      <label className="mb-1 block text-sm font-medium">When did it happen?</label>
      <input
        type="date" value={data.incident_date}
        min={p?.start_date} max={p?.end_date}
        onChange={(e) => set({ incident_date: e.target.value })}
        className="mb-4 w-full rounded-xl border border-slate-300 px-3 py-2.5 outline-none focus:border-indigo-500"
      />
      <p className="-mt-3 mb-4 text-xs text-slate-500">
        Covered period for this policy: {p?.start_date} to {p?.end_date}
      </p>

      <label className="mb-1 block text-sm font-medium">What happened?</label>
      <textarea
        value={data.description}
        onChange={(e) => set({ description: e.target.value })}
        rows={3} placeholder="A short description helps us process faster…"
        className="mb-6 w-full rounded-xl border border-slate-300 px-3 py-2.5 outline-none focus:border-indigo-500"
      />

      <div className="flex gap-3">
        <button onClick={back} className="flex-1 rounded-xl border border-slate-300 bg-white py-3 font-semibold">
          Back
        </button>
        <button onClick={next} disabled={!valid}
          className="flex-[2] rounded-xl bg-indigo-600 py-3 font-semibold text-white hover:bg-indigo-700 disabled:opacity-40">
          Continue
        </button>
      </div>
    </div>
  );
}
