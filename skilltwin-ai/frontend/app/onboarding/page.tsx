"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Check, Loader2, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Progress } from "@/components/ui/progress";
import { useAuth } from "@/lib/auth";
import { api, ApiError } from "@/lib/api";
import type { MeResponse, WorkMode } from "@/lib/types";

const steps = ["Profile", "Targets", "Resume", "Finish"];

export default function OnboardingPage() {
  const { user, profile, loading, refresh } = useAuth();
  const router = useRouter();
  const [step, setStep] = useState(0);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadMsg, setUploadMsg] = useState<string | null>(null);

  const [form, setForm] = useState({
    display_name: "",
    degree: "",
    institution: "",
    graduation_year: "",
    experience_years: "",
    bio: "",
    target_roles: "",
    preferred_cities: "",
    work_mode: "UNKNOWN" as WorkMode,
    employment_preference: "FULL_TIME",
  });

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [loading, user, router]);

  useEffect(() => {
    if (profile) {
      setForm((f) => ({
        ...f,
        display_name: profile.display_name ?? user?.full_name ?? "",
        degree: profile.degree ?? "",
        institution: profile.institution ?? "",
        graduation_year: profile.graduation_year ? String(profile.graduation_year) : "",
        experience_years: profile.experience_years != null ? String(profile.experience_years) : "",
        bio: profile.bio ?? "",
        target_roles: (profile.target_roles ?? []).join(", "),
        preferred_cities: (profile.preferred_cities ?? []).join(", "),
        work_mode: profile.work_mode ?? "UNKNOWN",
        employment_preference: profile.employment_preference ?? "FULL_TIME",
      }));
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile]);

  function set<K extends keyof typeof form>(key: K, value: (typeof form)[K]) {
    setForm((f) => ({ ...f, [key]: value }));
  }

  const split = (s: string) =>
    s
      .split(",")
      .map((x) => x.trim())
      .filter(Boolean);

  async function save(markComplete: boolean) {
    setSaving(true);
    setError(null);
    try {
      const payload: Record<string, unknown> = {
        display_name: form.display_name || null,
        degree: form.degree || null,
        institution: form.institution || null,
        graduation_year: form.graduation_year ? Number(form.graduation_year) : null,
        experience_years: form.experience_years ? Number(form.experience_years) : null,
        bio: form.bio || null,
        target_roles: split(form.target_roles),
        preferred_cities: split(form.preferred_cities),
        work_mode: form.work_mode,
        employment_preference: form.employment_preference,
        mark_onboarding_complete: markComplete,
      };
      await api.patch<MeResponse>("/api/v1/users/me", payload);
      await refresh();
      if (markComplete) router.replace("/dashboard");
      else setStep((s) => s + 1);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save your details.");
    } finally {
      setSaving(false);
    }
  }

  async function uploadResume(file: File) {
    setUploading(true);
    setUploadMsg(null);
    try {
      const body = new FormData();
      body.append("file", file);
      await api.post("/api/v1/resumes", body);
      setUploadMsg("Resume analysed. We extracted your skills and evidence.");
      await refresh();
    } catch (err) {
      setUploadMsg(err instanceof ApiError ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  }

  if (loading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-violet-300" />
      </div>
    );
  }

  return (
    <div className="mx-auto flex min-h-screen max-w-2xl flex-col px-6 py-10">
      <div className="mb-8 flex items-center gap-2 font-semibold">
        <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/20 text-violet-200">
          <Sparkles className="h-4 w-4" />
        </span>
        SkillTwin AI
      </div>

      <div className="mb-6">
        <div className="mb-2 flex justify-between text-xs text-muted-foreground">
          {steps.map((s, i) => (
            <span key={s} className={i <= step ? "text-violet-200" : undefined}>
              {s}
            </span>
          ))}
        </div>
        <Progress value={((step + 1) / steps.length) * 100} />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>
            {step === 0 && "Tell us about you"}
            {step === 1 && "What are you aiming for?"}
            {step === 2 && "Add your resume (optional)"}
            {step === 3 && "You're all set"}
          </CardTitle>
          <CardDescription>
            {step === 0 && "This shapes your Skill Twin and the vacancies we surface."}
            {step === 1 && "We use this to filter and rank real opportunities for you."}
            {step === 2 && "Upload a PDF or DOCX. Every extracted claim keeps a source excerpt."}
            {step === 3 && "You can refine everything later from your profile."}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {step === 0 && (
            <>
              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2 md:col-span-2">
                  <Label htmlFor="display_name">Display name</Label>
                  <Input id="display_name" value={form.display_name} onChange={(e) => set("display_name", e.target.value)} />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="degree">Degree</Label>
                  <Input id="degree" placeholder="B.Tech Computer Science" value={form.degree} onChange={(e) => set("degree", e.target.value)} />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="institution">Institution</Label>
                  <Input id="institution" value={form.institution} onChange={(e) => set("institution", e.target.value)} />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="graduation_year">Graduation year</Label>
                  <Input id="graduation_year" type="number" placeholder="2026" value={form.graduation_year} onChange={(e) => set("graduation_year", e.target.value)} />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="experience_years">Years of experience</Label>
                  <Input id="experience_years" type="number" step="0.5" placeholder="0" value={form.experience_years} onChange={(e) => set("experience_years", e.target.value)} />
                </div>
              </div>
              <div className="space-y-2">
                <Label htmlFor="bio">Short bio</Label>
                <Textarea id="bio" placeholder="A sentence or two about your interests." value={form.bio} onChange={(e) => set("bio", e.target.value)} />
              </div>
            </>
          )}

          {step === 1 && (
            <>
              <div className="space-y-2">
                <Label htmlFor="target_roles">Target roles</Label>
                <Input id="target_roles" placeholder="Data Analyst, Business Analyst" value={form.target_roles} onChange={(e) => set("target_roles", e.target.value)} />
                <p className="text-xs text-muted-foreground">Comma-separated.</p>
              </div>
              <div className="space-y-2">
                <Label htmlFor="preferred_cities">Preferred cities</Label>
                <Input id="preferred_cities" placeholder="Bengaluru, Pune" value={form.preferred_cities} onChange={(e) => set("preferred_cities", e.target.value)} />
                <p className="text-xs text-muted-foreground">Comma-separated.</p>
              </div>
              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="work_mode">Work mode</Label>
                  <Select id="work_mode" value={form.work_mode} onChange={(e) => set("work_mode", e.target.value as WorkMode)}>
                    <option value="UNKNOWN">No preference</option>
                    <option value="REMOTE">Remote</option>
                    <option value="HYBRID">Hybrid</option>
                    <option value="ONSITE">On-site</option>
                  </Select>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="employment_preference">Employment type</Label>
                  <Select id="employment_preference" value={form.employment_preference} onChange={(e) => set("employment_preference", e.target.value)}>
                    <option value="FULL_TIME">Full time</option>
                    <option value="INTERNSHIP">Internship</option>
                    <option value="PART_TIME">Part time</option>
                    <option value="CONTRACT">Contract</option>
                  </Select>
                </div>
              </div>
            </>
          )}

          {step === 2 && (
            <div className="space-y-3">
              <label className="flex cursor-pointer flex-col items-center justify-center gap-2 rounded-xl border border-dashed border-border/70 px-6 py-10 text-center hover:bg-secondary/40">
                <input
                  type="file"
                  accept=".pdf,.docx,.txt"
                  className="hidden"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) void uploadResume(file);
                  }}
                />
                {uploading ? (
                  <Loader2 className="h-6 w-6 animate-spin text-violet-300" />
                ) : (
                  <span className="text-sm text-muted-foreground">
                    Click to upload a PDF, DOCX or TXT resume
                  </span>
                )}
              </label>
              {uploadMsg && <p className="text-sm text-violet-200">{uploadMsg}</p>}
              <p className="text-xs text-muted-foreground">
                You can skip this and upload later. Demonstration AI is used unless a provider is configured.
              </p>
            </div>
          )}

          {step === 3 && (
            <ul className="space-y-3 text-sm">
              {[
                "Your Skill Twin is ready to build.",
                "Take a practical SQL assessment to verify a skill.",
                "Browse real vacancies and see a transparent match breakdown.",
              ].map((t) => (
                <li key={t} className="flex items-start gap-3">
                  <Check className="mt-0.5 h-4 w-4 text-violet-300" />
                  <span className="text-muted-foreground">{t}</span>
                </li>
              ))}
            </ul>
          )}

          {error && (
            <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-sm text-rose-200">
              {error}
            </div>
          )}

          <div className="flex items-center justify-between pt-2">
            <Button variant="ghost" onClick={() => setStep((s) => Math.max(0, s - 1))} disabled={step === 0 || saving}>
              Back
            </Button>
            {step < 3 ? (
              <Button onClick={() => save(false)} disabled={saving}>
                {saving && <Loader2 className="h-4 w-4 animate-spin" />}
                Continue
              </Button>
            ) : (
              <Button onClick={() => save(true)} disabled={saving}>
                {saving && <Loader2 className="h-4 w-4 animate-spin" />}
                Enter SkillTwin AI
              </Button>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
