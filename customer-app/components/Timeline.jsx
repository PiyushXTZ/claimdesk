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

const ACTOR = { customer: "You", ops: "Claims team", system: "System" };

export default function Timeline({ events }) {
  if (!events?.length) {
    return <p className="rounded-2xl bg-white p-4 text-sm text-slate-500">No activity yet.</p>;
  }
  return (
    <ol className="relative space-y-4 border-l-2 border-slate-200 pl-5">
      {events.map((e) => (
        <li key={e.id} className="relative">
          <span className="absolute -left-[31px] flex h-6 w-6 items-center justify-center rounded-full bg-white text-sm ring-2 ring-slate-200">
            {ICONS[e.type] || "•"}
          </span>
          <div className="rounded-2xl bg-white p-3 shadow-sm ring-1 ring-slate-100">
            <div className="flex items-start justify-between gap-2">
              <p className="text-sm text-slate-800">{e.message}</p>
            </div>
            <p className="mt-1 text-[11px] uppercase tracking-wide text-slate-400">
              {ACTOR[e.actor] || e.actor} · {e.timestamp}
            </p>
          </div>
        </li>
      ))}
    </ol>
  );
}
