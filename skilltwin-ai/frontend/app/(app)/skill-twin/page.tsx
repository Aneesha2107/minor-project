"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { ChevronDown, Plus, Search, ShieldCheck } from "lucide-react";
import { useApi } from "@/hooks/use-api";
import { api, ApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Progress } from "@/components/ui/progress";
import { ListSkeleton } from "@/components/ui/skeleton";
import { EmptyState, ErrorState } from "@/components/ui/states";
import { EvidenceBadge } from "@/components/evidence-badge";
import { EVIDENCE_STATUS_LABEL } from "@/lib/format";
import type { EvidenceStatus, SkillTwin, SkillTwinSkill } from "@/lib/types";

const STATUS_OPTIONS: (EvidenceStatus | "ALL")[] = [
  "ALL",
  "ASSESSMENT_VERIFIED",
  "RESUME_SUPPORTED",
  "CLAIMED",
  "NEEDS_REASSESSMENT",
  "INSUFFICIENT_EVIDENCE",
];

export default function SkillTwinPage() {
  const { data, loading, error, refetch } = useApi<SkillTwin>("/api/v1/skill-twin");
  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<EvidenceStatus | "ALL">("ALL");
  const [categoryFilter, setCategoryFilter] = useState("ALL");
  const [adding, setAdding] = useState(false);
  const [newSkill, setNewSkill] = useState("");
  const [proficiency, setProficiency] = useState("3");
  const [addError, setAddError] = useState<string | null>(null);

  const skills = useMemo(() => data?.skills ?? [], [data]);

  const categories = useMemo(() => {
    const set = new Set<string>();
    skills.forEach((s) => s.category && set.add(s.category));
    return Array.from(set).sort();
  }, [skills]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return skills.filter((s) => {
      if (q && !s.name.toLowerCase().includes(q)) return false;
      if (statusFilter !== "ALL" && s.status !== statusFilter) return false;
      if (categoryFilter !== "ALL" && s.category !== categoryFilter) return false;
      return true;
    });
  }, [skills, query, statusFilter, categoryFilter]);

  async function addSkill() {
    if (!newSkill.trim()) return;
    setAdding(true);
    setAddError(null);
    try {
      await api.post("/api/v1/skills/claim", {
        skill_name: newSkill.trim(),
        proficiency: Number(proficiency),
      });
      setNewSkill("");
      await refetch();
    } catch (err) {
      setAddError(err instanceof ApiError ? err.message : "Could not add that skill.");
    } finally {
      setAdding(false);
    }
  }

  if (loading) return <ListSkeleton count={5} />;
  if (error || !data) return <ErrorState message={error ?? "Could not load your Skill Twin."} onRetry={refetch} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Skill Twin</h1>
        <p className="text-sm text-muted-foreground">
          Each skill carries its strongest evidence. We never guess a proficiency score.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MiniStat label="Total skills" value={data.summary.total_skills} />
        <MiniStat label="Assessment verified" value={data.summary.verified_count} accent="emerald" />
        <MiniStat label="Resume supported" value={data.summary.resume_supported_count} accent="violet" />
        <MiniStat label="Claimed only" value={data.summary.claimed_only_count} accent="amber" />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Add a skill claim</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
            <div className="flex-1 space-y-2">
              <Label htmlFor="new-skill">Skill name</Label>
              <Input
                id="new-skill"
                placeholder="e.g. SQL, Python, Power BI"
                value={newSkill}
                onChange={(e) => setNewSkill(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="proficiency">Self-rated (1–5)</Label>
              <Select id="proficiency" value={proficiency} onChange={(e) => setProficiency(e.target.value)} className="sm:w-28">
                {[1, 2, 3, 4, 5].map((n) => (
                  <option key={n} value={n}>
                    {n}
                  </option>
                ))}
              </Select>
            </div>
            <Button onClick={addSkill} disabled={adding || !newSkill.trim()}>
              <Plus className="h-4 w-4" /> Add
            </Button>
          </div>
          <p className="text-xs text-muted-foreground">
            Claimed skills are the weakest evidence. Verify them with a practical assessment to raise their status.
          </p>
          {addError && <p className="text-xs text-rose-300">{addError}</p>}
        </CardContent>
      </Card>

      <div className="flex flex-col gap-3 sm:flex-row">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input className="pl-9" placeholder="Search skills" value={query} onChange={(e) => setQuery(e.target.value)} />
        </div>
        <Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value as EvidenceStatus | "ALL")} className="sm:w-56">
          {STATUS_OPTIONS.map((s) => (
            <option key={s} value={s}>
              {s === "ALL" ? "All evidence states" : EVIDENCE_STATUS_LABEL[s]}
            </option>
          ))}
        </Select>
        <Select value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)} className="sm:w-48">
          <option value="ALL">All categories</option>
          {categories.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </Select>
      </div>

      {filtered.length === 0 ? (
        <EmptyState
          title={skills.length === 0 ? "No skills yet" : "No skills match your filters"}
          description={
            skills.length === 0
              ? "Upload a resume or add your first skill claim above."
              : "Try adjusting the search or filters."
          }
        />
      ) : (
        <div className="space-y-3">
          {filtered.map((skill) => (
            <SkillRow key={skill.skill_id} skill={skill} />
          ))}
        </div>
      )}
    </div>
  );
}

