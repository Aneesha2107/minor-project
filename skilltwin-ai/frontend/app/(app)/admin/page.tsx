"use client";

import { useState } from "react";
import { Database, RefreshCw, ShieldCheck } from "lucide-react";
import { useApi } from "@/hooks/use-api";
import { api, ApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ListSkeleton } from "@/components/ui/skeleton";
import { ErrorState } from "@/components/ui/states";
import { relativeTime } from "@/lib/format";
import type { AuditEvent, JobSourceInfo, JobSyncLog } from "@/lib/types";

interface AdminOverview {
  sources: {
    key: string;
    name: string;
    is_demo: boolean;
    is_enabled: boolean;
    is_configured: boolean;
    requires_credentials: boolean;
    config_status: string | null;
    attribution: string | null;
    last_success_at: string | null;
    last_error: string | null;
  }[];
  recent_syncs: JobSyncLog[];
  total_jobs: number;
  demo_jobs: number;
  live_jobs: number;
  total_users: number;
  config: Record<string, unknown>;
}

export default function AdminPage() {
  const { data, loading, error, status, refetch } = useApi<AdminOverview>("/api/v1/admin/overview");
  const audit = useApi<AuditEvent[]>("/api/v1/admin/audit-events");
  const [syncing, setSyncing] = useState<string | null>(null);
  const [syncMsg, setSyncMsg] = useState<string | null>(null);

  async function triggerSync(key: string) {
    setSyncing(key);
    setSyncMsg(null);
    try {
      const log = await api.post<JobSyncLog>(`/api/v1/admin/sources/${key}/sync`);
      setSyncMsg(`${key}: ${log.status} — imported ${log.imported}, updated ${log.updated}`);
      await refetch();
      await audit.refetch();
    } catch (err) {
      setSyncMsg(err instanceof ApiError ? err.message : "Sync failed.");
    } finally {
      setSyncing(null);
    }
  }

  if (loading) return <ListSkeleton count={4} />;
  if (status === 403) {
    return <ErrorState message="You do not have administrator access." />;
  }
  if (error || !data) return <ErrorState message={error ?? "Could not load admin data."} onRetry={refetch} />;

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2">
        <ShieldCheck className="h-5 w-5 text-violet-300" />
        <h1 className="text-2xl font-semibold">Admin</h1>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Metric label="Total jobs" value={data.total_jobs} />
        <Metric label="Live jobs" value={data.live_jobs} />
        <Metric label="Demo jobs" value={data.demo_jobs} />
        <Metric label="Users" value={data.total_users} />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Job sources</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {syncMsg && <p className="text-xs text-violet-200">{syncMsg}</p>}
          {data.sources.map((s) => (
            <div key={s.key} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border/60 p-4">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-medium">{s.name}</span>
                  {s.is_demo && <Badge variant="warning">demo</Badge>}
                  {s.is_configured ? <Badge variant="success">configured</Badge> : <Badge variant="muted">not configured</Badge>}
                </div>
                <p className="mt-1 text-xs text-muted-foreground">
                  {s.attribution ?? "No attribution"}
                  {s.last_success_at && ` · last success ${relativeTime(s.last_success_at)}`}
                </p>
                {s.config_status && <p className="text-xs text-muted-foreground">{s.config_status}</p>}
                {s.last_error && <p className="text-xs text-rose-300">{s.last_error}</p>}
              </div>
              <Button size="sm" variant="outline" onClick={() => triggerSync(s.key)} disabled={syncing === s.key || !s.is_enabled}>
                <RefreshCw className={`h-4 w-4 ${syncing === s.key ? "animate-spin" : ""}`} /> Sync
              </Button>
            </div>
          ))}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Recent syncs</CardTitle>
        </CardHeader>
        <CardContent>
          {data.recent_syncs.length === 0 ? (
            <p className="text-sm text-muted-foreground">No sync runs recorded.</p>
          ) : (
            <ul className="divide-y divide-border/60">
              {data.recent_syncs.map((s) => (
                <li key={s.id} className="flex items-center justify-between py-2.5 text-sm">
                  <span className="text-muted-foreground">{relativeTime(s.started_at)}</span>
                  <span className="flex items-center gap-3">
                    <span>+{s.imported} / ~{s.updated}</span>
                    <Badge variant={s.status === "SUCCESS" ? "success" : s.status === "FAILED" ? "danger" : "warning"}>
                      {s.status}
                    </Badge>
                  </span>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Database className="h-4 w-4 text-violet-300" /> Recent audit events
          </CardTitle>
        </CardHeader>
        <CardContent>
          {audit.loading ? (
            <p className="text-sm text-muted-foreground">Loading…</p>
          ) : (audit.data?.length ?? 0) === 0 ? (
            <p className="text-sm text-muted-foreground">No audit events.</p>
          ) : (
            <ul className="divide-y divide-border/60">
              {audit.data!.slice(0, 20).map((e) => (
                <li key={e.id} className="flex items-center justify-between py-2 text-sm">
                  <span>
                    <span className="font-mono text-xs text-violet-200">{e.action}</span>
                    {e.target_type && <span className="ml-2 text-muted-foreground">{e.target_type}</span>}
                  </span>
                  <span className="text-xs text-muted-foreground">{relativeTime(e.created_at)}</span>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <Card>
      <CardContent className="p-5">
        <p className="text-xs uppercase tracking-wide text-muted-foreground">{label}</p>
        <p className="mt-1 text-2xl font-semibold">{value}</p>
      </CardContent>
    </Card>
  );
}
