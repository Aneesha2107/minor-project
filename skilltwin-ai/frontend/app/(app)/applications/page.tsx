"use client";

import Link from "next/link";
import { useState } from "react";
import { ClipboardList, ExternalLink, Trash2 } from "lucide-react";
import { useApi } from "@/hooks/use-api";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Select } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ListSkeleton } from "@/components/ui/skeleton";
import { EmptyState, ErrorState } from "@/components/ui/states";
import { APPLICATION_STATUSES, formatDate } from "@/lib/format";
import type { Application, ApplicationStatus, SavedJob } from "@/lib/types";

const STATUS_VARIANT: Record<ApplicationStatus, "default" | "secondary" | "success" | "muted" | "warning" | "danger" | "outline"> = {
  SAVED: "outline",
  PLANNED: "secondary",
  APPLIED: "default",
  ASSESSMENT: "warning",
  INTERVIEW: "warning",
  OFFER: "success",
  REJECTED: "danger",
  WITHDRAWN: "muted",
};

export default function ApplicationsPage() {
  const apps = useApi<Application[]>("/api/v1/applications");
  const saved = useApi<SavedJob[]>("/api/v1/saved-jobs");
  const [busy, setBusy] = useState<number | null>(null);

  async function updateStatus(id: number, status: ApplicationStatus) {
    setBusy(id);
    try {
      await api.patch(`/api/v1/applications/${id}`, { status });
      await apps.refetch();
    } finally {
      setBusy(null);
    }
  }

  async function removeApp(id: number) {
    setBusy(id);
    try {
      await api.delete(`/api/v1/applications/${id}`);
      await apps.refetch();
    } finally {
      setBusy(null);
    }
  }

  async function removeSaved(id: number) {
    setBusy(id);
    try {
      await api.delete(`/api/v1/saved-jobs/${id}`);
      await saved.refetch();
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Applications</h1>
        <p className="text-sm text-muted-foreground">
          Track every role from saved through to offer. Status changes are recorded, not auto-applied.
        </p>
      </div>

      <Tabs defaultValue="tracker">
        <TabsList>
          <TabsTrigger value="tracker">Tracker ({apps.data?.length ?? 0})</TabsTrigger>
          <TabsTrigger value="saved">Saved ({saved.data?.length ?? 0})</TabsTrigger>
        </TabsList>

        <TabsContent value="tracker">
          {apps.loading ? (
            <ListSkeleton count={3} />
          ) : apps.error ? (
            <ErrorState message={apps.error} onRetry={apps.refetch} />
          ) : (apps.data?.length ?? 0) === 0 ? (
            <EmptyState
              icon={<ClipboardList className="h-5 w-5" />}
              title="No tracked applications"
              description="Open a job and choose “Track application” to start a record."
              action={
                <Button asChild size="sm">
                  <Link href="/jobs">Browse jobs</Link>
                </Button>
              }
            />
          ) : (
            <div className="space-y-3">
              {apps.data!.map((a) => (
                <Card key={a.id}>
                  <CardContent className="flex flex-wrap items-center justify-between gap-3 p-5">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-medium">{a.job_title ?? `Job #${a.job_id}`}</span>
                        {a.is_demo && <Badge variant="warning">Demo</Badge>}
                      </div>
                      <p className="text-sm text-muted-foreground">{a.company_name ?? "Company not disclosed"}</p>
                      <p className="mt-1 text-xs text-muted-foreground">
                        Added {formatDate(a.created_at)}
                        {a.applied_at && ` · Applied ${formatDate(a.applied_at)}`}
                        {a.next_action_at && ` · Next action ${formatDate(a.next_action_at)}`}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge variant={STATUS_VARIANT[a.status]}>{a.status}</Badge>
                      <Select
                        className="h-8 w-40 text-xs"
                        value={a.status}
                        disabled={busy === a.id}
                        onChange={(e) => updateStatus(a.id, e.target.value as ApplicationStatus)}
                      >
                        {APPLICATION_STATUSES.map((s) => (
                          <option key={s} value={s}>
                            {s}
                          </option>
                        ))}
                      </Select>
                      {a.apply_url && (
                        <Button asChild variant="ghost" size="icon" aria-label="Open listing">
                          <a href={a.apply_url} target="_blank" rel="noopener noreferrer">
                            <ExternalLink className="h-4 w-4" />
                          </a>
                        </Button>
                      )}
                      <Button variant="ghost" size="icon" onClick={() => removeApp(a.id)} disabled={busy === a.id} aria-label="Remove">
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </TabsContent>

        <TabsContent value="saved">
          {saved.loading ? (
            <ListSkeleton count={2} />
          ) : (saved.data?.length ?? 0) === 0 ? (
            <EmptyState title="No saved jobs" description="Save roles from a job page to revisit them later." />
          ) : (
            <div className="space-y-3">
              {saved.data!.map((s) => (
                <Card key={s.id}>
                  <CardContent className="flex items-center justify-between gap-3 p-5">
                    <div>
                      <Link href={`/jobs/${s.job_id}`} className="font-medium hover:underline">
                        Job #{s.job_id}
                      </Link>
                      {s.note && <p className="text-sm text-muted-foreground">{s.note}</p>}
                      <p className="text-xs text-muted-foreground">Saved {formatDate(s.created_at)}</p>
                    </div>
                    <Button variant="ghost" size="icon" onClick={() => removeSaved(s.id)} disabled={busy === s.id} aria-label="Remove saved job">
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
