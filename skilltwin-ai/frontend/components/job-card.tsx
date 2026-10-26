import Link from "next/link";
import { BriefcaseBusiness, MapPin, Wifi } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import { formatSalary, relativeTime } from "@/lib/format";
import type { JobBrief } from "@/lib/types";

const WORK_MODE_LABEL: Record<string, string> = {
  REMOTE: "Remote",
  HYBRID: "Hybrid",
  ONSITE: "On-site",
  UNKNOWN: "Work mode n/a",
};

export function JobCard({ job, className }: { job: JobBrief; className?: string }) {
  const salary = formatSalary(job.salary_min, job.salary_max, job.salary_currency, job.salary_period);
  return (
    <Link
      href={`/jobs/${job.id}`}
      className={cn(
        "card-surface block p-5 transition-colors hover:border-violet-500/40 hover:bg-card/90",
        className,
      )}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="truncate font-medium">{job.title}</h3>
          <p className="mt-0.5 truncate text-sm text-muted-foreground">
            {job.company_name ?? "Company not disclosed"}
          </p>
        </div>
        {job.match_score != null && (
          <div className="flex flex-col items-end">
            <span className="text-lg font-semibold text-violet-200">{Math.round(job.match_score)}%</span>
            <span className="text-[10px] uppercase tracking-wide text-muted-foreground">match</span>
          </div>
        )}
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted-foreground">
        <span className="inline-flex items-center gap-1">
          <MapPin className="h-3.5 w-3.5" />
          {job.location ?? job.city ?? "Location not stated"}
        </span>
        <span className="inline-flex items-center gap-1">
          <Wifi className="h-3.5 w-3.5" />
          {WORK_MODE_LABEL[job.work_mode] ?? job.work_mode}
        </span>
        {salary && <span>{salary}</span>}
      </div>

      {(job.required_skills?.length ?? 0) > 0 && (
        <div className="mt-3 flex flex-wrap gap-1.5">
          {job.required_skills.slice(0, 5).map((s) => (
            <Badge key={s} variant="secondary" className="text-[10px]">
              {s}
            </Badge>
          ))}
          {job.required_skills.length > 5 && (
            <Badge variant="muted" className="text-[10px]">
              +{job.required_skills.length - 5}
            </Badge>
          )}
        </div>
      )}

      <div className="mt-4 flex flex-wrap items-center gap-2">
        {job.is_demo && <Badge variant="warning">Demonstration listing</Badge>}
        <Badge variant="outline" className="text-[10px]">
          <BriefcaseBusiness className="mr-1 h-3 w-3" />
          {job.source_name ?? "Source unknown"}
        </Badge>
        {job.posted_at && (
          <span className="text-[10px] text-muted-foreground">Posted {relativeTime(job.posted_at)}</span>
        )}
      </div>
    </Link>
  );
}
