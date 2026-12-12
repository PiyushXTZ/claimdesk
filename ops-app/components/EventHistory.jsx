"use client";

const ICONS = {
  CLAIM_FILED: "📝",
  ACK: "✅",
  STATUS_CHANGED: "🔄",
  DOCS_MISSING: "📄",
  DOCUMENTS_UPDATED: "📎",
  APPROVED: "🎉",
  NCB_ADVISORY: "💡",
  REMINDER: "⏰",
  AUTO_CLOSED: "🔒",
  SLA_BREACH: "🚨",
  NOTE_ADDED: "🗒️",
  BOOKMARKED: "🔖",
};

const ACTOR = { customer: "Customer", ops: "Ops", system: "System" };

export default function EventHistory({ events }) {
  if (!events?.length) return <p className="text-sm text-slate-400">No events yet.</p>;
  return (
    <ol className="relative space-y-3 border-l-2 border-slate-200 pl-5">
      {events.map((e) => (
        <li key={e.id} className="relative">
          <span className="absolute -left-[31px] flex h-6 w-6 items-center justify-center rounded-full bg-white text-sm ring-2 ring-slate-200">
            {ICONS[e.type] || "•"}
          </span>
          <div className="rounded-xl bg-slate-50 p-3 ring-1 ring-slate-100">
            <p className="text-sm text-slate-800">{e.message}</p>
            <p className="mt-1 flex items-center gap-2 text-[11px] uppercase tracking-wide text-slate-400">
              {ACTOR[e.actor] || e.actor} · {e.timestamp}
              {!e.visible_to_customer && (
                <span className="rounded bg-slate-200 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600">internal</span>
              )}
            </p>
          </div>
        </li>
      ))}
    </ol>
  );
}
