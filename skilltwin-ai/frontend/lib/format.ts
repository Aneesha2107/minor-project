import type {
  ApplicationStatus,
  EligibilityStatus,
  EvidenceStatus,
  JobStatus,
  SkillMatchLevel,
} from "./types";

export function formatSalary(
  min: number | null,
  max: number | null,
  currency: string | null,
  period: string | null,
): string | null {
  if (min == null && max == null) return null;
  const symbol =
    currency === "INR" ? "₹" : currency === "USD" ? "$" : currency === "GBP" ? "£" : "";
  const fmt = (n: number) =>
    n >= 100000 ? `${(n / 100000).toFixed(1)}L` : n >= 1000 ? `${(n / 1000).toFixed(0)}k` : `${n}`;
  const range = min != null && max != null ? `${fmt(min)}–${fmt(max)}` : fmt((min ?? max) as number);
  const suffix = period === "MONTH" ? "/mo" : period === "YEAR" ? "/yr" : "";
  return `${symbol}${range}${suffix}`;
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return "—";
  const d = new Date(value);
  if (isNaN(d.getTime())) return "—";
  return d.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
}

export function relativeTime(value: string | null | undefined): string {
  if (!value) return "unknown";
  const d = new Date(value).getTime();
  if (isNaN(d)) return "unknown";
  const diff = Date.now() - d;
  const mins = Math.round(diff / 60000);
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins}m ago`;
  const hours = Math.round(mins / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.round(hours / 24);
  if (days < 30) return `${days}d ago`;
  return formatDate(value);
}

export const EVIDENCE_STATUS_LABEL: Record<EvidenceStatus, string> = {
  ASSESSMENT_VERIFIED: "Assessment verified",
  RESUME_SUPPORTED: "Resume supported",
  CLAIMED: "Claimed (unverified)",
  NEEDS_REASSESSMENT: "Needs re-assessment",
  INSUFFICIENT_EVIDENCE: "Insufficient evidence",
};

export const EVIDENCE_STATUS_BADGE: Record<EvidenceStatus, string> = {
  ASSESSMENT_VERIFIED: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  RESUME_SUPPORTED: "bg-violet-500/15 text-violet-300 border-violet-500/30",
  CLAIMED: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  NEEDS_REASSESSMENT: "bg-orange-500/15 text-orange-300 border-orange-500/30",
  INSUFFICIENT_EVIDENCE: "bg-slate-500/15 text-slate-300 border-slate-500/30",
};

export const ELIGIBILITY_LABEL: Record<EligibilityStatus, string> = {
  APPEARS_ELIGIBLE: "Appears eligible",
  POSSIBLE_MISMATCH: "Possible mismatch",
  INELIGIBLE_BASED_ON_STATED_REQUIREMENTS: "Ineligible (stated requirements)",
  ELIGIBILITY_UNKNOWN: "Eligibility unknown",
};

export const ELIGIBILITY_BADGE: Record<EligibilityStatus, string> = {
  APPEARS_ELIGIBLE: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  POSSIBLE_MISMATCH: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  INELIGIBLE_BASED_ON_STATED_REQUIREMENTS: "bg-rose-500/15 text-rose-300 border-rose-500/30",
  ELIGIBILITY_UNKNOWN: "bg-slate-500/15 text-slate-300 border-slate-500/30",
};

export const SKILL_LEVEL_LABEL: Record<SkillMatchLevel, string> = {
  DEMONSTRATED: "Demonstrated",
  RESUME_SUPPORTED: "Resume-supported",
  CLAIMED_UNVERIFIED: "Claimed only",
  MISSING_EVIDENCE: "Missing evidence",
  NOT_PRESENT: "Not present",
};

export const JOB_STATUS_LABEL: Record<JobStatus, string> = {
  OPEN_CONFIRMED: "Open (confirmed)",
  OPEN_UNVERIFIED: "Open (unverified)",
  CLOSED_CONFIRMED: "Closed",
  EXPIRED: "Expired",
  STALE: "Stale",
  UNKNOWN: "Unknown",
};

export const APPLICATION_STATUSES: ApplicationStatus[] = [
  "SAVED",
  "PLANNED",
  "APPLIED",
  "ASSESSMENT",
  "INTERVIEW",
  "OFFER",
  "REJECTED",
  "WITHDRAWN",
];
