"use client";

import { useMemo, useState } from "react";
import { Filter, RefreshCw, Search } from "lucide-react";
import { useApi } from "@/hooks/use-api";
import { api, ApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { ListSkeleton } from "@/components/ui/skeleton";
import { EmptyState, ErrorState } from "@/components/ui/states";
import { JobCard } from "@/components/job-card";
import type { JobBrief, JobSourceInfo, Page } from "@/lib/types";

interface Filters {
  q: string;
  city: string;
  work_mode: string;
  employment_type: string;
  entry_level: string;
  is_internship: string;
  salary_min: string;
  sort: string;
  include_demo: boolean;
}

const initial: Filters = {
  q: "",
  city: "",
  work_mode: "",
  employment_type: "",
  entry_level: "",
  is_internship: "",
  salary_min: "",
  sort: "relevance",
  include_demo: true,
};

export default function JobsPage() {
  const [draft, setDraft] = useState<Filters>(initial);
  const [applied, setApplied] = useState<Filters>(initial);
  const [page, setPage] = useState(1);
  const [syncMsg, setSyncMsg] = useState<string | null>(null);
  const [syncing, setSyncing] = useState(false);

  const path = useMemo(() => {
    const p = new URLSearchParams();
    if (applied.q) p.set("q", applied.q);
    if (applied.city) p.set("city", applied.city);
    if (applied.work_mode) p.set("work_mode", applied.work_mode);
    if (applied.employment_type) p.set("employment_type", applied.employment_type);
    if (applied.entry_level) p.set("entry_level", applied.entry_level);
    if (applied.is_internship) p.set("is_internship", applied.is_internship);
    if (applied.salary_min) p.set("salary_min", applied.salary_min);
    p.set("sort", applied.sort);
    p.set("include_demo", String(applied.include_demo));
    p.set("page", String(page));
    p.set("page_size", "12");
    return `/api/v1/jobs?${p.toString()}`;
  }, [applied, page]);

  const { data, loading, error, refetch } = useApi<Page<JobBrief>>(path);
  const sources = useApi<JobSourceInfo[]>("/api/v1/jobs/sources");

  function apply() {
    setPage(1);
    setApplied(draft);
  }

  function reset() {
    setDraft(initial);
    setApplied(initial);
    setPage(1);
  }

  async function syncDemo() {
    setSyncing(true);
    setSyncMsg(null);
    try {
      const res = await api.post<{ message: string }>("/api/v1/jobs/sync-demo");
      setSyncMsg(res.message);
      await refetch();
      await sources.refetch();
    } catch (err) {
      setSyncMsg(err instanceof ApiError ? err.message : "Could not load demonstration listings.");
    } finally {
      setSyncing(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">Jobs</h1>
          <p className="text-sm text-muted-foreground">
            Vacancies from configured sources. Every listing shows its source and freshness.
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={syncDemo} disabled={syncing}>
          <RefreshCw className={`h-4 w-4 ${syncing ? "animate-spin" : ""}`} /> Load demo listings
        </Button>
      </div>

      {syncMsg && <p className="text-xs text-violet-200">{syncMsg}</p>}

      <Card>
        <CardContent className="p-5">
          <div className="grid gap-3 md:grid-cols-3 lg:grid-cols-4">
            <div className="space-y-2 md:col-span-3 lg:col-span-2">
              <Label>Search</Label>
              <div className="relative">
                <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <Input className="pl-9" placeholder="Title or description" value={draft.q} onChange={(e) => setDraft({ ...draft, q: e.target.value })} />
              </div>
            </div>
            <div className="space-y-2">
              <Label>City</Label>
              <Input value={draft.city} onChange={(e) => setDraft({ ...draft, city: e.target.value })} />
            </div>
            <div className="space-y-2">
              <Label>Work mode</Label>
              <Select value={draft.work_mode} onChange={(e) => setDraft({ ...draft, work_mode: e.target.value })}>
                <option value="">Any</option>
                <option value="REMOTE">Remote</option>
                <option value="HYBRID">Hybrid</option>
                <option value="ONSITE">On-site</option>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Employment</Label>
              <Select value={draft.employment_type} onChange={(e) => setDraft({ ...draft, employment_type: e.target.value })}>
                <option value="">Any</option>
                <option value="FULL_TIME">Full time</option>
                <option value="INTERNSHIP">Internship</option>
                <option value="PART_TIME">Part time</option>
                <option value="CONTRACT">Contract</option>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Entry level</Label>
              <Select value={draft.entry_level} onChange={(e) => setDraft({ ...draft, entry_level: e.target.value })}>
                <option value="">Any</option>
                <option value="true">Entry level</option>
                <option value="false">Not entry level</option>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Min salary</Label>
              <Input type="number" value={draft.salary_min} onChange={(e) => setDraft({ ...draft, salary_min: e.target.value })} />
            </div>
            <div className="space-y-2">
              <Label>Sort</Label>
              <Select value={draft.sort} onChange={(e) => setDraft({ ...draft, sort: e.target.value })}>
                <option value="relevance">Best match</option>
                <option value="posted_desc">Newest posted</option>
                <option value="freshness">Recently checked</option>
              </Select>
            </div>
            <div className="flex items-end gap-2">
              <Button className="flex-1" onClick={apply}>
                <Filter className="h-4 w-4" /> Apply
              </Button>
              <Button variant="ghost" onClick={reset}>
                Reset
              </Button>
            </div>
          </div>
          <label className="mt-3 flex items-center gap-2 text-xs text-muted-foreground">
            <input type="checkbox" checked={draft.include_demo} onChange={(e) => setDraft({ ...draft, include_demo: e.target.checked })} />
            Include demonstration listings
          </label>
        </CardContent>
      </Card>

      {sources.data && sources.data.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {sources.data.map((s) => (
            <Badge key={s.key} variant={s.is_demo ? "warning" : s.is_configured ? "success" : "muted"}>
              {s.name}
              {s.is_demo ? " (demo)" : s.is_configured ? " · live" : " · not configured"}
            </Badge>
          ))}
        </div>
      )}

      {loading ? (
        <ListSkeleton count={6} />
      ) : error ? (
        <ErrorState message={error} onRetry={refetch} />
      ) : !data || data.items.length === 0 ? (
        <EmptyState
          title="No vacancies found"
          description="Adjust your filters, or load demonstration listings to explore the matching experience."
        />
      ) : (
        <>
          <div className="flex items-center justify-between text-sm text-muted-foreground">
            <span>
              {data.total} result{data.total === 1 ? "" : "s"}
            </span>
            <span>
              Page {data.page} of {Math.max(1, data.pages)}
            </span>
          </div>
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {data.items.map((job) => (
              <JobCard key={job.id} job={job} />
            ))}
          </div>
          <div className="flex justify-center gap-2">
            <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
              Previous
            </Button>
            <Button variant="outline" size="sm" disabled={page >= data.pages} onClick={() => setPage((p) => p + 1)}>
              Next
            </Button>
          </div>
        </>
      )}
    </div>
  );
}