function MiniStat({ label, value, accent }: { label: string; value: number; accent?: "emerald" | "violet" | "amber" }) {
  const color =
    accent === "emerald"
      ? "text-emerald-300"
      : accent === "violet"
        ? "text-violet-300"
        : accent === "amber"
          ? "text-amber-300"
          : "text-foreground";
  return (
    <Card>
      <CardContent className="p-5">
        <p className="text-xs uppercase tracking-wide text-muted-foreground">{label}</p>
        <p className={`mt-1 text-2xl font-semibold ${color}`}>{value}</p>
      </CardContent>
    </Card>
  );
}

function SkillRow({ skill }: { skill: SkillTwinSkill }) {
  const [open, setOpen] = useState(false);
  return (
    <Card>
      <CardContent className="p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <p className="font-medium">{skill.name}</p>
              {skill.category && <span className="text-xs text-muted-foreground">· {skill.category}</span>}
            </div>
            <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
              <span>{skill.evidence_count} evidence item(s)</span>
              {skill.project_count > 0 && <span>{skill.project_count} project(s)</span>}
              {skill.assessments_attempted > 0 && (
                <span>
                  {skill.assessments_passed}/{skill.assessments_attempted} assessments passed
                </span>
              )}
              {skill.best_assessment_score != null && <span>Best score {Math.round(skill.best_assessment_score)}</span>}
            </div>
          </div>
          <div className="flex items-center gap-2">
            <EvidenceBadge status={skill.status} />
            {skill.suggested_assessment_id && (
              <Button asChild size="sm" variant="outline">
                <Link href={`/assessments/${skill.suggested_assessment_id}`}>
                  <ShieldCheck className="h-4 w-4" /> Verify
                </Link>
              </Button>
            )}
          </div>
        </div>

        <div className="mt-4">
          <div className="mb-1 flex justify-between text-xs text-muted-foreground">
            <span>Evidence completeness</span>
            <span>{Math.round(skill.evidence_completeness)}%</span>
          </div>
          <Progress value={skill.evidence_completeness} />
        </div>

        {skill.evidence.length > 0 && (
          <button
            className="mt-3 inline-flex items-center gap-1 text-xs text-violet-300 hover:underline"
            onClick={() => setOpen((v) => !v)}
          >
            <ChevronDown className={`h-3.5 w-3.5 transition-transform ${open ? "rotate-180" : ""}`} />
            {open ? "Hide" : "Show"} evidence ({skill.evidence.length})
          </button>
        )}

        {open && (
          <ul className="mt-3 space-y-2 border-t border-border/60 pt-3">
            {skill.evidence.map((e) => (
              <li key={e.id} className="text-xs">
                <div className="flex items-center gap-2">
                  <span className="rounded bg-secondary px-1.5 py-0.5 font-mono text-[10px] uppercase">{e.source_type}</span>
                  <span className="text-muted-foreground">confidence {Math.round(e.confidence * 100)}%</span>
                </div>
                {e.excerpt && <p className="mt-1 text-muted-foreground">“{e.excerpt}”</p>}
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
