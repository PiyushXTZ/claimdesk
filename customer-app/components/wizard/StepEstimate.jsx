"use client";

const PART_TYPES = ["plastic", "metal", "paint", "glass", "rubber", "fibreglass", "labour"];

export default function StepEstimate({ data, set, next, back }) {
  const lines = data.estimate;

  const addLine = () =>
    set({ estimate: [...lines, { item: "", part_type: "plastic", amount_inr: "" }], garage_later: false });

  const editLine = (i, patch) =>
    set({ estimate: lines.map((l, idx) => (idx === i ? { ...l, ...patch } : l)), garage_later: false });

  const removeLine = (i) => set({ estimate: lines.filter((_, idx) => idx !== i) });

  const total = lines.reduce((s, l) => s + (parseInt(l.amount_inr) || 0), 0);

  const valid = data.garage_later || (lines.length > 0 && lines.every((l) => l.item && l.amount_inr > 0));

  return (
    <div>
      <label className="mb-3 flex cursor-pointer items-start gap-3 rounded-2xl border-2 border-slate-200 bg-white p-3.5 hover:border-slate-300">
        <input type="checkbox" checked={data.garage_later}
          onChange={(e) => set({ garage_later: e.target.checked, estimate: e.target.checked ? [] : lines })}
          className="mt-0.5 h-5 w-5 accent-indigo-600" />
        <div>
          <div className="text-sm font-semibold">My garage will add the estimate later</div>
          <div className="text-xs text-slate-500">We&apos;ll still start your claim now</div>
        </div>
      </label>

      {!data.garage_later && (
        <div className="mb-4 space-y-2">
          {lines.map((l, i) => (
            <div key={i} className="flex gap-2 rounded-2xl border border-slate-200 bg-white p-2">
              <input placeholder="Part (e.g. Front bumper)" value={l.item}
                onChange={(e) => editLine(i, { item: e.target.value })}
                className="min-w-0 flex-1 rounded-lg border border-slate-200 px-2 py-1.5 text-sm outline-none focus:border-indigo-500" />
              <select value={l.part_type} onChange={(e) => editLine(i, { part_type: e.target.value })}
                className="rounded-lg border border-slate-200 px-2 py-1.5 text-sm outline-none focus:border-indigo-500">
                {PART_TYPES.map((t) => <option key={t}>{t}</option>)}
              </select>
              <input type="number" placeholder="₹" value={l.amount_inr} min="0"
                onChange={(e) => editLine(i, { amount_inr: e.target.value })}
                className="w-20 rounded-lg border border-slate-200 px-2 py-1.5 text-sm outline-none focus:border-indigo-500" />
              <button onClick={() => removeLine(i)}
                className="rounded-lg px-2 text-slate-400 hover:bg-rose-50 hover:text-rose-600">✕</button>
            </div>
          ))}
          <button onClick={addLine}
            className="w-full rounded-xl border-2 border-dashed border-slate-300 py-2.5 text-sm font-medium text-slate-600 hover:border-indigo-400 hover:text-indigo-600">
            + Add estimate item
          </button>
          {lines.length > 0 && (
            <p className="text-right text-sm font-medium text-slate-700">
              Garage estimate total: ₹{total.toLocaleString("en-IN")}
            </p>
          )}
        </div>
      )}

      <div className="flex gap-3">
        <button onClick={back} className="flex-1 rounded-xl border border-slate-300 bg-white py-3 font-semibold">Back</button>
        <button onClick={next} disabled={!valid}
          className="flex-[2] rounded-xl bg-indigo-600 py-3 font-semibold text-white hover:bg-indigo-700 disabled:opacity-40">
          Continue
        </button>
      </div>
    </div>
  );
}
