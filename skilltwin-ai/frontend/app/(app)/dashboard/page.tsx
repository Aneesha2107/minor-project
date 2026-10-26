"use client";

import Link from "next/link";
import { useState } from "react";
import {
  ArrowRight,
  Brain,
  ClipboardList,
  ListChecks,
  Sparkles,
  Target,
  TrendingUp,
} from "lucide-react";
import { useApi } from "@/hooks/use-api";
import { api, ApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { ListSkeleton } from "@/components/ui/skeleton";
import { EmptyState, ErrorState } from "@/components/ui/states";
import { EvidenceBadge } from "@/components/evidence-badge";
import { JobCard } from "@/components/job-card";
import { EVIDENCE_STATUS_LABEL } from "@/lib/format";
import type { Dashboard, EvidenceStatus } from "@/lib/types";

export default function DashboardPage() {
  const { data, loading, error, refetch } = useApi<Dashboard>("/api/v1/dashboard");
  const [loadingDemo, setLoadingDemo] = useState(false);
  const [demoMsg, setDemoMsg] = useState<string | null>(null);

  async function loadDemo() {
    setLoadingDemo(true);
    setDemoMsg(null);
    try {
      const res = await api.post<{ message: string }>("/api/v1/jobs/sync-demo");
      setDemoMsg(res.message);
      await refetch();
    } catch (err) {
      setDemoMsg(err instanceof ApiError ? err.message : "Could not load demonstration listings.");
    } finally {
      setLoadingDemo(false);
    }
  }

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="card-surface h-28 animate-pulse" />
        <ListSkeleton count={3} />
      </div>
    );
  }
  if (error || !data) {
    return <ErrorState message={error ?? "Could not load your dashboard."} onRetry={refetch} />;
  }

  const twin = data.skill_twin;
  const topSkills = [...twin.skills].sort((a, b) => b.evidence_completeness - a.evidence_completeness).slice(0, 6);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">Dashboard</h1>
          <p className="text-sm text-muted-foreground">
            A live view of your evidence, opportunities and next best action.
          </p>
        </div>
        <Button asChild>
          <Link href="/jobs">
            Browse jobs <ArrowRight className="h-4 w-4" />
          </Link>
        </Button>
      </div>

      {!data.onboarding_completed && (
        <Card className="border-violet-500/30 bg-violet-500/5">
          <CardContent className="flex flex-wrap items-center justify-between gap-3 p-5">
            <p className="text-sm">Finish your onboarding to get accurate, personalised matches.</p>
            <Button asChild size="sm">
              <Link href="/onboarding">Complete onboarding</Link>
            </Button>
          </CardContent>
        </Card>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard icon={Brain} label="Verified skills" value={`${data.counts.verified_skills}/${data.counts.total_skills}`} hint="Assessment-verified" />
        <StatCard icon={Target} label="Profile completeness" value={`${data.profile_completeness}%`} hint="Complete your profile to improve matches" />
        <StatCard icon={ListChecks} label="Assessments taken" value={String(data.assessment_progress.total_attempts)} hint="Practical, auto-graded" />
        <StatCard icon={ClipboardList} label="Applications" value={String(data.applications_summary.total)} hint="Tracked roles" />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader className="flex-row items-center justify-between space-y-0">
            <CardTitle>Next best action</CardTitle>
            <Badge variant="default">
              <Sparkles className="mr-1 h-3 w-3" /> Derived from your data
            </Badge>
          </CardHeader>
          <CardContent>
            {data.next_action ? (
              <div className="space-y-3">
                <p className="font-medium">{data.next_action.title}</p>
                {data.next_action.rationale && (
                  <p className="text-sm text-muted-foreground">{data.next_action.rationale}</p>
                )}
                <div className="flex gap-2">
                  {data.next_action.kind === "ASSESSMENT" ? (
                    <Button asChild size="sm">
                      <Link href="/assessments">Open assessments</Link>
                    </Button>
                  ) : (
                    <Button asChild size="sm">
                      <Link href="/roadmap">View roadmap</Link>
                    </Button>
                  )}
                </div>
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">You are up to date. Explore new opportunities.</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Skill evidence</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="flex items-baseline justify-between">
              <span className="text-3xl font-semibold">{Math.round(twin.summary.evidence_coverage)}%</span>
              <span className="text-xs text-muted-foreground">evidence coverage</span>
            </div>
            <Progress value={twin.summary.evidence_coverage} />
            <ul className="space-y-1.5 pt-1 text-sm">
              {(Object.keys(twin.summary.by_status) as EvidenceStatus[]).map((k) => (
                <li key={k} className="flex items-center justify-between">
                  <span className="text-muted-foreground">{EVIDENCE_STATUS_LABEL[k]}</span>
                  <span className="font-medium">{twin.summary.by_status[k]}</span>
                </li>
              ))}
            </ul>
            <Button asChild variant="outline" size="sm" className="w-full">
              <Link href="/skill-twin">Open Skill Twin</Link>
            </Button>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader className="flex-row items-center justify-between space-y-0">
          <CardTitle>Recommended vacancies</CardTitle>
          <Button asChild variant="ghost" size="sm">
            <Link href="/jobs">
              View all <ArrowRight className="h-4 w-4" />
            </Link>
          </Button>
        </CardHeader>
        <CardContent>
          {data.recommended_vacancies.length > 0 ? (
            <div className="grid gap-3 md:grid-cols-2">
              {data.recommended_vacancies.map((job) => (
                <JobCard key={job.id} job={job} />
              ))}
            </div>
          ) : (
            <EmptyState
              title="No matches yet"
              description="Load clearly-labelled demonstration listings in development, or wait for live job sources to be configured."
              action={
                <div className="flex flex-col items-center gap-2">
                  <Button size="sm" onClick={loadDemo} disabled={loadingDemo}>
                    {loadingDemo ? "Loading…" : "Load demonstration listings"}
                  </Button>
                  {demoMsg && <p className="text-xs text-muted-foreground">{demoMsg}</p>}
                </div>
              }
            />
          )}
        </CardContent>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Strongest evidence</CardTitle>
          </CardHeader>
          <CardContent>
            {topSkills.length > 0 ? (
              <ul className="divide-y divide-border/60">
                {topSkills.map((s) => (
                  <li key={s.skill_id} className="flex items-center justify-between py-2.5">
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium">{s.name}</p>
                      {s.category && <p className="text-xs text-muted-foreground">{s.category}</p>}
                    </div>
                    <EvidenceBadge status={s.status} />
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-muted-foreground">
                Add skills or upload a resume to start building evidence.
              </p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Priority skill gaps</CardTitle>
          </CardHeader>
          <CardContent>
            {data.skill_gaps.length > 0 ? (
              <ul className="space-y-3">
                {data.skill_gaps.map((g) => (
                  <li key={g.id} className="flex items-start gap-3">
                    <TrendingUp className="mt-0.5 h-4 w-4 text-violet-300" />
                    <div>
                      <p className="text-sm font-medium">{g.title}</p>
                      {g.rationale && <p className="text-xs text-muted-foreground">{g.rationale}</p>}
                    </div>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-muted-foreground">No gaps identified from your current targets.</p>
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Recently discovered</CardTitle>
        </CardHeader>
        <CardContent>
          {data.recent_opportunities.length > 0 ? (
            <div className="grid gap-3 md:grid-cols-2">
              {data.recent_opportunities.map((job) => (
                <JobCard key={job.id} job={job} />
              ))}
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">No recent listings discovered yet.</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function StatCard({
  icon: Icon,
  label,
  value,
  hint,
}: {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  value: string;
  hint?: string;
}) {
  return (
    <Card>
      <CardContent className="p-5">
        <div className="flex items-center justify-between">
          <span className="text-xs uppercase tracking-wide text-muted-foreground">{label}</span>
          <Icon className="h-4 w-4 text-violet-300" />
        </div>
        <div className="mt-2 text-2xl font-semibold">{value}</div>
        {hint && <p className="mt-1 text-xs text-muted-foreground">{hint}</p>}
      </CardContent>
    </Card>
  );
}
