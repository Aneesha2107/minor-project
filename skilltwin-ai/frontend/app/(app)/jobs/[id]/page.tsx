"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import {
  ArrowLeft,
  Bookmark,
  BookmarkCheck,
  ExternalLink,
  Info,
  Loader2,
  MapPin,
  Wifi,
} from "lucide-react";
import { useApi } from "@/hooks/use-api";
import { api, ApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress, ScoreRing } from "@/components/ui/progress";
import { Skeleton } from "@/components/ui/skeleton";
import { ErrorState } from "@/components/ui/states";
import {
  ELIGIBILITY_BADGE,
  ELIGIBILITY_LABEL,
  JOB_STATUS_LABEL,
  SKILL_LEVEL_LABEL,
  formatDate,
  formatSalary,
  relativeTime,
} from "@/lib/format";
import type { JobDetail, MatchResponse, SkillAlignment } from "@/lib/types";

const levelColor: Record<string, string> = {
  DEMONSTRATED: "text-emerald-300",
  RESUME_SUPPORTED: "text-violet-300",
  CLAIMED_UNVERIFIED: "text-amber-300",
  MISSING_EVIDENCE: "text-orange-300",
  NOT_PRESENT: "text-rose-300",
};

export default function JobDetailPage() {
  const params = useParams<{ id: string }>();
  const jobId = Number(params.id);
  const job = useApi<JobDetail>(`/api/v1/jobs/${jobId}`);
  const match = useApi<MatchResponse>(`/api/v1/jobs/${jobId}/match`);

  const [saved, setSaved] = useState(false);
  const [saving, setSaving] = useState(false);
  const [tracking, setTracking] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  async function saveJob() {
    setSaving(true);
    setMessage(null);
    try {
      await api.post("/api/v1/saved-jobs", { job_id: jobId });
      setSaved(true);
      setMessage("Saved to your list.");
    } catch (err) {
      setMessage(err instanceof ApiError ? err.message : "Could not save this job.");
    } finally {
      setSaving(false);
    }
  }

  async function trackApplication() {
    setTracking(true);
    setMessage(null);
    try {
      await api.post("/api/v1/applications", { job_id: jobId, status: "SAVED" });
      setMessage("Added to your application tracker.");
    } catch (err) {
      setMessage(err instanceof ApiError ? err.message : "Could not track this job.");
    } finally {
      setTracking(false);
    }
  }

  if (job.loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-40" />
        <Skeleton className="h-40 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }
  if (job.error || !job.data) {
    return <ErrorState message={job.error ?? "Job not found."} onRetry={job.refetch} />;
  }

  const j = job.data;
  const salary = formatSalary(j.salary_min, j.salary_max, j.salary_currency, j.salary_period);
  const m = match.data;

  return (
    <div className="space-y-6">
      <Link href="/jobs" className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground">
        <ArrowLeft className="h-4 w-4" /> Back to jobs
      </Link>

      <Card>
        <CardContent className="p-6">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="text-2xl font-semibold">{j.title}</h1>
                {j.is_demo && <Badge variant="warning">Demonstration listing</Badge>}
              </div>
              <p className="mt-1 text-muted-foreground">{j.company_name ?? "Company not disclosed"}</p>
              <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-muted-foreground">
                <span className="inline-flex items-center gap-1">
                  <MapPin className="h-4 w-4" /> {j.location ?? j.city ?? "Location not stated"}
                </span>
                <span className="inline-flex items-center gap-1">
                  <Wifi className="h-4 w-4" /> {j.work_mode}
                </span>
                {salary && <span>{salary}</span>}
                <Badge variant="outline">{JOB_STATUS_LABEL[j.status]}</Badge>
              </div>
            </div>
            <div className="flex flex-col gap-2">
              {j.apply_url && (
                <Button asChild>
                  <a href={j.apply_url} target="_blank" rel="noopener noreferrer">
                    Apply on source <ExternalLink className="h-4 w-4" />
                  </a>
                </Button>
              )}
              <Button variant="outline" onClick={saveJob} disabled={saving || saved}>
                {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : saved ? <BookmarkCheck className="h-4 w-4" /> : <Bookmark className="h-4 w-4" />}
                {saved ? "Saved" : "Save job"}
              </Button>
              <Button variant="ghost" onClick={trackApplication} disabled={tracking}>
                {tracking && <Loader2 className="h-4 w-4 animate-spin" />} Track application
              </Button>
            </div>
          </div>
          {message && <p className="mt-3 text-xs text-violet-200">{message}</p>}
        </CardContent>
      </Card>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          {j.description && (
            <Card>
              <CardHeader>
                <CardTitle>Description</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="whitespace-pre-line text-sm text-muted-foreground">{j.description}</p>
              </CardContent>
            </Card>
          )}

          {m && (
            <Card>
              <CardHeader>
                <CardTitle>Match breakdown</CardTitle>
              </CardHeader>
              <CardContent className="space-y-5">
                <div className="flex flex-wrap items-center gap-4">
                  <ScoreRing score={m.overall_score} />
                  <div>
                    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${ELIGIBILITY_BADGE[m.eligibility_status]}`}>
                      {ELIGIBILITY_LABEL[m.eligibility_status]}
                    </span>
                    {m.explanation && <p className="mt-2 max-w-xl text-sm text-muted-foreground">{m.explanation}</p>}
                  </div>
                </div>

                {m.eligibility_reasons.length > 0 && (
                  <ul className="list-disc space-y-1 pl-5 text-xs text-muted-foreground">
                    {m.eligibility_reasons.map((r) => (
                      <li key={r}>{r}</li>
                    ))}
                  </ul>
                )}

                <div className="space-y-3">
                  {m.components.map((c) => (
                    <div key={c.key}>
                      <div className="flex items-center justify-between text-sm">
                        <span>
                          {c.label} <span className="text-xs text-muted-foreground">· weight {Math.round(c.weight * 100)}%</span>
                        </span>
                        <span className="font-medium">{Math.round(c.score * 100)}%</span>
                      </div>
                      <Progress value={c.score * 100} className="mt-1.5" />
                      {c.detail && <p className="mt-1 text-xs text-muted-foreground">{c.detail}</p>}
                    </div>
                  ))}
                </div>

                {m.uncertainty_notes.length > 0 && (
                  <div className="flex items-start gap-2 rounded-lg border border-amber-500/30 bg-amber-500/5 p-3 text-xs text-amber-200">
                    <Info className="mt-0.5 h-4 w-4 shrink-0" />
                    <ul className="space-y-1">
                      {m.uncertainty_notes.map((n) => (
                        <li key={n}>{n}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <p className="text-[10px] text-muted-foreground">
                  Scoring model v{m.scoring_model_version} · deterministic and reproducible
                </p>
              </CardContent>
            </Card>
          )}
        </div>

        <div className="space-y-6">
          {m && (
            <Card>
              <CardHeader>
                <CardTitle>Skill alignment</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <SkillGroup title="Matched" items={m.matched_skills} empty="None yet" />
                <SkillGroup title="Needs verification" items={m.weak_skills} empty="None" />
                <SkillGroup title="Missing" items={m.missing_skills} empty="None" />
              </CardContent>
            </Card>
          )}

          <Card>
            <CardHeader>
              <CardTitle>Details</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              <Row label="Source" value={j.source_name ?? "Unknown"} />
              <Row label="Employment" value={j.employment_type} />
              <Row label="Posted" value={j.posted_at ? relativeTime(j.posted_at) : "Unknown"} />
              <Row label="Last checked" value={j.last_checked_at ? relativeTime(j.last_checked_at) : "Never"} />
              <Row label="Verified" value={j.last_verified_at ? formatDate(j.last_verified_at) : "Not verified"} />
              {j.required_degree && <Row label="Degree" value={j.required_degree} />}
              {j.experience_min_years != null && <Row label="Experience" value={`${j.experience_min_years}+ yrs`} />}
            </CardContent>
          </Card>

          {(j.required_skills.length > 0 || j.preferred_skills.length > 0) && (
            <Card>
              <CardHeader>
                <CardTitle>Stated skills</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {j.required_skills.length > 0 && (
                  <div>
                    <p className="mb-1.5 text-xs uppercase tracking-wide text-muted-foreground">Required</p>
                    <div className="flex flex-wrap gap-1.5">
                      {j.required_skills.map((s) => (
                        <Badge key={s} variant="secondary">
                          {s}
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}
                {j.preferred_skills.length > 0 && (
                  <div>
                    <p className="mb-1.5 text-xs uppercase tracking-wide text-muted-foreground">Preferred</p>
                    <div className="flex flex-wrap gap-1.5">
                      {j.preferred_skills.map((s) => (
                        <Badge key={s} variant="outline">
                          {s}
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}

function SkillGroup({ title, items, empty }: { title: string; items: SkillAlignment[]; empty: string }) {
  return (
    <div>
      <p className="mb-1.5 text-xs uppercase tracking-wide text-muted-foreground">
        {title} ({items.length})
      </p>
      {items.length === 0 ? (
        <p className="text-xs text-muted-foreground">{empty}</p>
      ) : (
        <ul className="space-y-1">
          {items.map((s) => (
            <li key={`${title}-${s.name}`} className="flex items-center justify-between text-sm">
              <span className="truncate">{s.name}</span>
              <span className={`text-xs ${levelColor[s.level] ?? ""}`}>{SKILL_LEVEL_LABEL[s.level]}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-3">
      <span className="text-muted-foreground">{label}</span>
      <span className="truncate text-right font-medium">{value}</span>
    </div>
  );
}
