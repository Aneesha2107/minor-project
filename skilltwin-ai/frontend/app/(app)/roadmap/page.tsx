"use client";

import Link from "next/link";
import { useState } from "react";
import { Compass, RefreshCw, Target } from "lucide-react";
import { useApi } from "@/hooks/use-api";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Select } from "@/components/ui/select";
import { ListSkeleton } from "@/components/ui/skeleton";
import { EmptyState, ErrorState } from "@/components/ui/states";
import { Progress } from "@/components/ui/progress";
import type { Recommendation, RecommendationStatus } from "@/lib/types";

const STATUS_VARIANT: Record<RecommendationStatus, "default" | "secondary" | "success" | "muted" | "warning"> = {
  SUGGESTED: "default",
  PLANNED: "secondary",
  IN_PROGRESS: "warning",
  COMPLETED: "success",
  DISMISSED: "muted",
};

export default function RoadmapPage() {
  const [refreshKey, setRefreshKey] = useState("");
  const { data, loading, error, refetch } = useApi<Recommendation[]>(
    `/api/v1/recommendations${refreshKey}`,
  );
  const [updating, setUpdating] = useState<number | null>(null);

  async function setStatus(id: number, status: RecommendationStatus) {
    setUpdating(id);
    try {
      await api.patch(`/api/v1/recommendations/${id}`, { status });
      await refetch();
    } finally {
      setUpdating(null);
    }
  }

  async function regenerate() {
    setRefreshKey("?refresh=true");
    await refetch();
  }

  if (loading) return <ListSkeleton count={3} />;
  if (error) return <ErrorState message={error} onRetry={refetch} />;

  const recs = data ?? [];
  const active = recs.filter((r) => r.status !== "COMPLETED" && r.status !== "DISMISSED");
  const done = recs.filter((r) => r.status === "COMPLETED");

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">Career roadmap</h1>
          <p className="text-sm text-muted-foreground">
            Prioritised from the skills that actually appear in your target vacancies.
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={regenerate}>
          <RefreshCw className="h-4 w-4" /> Regenerate
        </Button>
      </div>

      {recs.length === 0 ? (
        <EmptyState
          icon={<Compass className="h-5 w-5" />}
          title="No recommendations yet"
          description="Match against a few jobs first — your roadmap is derived from the gaps between your targets and your evidence."
          action={
            <Button asChild size="sm">
              <Link href="/jobs">Browse jobs</Link>
            </Button>
          }
        />
      ) : (
        <>
          <div className="grid gap-3">
            {active.map((r) => (
              <Card key={r.id}>
                <CardContent className="p-5">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <Target className="h-4 w-4 text-violet-300" />
                        <h3 className="font-medium">{r.title}</h3>
                        <Badge variant="outline">{r.kind}</Badge>
                      </div>
                      {r.description && <p className="mt-2 text-sm text-muted-foreground">{r.description}</p>}
                      {r.rationale && <p className="mt-1 text-xs text-muted-foreground">{r.rationale}</p>}
                      <div className="mt-3 flex flex-wrap items-center gap-2">
                        {r.related_job_ids.slice(0, 3).map((jid) => (
                          <Link key={jid} href={`/jobs/${jid}`}>
                            <Badge variant="secondary">Job #{jid}</Badge>
                          </Link>
                        ))}
                        {r.assessment_id && (
                          <Button asChild size="sm" variant="outline">
                            <Link href={`/assessments/${r.assessment_id}`}>Take assessment</Link>
                          </Button>
                        )}
                      </div>
                    </div>
                    <div className="w-full sm:w-48">
                      <div className="mb-1 flex justify-between text-xs text-muted-foreground">
                        <span>Priority</span>
                        <span>{Math.round(r.priority_score)}</span>
                      </div>
                      <Progress value={r.priority_score} />
                      <Select
                        className="mt-3 h-8 text-xs"
                        value={r.status}
                        disabled={updating === r.id}
                        onChange={(e) => setStatus(r.id, e.target.value as RecommendationStatus)}
                      >
                        <option value="SUGGESTED">Suggested</option>
                        <option value="PLANNED">Planned</option>
                        <option value="IN_PROGRESS">In progress</option>
                        <option value="COMPLETED">Completed</option>
                        <option value="DISMISSED">Dismissed</option>
                      </Select>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>

          {done.length > 0 && (
            <div>
              <h2 className="mb-3 text-sm font-medium text-muted-foreground">Completed</h2>
              <div className="space-y-2">
                {done.map((r) => (
                  <div key={r.id} className="flex items-center justify-between rounded-lg border border-border/60 px-4 py-2.5 text-sm">
                    <span className="text-muted-foreground line-through">{r.title}</span>
                    <Badge variant="success">Completed</Badge>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
