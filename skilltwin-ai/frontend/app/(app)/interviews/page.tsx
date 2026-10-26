"use client";

import { useState } from "react";
import { Info, Loader2, MessagesSquare, Send } from "lucide-react";
import { useApi } from "@/hooks/use-api";
import { api, ApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { ListSkeleton } from "@/components/ui/skeleton";
import { EmptyState, ErrorState } from "@/components/ui/states";
import { formatDate } from "@/lib/format";
import type { InterviewResponseItem, MockInterview } from "@/lib/types";

export default function InterviewsPage() {
  const list = useApi<MockInterview[]>("/api/v1/mock-interviews");
  const disclaimer = useApi<{ disclaimer: string }>("/api/v1/mock-interviews/disclaimer");

  const [targetRole, setTargetRole] = useState("");
  const [creating, setCreating] = useState(false);
  const [active, setActive] = useState<MockInterview | null>(null);
  const [answer, setAnswer] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [latest, setLatest] = useState<InterviewResponseItem | null>(null);

  async function create() {
    if (!targetRole.trim()) return;
    setCreating(true);
    setError(null);
    try {
      const res = await api.post<MockInterview>("/api/v1/mock-interviews", {
        target_role: targetRole.trim(),
        question_count: 5,
      });
      setActive(res);
      setLatest(null);
      setAnswer("");
      await list.refetch();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not start the interview.");
    } finally {
      setCreating(false);
    }
  }

  function currentIndex(iv: MockInterview) {
    return iv.responses.length;
  }

  async function submitAnswer() {
    if (!active || !answer.trim()) return;
    setBusy(true);
    setError(null);
    try {
      const idx = currentIndex(active);
      const res = await api.post<InterviewResponseItem>(
        `/api/v1/mock-interviews/${active.id}/answer`,
        { question_index: idx, answer: answer.trim() },
      );
      setLatest(res);
      setAnswer("");
      const refreshed = await api.get<MockInterview>(`/api/v1/mock-interviews/${active.id}`);
      setActive(refreshed);
      await list.refetch();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not submit your answer.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Mock interview</h1>
        <p className="text-sm text-muted-foreground">
          Practise answering role-specific questions and get structured, rubric-based feedback.
        </p>
      </div>

      {disclaimer.data && (
        <div className="flex items-start gap-2 rounded-lg border border-amber-500/30 bg-amber-500/5 p-3 text-xs text-amber-200">
          <Info className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{disclaimer.data.disclaimer}</span>
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Start a new interview</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <div className="flex-1 space-y-2">
            <Label htmlFor="role">Target role</Label>
            <Input id="role" placeholder="Data Analyst" value={targetRole} onChange={(e) => setTargetRole(e.target.value)} />
          </div>
          <Button onClick={create} disabled={creating || !targetRole.trim()}>
            {creating && <Loader2 className="h-4 w-4 animate-spin" />} Start
          </Button>
        </CardContent>
      </Card>

      {error && <p className="text-sm text-rose-300">{error}</p>}

      {active && (
        <Card className="border-violet-500/30">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <MessagesSquare className="h-5 w-5 text-violet-300" /> {active.target_role}
              <Badge variant="secondary">{active.status}</Badge>
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {active.questions.map((q, i) => {
              const answered = active.responses.find((r) => r.question_index === i);
              const isCurrent = i === currentIndex(active);
              if (!answered && !isCurrent) return null;
              return (
                <div key={i} className="rounded-lg border border-border/60 p-4">
                  <p className="text-sm font-medium">
                    Q{i + 1}. {q}
                  </p>
                  {answered ? (
                    <div className="mt-3 space-y-2">
                      <p className="text-sm text-muted-foreground">Your answer: {answered.answer}</p>
                      {answered.score != null && <Badge variant="secondary">Score {Math.round(answered.score)}</Badge>}
                      {answered.feedback && <p className="text-xs text-violet-200">{answered.feedback}</p>}
                    </div>
                  ) : (
                    <div className="mt-3 space-y-2">
                      <textarea
                        rows={4}
                        value={answer}
                        onChange={(e) => setAnswer(e.target.value)}
                        className="w-full rounded-lg border border-input bg-background/60 p-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
                        placeholder="Type your answer…"
                      />
                      <Button size="sm" onClick={submitAnswer} disabled={busy || !answer.trim()}>
                        {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />} Submit answer
                      </Button>
                    </div>
                  )}
                </div>
              );
            })}

            {latest && (
              <div className="rounded-lg border border-border/60 bg-secondary/30 p-4">
                <p className="text-sm font-medium">Latest feedback</p>
                <p className="mt-1 text-sm text-muted-foreground">{latest.feedback ?? "No feedback."}</p>
                {latest.rubric_scores && (
                  <ul className="mt-2 space-y-1 text-xs text-muted-foreground">
                    {Object.entries(latest.rubric_scores).map(([k, v]) => (
                      <li key={k} className="flex justify-between">
                        <span>{k}</span>
                        <span>{v}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}

            {active.status === "COMPLETED" && (
              <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/5 p-4 text-sm text-emerald-200">
                Interview complete{active.overall_score != null ? ` — overall score ${Math.round(active.overall_score)}` : ""}.
              </div>
            )}
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Past interviews</CardTitle>
        </CardHeader>
        <CardContent>
          {list.loading ? (
            <ListSkeleton count={2} />
          ) : list.error ? (
            <ErrorState message={list.error} onRetry={list.refetch} />
          ) : (list.data?.length ?? 0) === 0 ? (
            <EmptyState title="No interviews yet" description="Start one above to practise." />
          ) : (
            <ul className="divide-y divide-border/60">
              {list.data!.map((iv) => (
                <li key={iv.id} className="flex items-center justify-between py-3 text-sm">
                  <div>
                    <p className="font-medium">{iv.target_role}</p>
                    <p className="text-xs text-muted-foreground">{formatDate(iv.created_at)}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    {iv.overall_score != null && <span>{Math.round(iv.overall_score)}</span>}
                    <Badge variant={iv.status === "COMPLETED" ? "success" : "warning"}>{iv.status}</Badge>
                    <Button size="sm" variant="outline" onClick={() => { setActive(iv); setLatest(null); }}>
                      Open
                    </Button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
