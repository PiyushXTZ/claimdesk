/* Ops-side static knowledge — mirrors backend/config.py (Level 1: hardcoded auth, no login per ops user). */

export const STATUSES = [
  "REJECT_RECOMMENDED",
  "DOCS_PENDING",
  "SENIOR_REVIEW",
  "MANUAL_REVIEW",
  "CUSTOMER_CONFIRMATION_PENDING",
  "FAST_TRACK_APPROVED",
  "APPROVED",
  "REJECTED",
  "SETTLED",
  "AUTO_CLOSED",
];

export const TRANSITIONS = {
  REJECT_RECOMMENDED: ["REJECTED", "MANUAL_REVIEW", "SENIOR_REVIEW", "DOCS_PENDING"],
  DOCS_PENDING: ["MANUAL_REVIEW", "SENIOR_REVIEW", "APPROVED", "REJECTED"],
  SENIOR_REVIEW: ["APPROVED", "REJECTED", "MANUAL_REVIEW", "DOCS_PENDING"],
  MANUAL_REVIEW: ["APPROVED", "REJECTED", "SENIOR_REVIEW", "DOCS_PENDING"],
  CUSTOMER_CONFIRMATION_PENDING: ["MANUAL_REVIEW", "SENIOR_REVIEW", "APPROVED", "REJECTED"],
  FAST_TRACK_APPROVED: ["SETTLED", "MANUAL_REVIEW", "REJECTED"],
  APPROVED: ["SETTLED"],
  REJECTED: [],
  SETTLED: [],
  AUTO_CLOSED: [],
};

export const CLAIM_TYPES = ["accident", "glass", "theft", "flood"];

export const STATUS_BADGE = {
  REJECT_RECOMMENDED: "bg-slate-200 text-slate-600",
  DOCS_PENDING: "bg-amber-100 text-amber-700",
  SENIOR_REVIEW: "bg-indigo-100 text-indigo-700",
  MANUAL_REVIEW: "bg-sky-100 text-sky-700",
  CUSTOMER_CONFIRMATION_PENDING: "bg-violet-100 text-violet-700",
  FAST_TRACK_APPROVED: "bg-emerald-100 text-emerald-700",
  APPROVED: "bg-emerald-100 text-emerald-700",
  SETTLED: "bg-emerald-200 text-emerald-800",
  REJECTED: "bg-rose-100 text-rose-700",
  AUTO_CLOSED: "bg-slate-200 text-slate-500",
};

export const FLAG_BADGE = {
  POLICY_INACTIVE: "bg-rose-100 text-rose-700",
  EXCLUSION: "bg-rose-100 text-rose-700",
  HIGH_VALUE: "bg-indigo-100 text-indigo-700",
  TOTAL_LOSS_CANDIDATE: "bg-orange-100 text-orange-700",
  DUPLICATE_SUSPECTED: "bg-fuchsia-100 text-fuchsia-700",
  LATE_INTIMATION: "bg-amber-100 text-amber-700",
  EARLY_CLAIM: "bg-amber-100 text-amber-700",
  ZERO_DEP_EXHAUSTED: "bg-teal-100 text-teal-700",
  NCB_ADVISORY: "bg-violet-100 text-violet-700",
};

export const PRIORITY_COLORS = {
  CRITICAL: "bg-rose-600 text-white",
  HIGH: "bg-orange-500 text-white",
  MEDIUM: "bg-amber-100 text-amber-700",
  LOW: "bg-slate-100 text-slate-600",
};

export function inr(n) {
  return `₹${(n || 0).toLocaleString("en-IN")}`;
}

export function ageSince(ts) {
  if (!ts) return "—";
  const hours = Math.floor((Date.now() - new Date(ts.replace(" ", "T"))) / 3600000);
  if (Number.isNaN(hours)) return ts;
  if (hours < 1) return "just now";
  if (hours < 48) return `${hours}h in status`;
  return `${Math.floor(hours / 24)}d in status`;
}
