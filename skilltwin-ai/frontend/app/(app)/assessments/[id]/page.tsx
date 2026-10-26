"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { ArrowLeft, CheckCircle2, CircleHelp, Loader2, Play, XCircle } from "lucide-react";
import { useApi } from "@/hooks/use-api";
import { api, ApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { ErrorState } from "@/components/ui/states";
import type { Assessment, SubmitResult } from "@/lib/types";

export default function AssessmentRunnerPage() {
  const params = useParams<{ id: string }>();
  const id = Number(params.id);
  const { data, loading, error, refetch } = useApi<Assessment>(`/api/v1/assessments/${id}`);

  const [query, setQuery] = useState("SELECT *\nFROM ");
  const [result, setResult] = useState<SubmitResult | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function submit() {
    setSubmitting(true);
    setSubmitError(null);
    try {
      const res = await api.post<SubmitResult>(`/api/v1/assessments/${id}/submit`, { query });
      setResult(res);
    } catch (err) {
      setSubmitError(err instanceof ApiError ? err.message : "Submission failed.");
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-52" />
        <Skeleton className="h-40 w-full" />
        <Skeleton className="h-56 w-full" />
      </div>
    );
  }
  if (error || !data) return <ErrorState message={error ?? "Assessment not found."} onRetry={refetch} />;

  const schema = data.dataset_schema ?? {};

  return (
    <div className="space-y-6">
      <Link href="/assessments" className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground">
        <ArrowLeft className="h-4 w-4" /> Back to assessments
      </Link>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">{data.title}</h1>
          <p className="text-sm text-muted-foreground">
            {data.skill_name ?? "SQL"} · pass ≥ {Math.round(data.pass_threshold * 100)}%
          </p>
        </div>
        <Badge variant="secondary">{data.difficulty}</Badge>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <Card>
            <CardHeader>
              <CardTitle>Task</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="whitespace-pre-line text-sm text-muted-foreground">{data.task_description}</p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Your query</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <textarea
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                spellCheck={false}
                rows={10}
                className="w-full rounded-lg border border-input bg-background/60 p-3 font-mono text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
              />
              <div className="flex flex-wrap items-center gap-3">
                <Button onClick={submit} disabled={submitting || !query.trim()}>
                  {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
                  Run &amp; submit
                </Button>
                <p className="text-xs text-muted-foreground">
                  Runs in a read-only, sandboxed database. Only SELECT/WITH queries are permitted.
                </p>
              </div>
              {submitError && <p className="text-sm text-rose-300">{submitError}</p>}
            </CardContent>
          </Card>

          {result && (
            <Card className={result.passed ? "border-emerald-500/30" : "border-rose-500/30"}>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  {result.passed ? (
                    <CheckCircle2 className="h-5 w-5 text-emerald-400" />
                  ) : (
                    <XCircle className="h-5 w-5 text-rose-400" />
                  )}
                  {result.passed ? "Passed" : "Not passed"} — {Math.round(result.score)}%
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <p className="text-sm text-muted-foreground">{result.feedback}</p>
                {result.passed && (
                  <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/5 px-3 py-2 text-sm text-emerald-200">
                    Skill updated to assessment-verified. {result.matches_recalculated} job match(es) recalculated.
                  </div>
                )}
                <ul className="space-y-2">
                  {result.test_results.map((t) => (
                    <li key={t.index} className="flex items-start gap-2 text-sm">
                      {t.passed ? (
                        <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                      ) : (
                        <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
                      )}
                      <div>
                        <span>
                          Test {t.index + 1} {t.passed ? "passed" : "failed"}
                        </span>
                        {t.error ? (
                          <p className="text-xs text-rose-300">{t.error}</p>
                        ) : (
                          <p className="text-xs text-muted-foreground">
                            Expected columns: {t.expected_columns.join(", ") || "—"}
                            {t.actual_columns.length > 0 && <> · Got: {t.actual_columns.join(", ")}</>}
                          </p>
                        )}
                        {t.detail && <p className="text-xs text-muted-foreground">{t.detail}</p>}
                      </div>
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          )}
        </div>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Dataset</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {Object.keys(schema).length === 0 ? (
                <p className="text-sm text-muted-foreground">Schema not provided.</p>
              ) : (
                Object.entries(schema).map(([table, columns]) => (
                  <div key={table}>
                    <p className="font-mono text-sm text-violet-200">{table}</p>
                    <ul className="mt-1 space-y-0.5 font-mono text-xs text-muted-foreground">
                      {columns.map((c) => (
                        <li key={c}>{c}</li>
                      ))}
                    </ul>
                  </div>
                ))
              )}
            </CardContent>
          </Card>

          {data.sample_questions && data.sample_questions.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Sample checks</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {data.sample_questions.map((q) => (
                  <div key={q.id} className="text-sm">
                    {q.prompt && <p className="font-medium">{q.prompt}</p>}
                    <p className="text-xs text-muted-foreground">Comparison: {q.comparison}</p>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}

          {data.hints.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <CircleHelp className="h-4 w-4 text-violet-300" /> Hints
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="list-disc space-y-1 pl-4 text-sm text-muted-foreground">
                  {data.hints.map((h) => (
                    <li key={h}>{h}</li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
