"use client";

import Link from "next/link";
import { ArrowRight, Database, ListChecks } from "lucide-react";
import { useApi } from "@/hooks/use-api";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ListSkeleton } from "@/components/ui/skeleton";
import { EmptyState, ErrorState } from "@/components/ui/states";
import { relativeTime } from "@/lib/format";
import type { Assessment, Attempt, Difficulty } from "@/lib/types";

const difficultyVariant: Record<Difficulty, "success" | "warning" | "danger"> = {
  BEGINNER: "success",
  INTERMEDIATE: "warning",
  ADVANCED: "danger",
};

export default function AssessmentsPage() {
  const assessments = useApi<Assessment[]>("/api/v1/assessments");
  const attempts = useApi<Attempt[]>("/api/v1/assessments/attempts/mine");

  if (assessments.loading) return <ListSkeleton count={3} />;
  if (assessments.error)
    return <ErrorState message={assessments.error} onRetry={assessments.refetch} />;

  const list = assessments.data ?? [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Practical assessments</h1>
        <p className="text-sm text-muted-foreground">
          Prove a skill in a safe, read-only sandbox. Grading is deterministic against hidden test cases —
          no arbitrary AI scoring.
        </p>
      </div>

      {list.length === 0 ? (
        <EmptyState title="No assessments available" description="Assessments will appear here once published." />
      ) : (
        <div className="grid gap-3 md:grid-cols-2">
          {list.map((a) => (
            <Card key={a.id}>
              <CardContent className="flex h-full flex-col p-5">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h3 className="font-medium">{a.title}</h3>
                    <p className="text-sm text-muted-foreground">{a.skill_name ?? "SQL"}</p>
                  </div>
                  <Badge variant={difficultyVariant[a.difficulty]}>{a.difficulty}</Badge>
                </div>
                <p className="mt-3 line-clamp-3 text-sm text-muted-foreground">{a.task_description}</p>
                <div className="mt-3 flex flex-wrap gap-3 text-xs text-muted-foreground">
                  <span className="inline-flex items-center gap-1">
                    <Database className="h-3.5 w-3.5" /> {a.dataset_schema ? Object.keys(a.dataset_schema).length : 0} tables
                  </span>
                  <span>Pass ≥ {Math.round(a.pass_threshold * 100)}%</span>
                  {a.time_limit_seconds && <span>{a.time_limit_seconds}s limit</span>}
                </div>
                <div className="mt-auto pt-4">
                  <Button asChild className="w-full">
                    <Link href={`/assessments/${a.id}`}>
                      <ListChecks className="h-4 w-4" /> Start assessment
                    </Link>
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      <Card>
        <CardContent className="p-5">
          <h2 className="mb-3 font-medium">Your attempts</h2>
          {attempts.loading ? (
            <p className="text-sm text-muted-foreground">Loading…</p>
          ) : (attempts.data?.length ?? 0) === 0 ? (
            <p className="text-sm text-muted-foreground">You have not attempted any assessments yet.</p>
          ) : (
            <ul className="divide-y divide-border/60">
              {attempts.data!.map((a) => (
                <li key={a.id} className="flex items-center justify-between py-2.5 text-sm">
                  <span className="text-muted-foreground">
                    {a.submitted_at ? relativeTime(a.submitted_at) : relativeTime(a.created_at)}
                  </span>
                  <span className="flex items-center gap-3">
                    {a.score != null && <span>{Math.round(a.score)}%</span>}
                    <Badge variant={a.passed ? "success" : a.passed === false ? "danger" : "muted"}>
                      {a.status}
                    </Badge>
                  </span>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      <p className="flex items-center gap-2 text-xs text-muted-foreground">
        <ArrowRight className="h-3.5 w-3.5" /> Passing an assessment upgrades the matching skill in your Skill Twin to
        assessment-verified.
      </p>
    </div>
  );
}
