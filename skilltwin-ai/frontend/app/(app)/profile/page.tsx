"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { FileText, Loader2, Trash2, Upload } from "lucide-react";
import { useApi } from "@/hooks/use-api";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Progress } from "@/components/ui/progress";
import { formatDate } from "@/lib/format";
import type { Resume, WorkMode } from "@/lib/types";

export default function ProfilePage() {
  const { user, profile, refresh } = useAuth();
  const router = useRouter();
  const resumes = useApi<Resume[]>("/api/v1/resumes");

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
  const [savingProfile, setSavingProfile] = useState(false);
  const [profileMsg, setProfileMsg] = useState<string | null>(null);

  const [pwd, setPwd] = useState({ current_password: "", new_password: "" });
  const [pwdMsg, setPwdMsg] = useState<string | null>(null);
  const [savingPwd, setSavingPwd] = useState(false);

  const [deletePwd, setDeletePwd] = useState("");
  const [deleteConfirm, setDeleteConfirm] = useState(false);
  const [deleteMsg, setDeleteMsg] = useState<string | null>(null);

  const [uploading, setUploading] = useState(false);

  useEffect(() => {
    if (profile) {
      setForm({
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
      });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile]);

  const split = (s: string) => s.split(",").map((x) => x.trim()).filter(Boolean);

  async function saveProfile() {
    setSavingProfile(true);
    setProfileMsg(null);
    try {
      await api.patch("/api/v1/profile", {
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
      });
      await refresh();
      setProfileMsg("Profile updated.");
    } catch (err) {
      setProfileMsg(err instanceof ApiError ? err.message : "Could not save your profile.");
    } finally {
      setSavingProfile(false);
    }
  }

  async function changePassword() {
    setSavingPwd(true);
    setPwdMsg(null);
    try {
      await api.post("/api/v1/users/me/password", pwd);
      setPwd({ current_password: "", new_password: "" });
      setPwdMsg("Password updated.");
    } catch (err) {
      setPwdMsg(err instanceof ApiError ? err.message : "Could not change password.");
    } finally {
      setSavingPwd(false);
    }
  }

  async function uploadResume(file: File) {
    setUploading(true);
    try {
      const body = new FormData();
      body.append("file", file);
      await api.post("/api/v1/resumes", body);
      await resumes.refetch();
      await refresh();
    } finally {
      setUploading(false);
    }
  }

  async function deleteResume(id: number) {
    await api.delete(`/api/v1/resumes/${id}`);
    await resumes.refetch();
  }

  async function deleteAccount() {
    setDeleteMsg(null);
    try {
      await api.delete("/api/v1/users/me", { password: deletePwd, confirm: deleteConfirm });
      router.replace("/");
    } catch (err) {
      setDeleteMsg(err instanceof ApiError ? err.message : "Could not delete your account.");
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Profile</h1>
        <p className="text-sm text-muted-foreground">
          Signed in as {user?.email}. Keep your details current to improve match quality.
        </p>
      </div>

      {profile && (
        <Card>
          <CardContent className="p-5">
            <div className="mb-1 flex justify-between text-sm">
              <span className="text-muted-foreground">Profile completeness</span>
              <span className="font-medium">{profile.profile_completeness}%</span>
            </div>
            <Progress value={profile.profile_completeness} />
          </CardContent>
        </Card>
      )}

      <Tabs defaultValue="details">
        <TabsList>
          <TabsTrigger value="details">Details</TabsTrigger>
          <TabsTrigger value="resume">Resume</TabsTrigger>
          <TabsTrigger value="security">Security</TabsTrigger>
        </TabsList>

        <TabsContent value="details">
          <Card>
            <CardHeader>
              <CardTitle>Personal details</CardTitle>
              <CardDescription>Used across matching, recommendations and job filters.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-4 md:grid-cols-2">
                <FormRow label="Display name">
                  <Input value={form.display_name} onChange={(e) => setForm({ ...form, display_name: e.target.value })} />
                </FormRow>
                <FormRow label="Degree">
                  <Input value={form.degree} onChange={(e) => setForm({ ...form, degree: e.target.value })} />
                </FormRow>
                <FormRow label="Institution">
                  <Input value={form.institution} onChange={(e) => setForm({ ...form, institution: e.target.value })} />
                </FormRow>
                <FormRow label="Graduation year">
                  <Input type="number" value={form.graduation_year} onChange={(e) => setForm({ ...form, graduation_year: e.target.value })} />
                </FormRow>
                <FormRow label="Years of experience">
                  <Input type="number" step="0.5" value={form.experience_years} onChange={(e) => setForm({ ...form, experience_years: e.target.value })} />
                </FormRow>
                <FormRow label="Work mode">
                  <Select value={form.work_mode} onChange={(e) => setForm({ ...form, work_mode: e.target.value as WorkMode })}>
                    <option value="UNKNOWN">No preference</option>
                    <option value="REMOTE">Remote</option>
                    <option value="HYBRID">Hybrid</option>
                    <option value="ONSITE">On-site</option>
                  </Select>
                </FormRow>
                <FormRow label="Target roles">
                  <Input placeholder="Comma-separated" value={form.target_roles} onChange={(e) => setForm({ ...form, target_roles: e.target.value })} />
                </FormRow>
                <FormRow label="Preferred cities">
                  <Input placeholder="Comma-separated" value={form.preferred_cities} onChange={(e) => setForm({ ...form, preferred_cities: e.target.value })} />
                </FormRow>
              </div>
              <FormRow label="Bio">
                <Textarea value={form.bio} onChange={(e) => setForm({ ...form, bio: e.target.value })} />
              </FormRow>
              {profileMsg && <p className="text-sm text-violet-200">{profileMsg}</p>}
              <div className="flex justify-end">
                <Button onClick={saveProfile} disabled={savingProfile}>
                  {savingProfile && <Loader2 className="h-4 w-4 animate-spin" />} Save changes
                </Button>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="resume">
          <Card>
            <CardHeader>
              <CardTitle>Resumes</CardTitle>
              <CardDescription>PDF, DOCX or TXT. Each extraction keeps a source excerpt.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <label className="flex cursor-pointer items-center justify-center gap-2 rounded-xl border border-dashed border-border/70 px-6 py-8 text-sm text-muted-foreground hover:bg-secondary/40">
                <input
                  type="file"
                  accept=".pdf,.docx,.txt"
                  className="hidden"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) void uploadResume(f);
                  }}
                />
                {uploading ? <Loader2 className="h-5 w-5 animate-spin" /> : <Upload className="h-5 w-5" />}
                {uploading ? "Analysing…" : "Upload a resume"}
              </label>

              {resumes.loading ? (
                <p className="text-sm text-muted-foreground">Loading…</p>
              ) : (resumes.data?.length ?? 0) === 0 ? (
                <p className="text-sm text-muted-foreground">No resumes uploaded yet.</p>
              ) : (
                <ul className="divide-y divide-border/60">
                  {resumes.data!.map((r) => (
                    <li key={r.id} className="flex items-center justify-between gap-3 py-3">
                      <div className="flex items-center gap-3">
                        <FileText className="h-5 w-5 text-violet-300" />
                        <div>
                          <p className="text-sm font-medium">{r.original_filename}</p>
                          <p className="text-xs text-muted-foreground">
                            {r.parser ?? "parser unknown"} · {formatDate(r.created_at)}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge variant={r.extraction_status === "COMPLETED" ? "success" : r.extraction_status === "FAILED" ? "danger" : "warning"}>
                          {r.extraction_status}
                        </Badge>
                        {r.used_mock_ai && <Badge variant="muted">mock AI</Badge>}
                        <Button variant="ghost" size="icon" onClick={() => deleteResume(r.id)} aria-label="Delete resume">
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="security">
          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Change password</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <FormRow label="Current password">
                  <Input type="password" value={pwd.current_password} onChange={(e) => setPwd({ ...pwd, current_password: e.target.value })} />
                </FormRow>
                <FormRow label="New password">
                  <Input type="password" value={pwd.new_password} onChange={(e) => setPwd({ ...pwd, new_password: e.target.value })} />
                </FormRow>
                {pwdMsg && <p className="text-sm text-violet-200">{pwdMsg}</p>}
                <Button onClick={changePassword} disabled={savingPwd || !pwd.current_password || !pwd.new_password}>
                  {savingPwd && <Loader2 className="h-4 w-4 animate-spin" />} Update password
                </Button>
              </CardContent>
            </Card>

            <Card className="border-rose-500/30">
              <CardHeader>
                <CardTitle className="text-rose-200">Delete account</CardTitle>
                <CardDescription>
                  This permanently removes your profile, resumes, evidence and applications.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <FormRow label="Confirm with your password">
                  <Input type="password" value={deletePwd} onChange={(e) => setDeletePwd(e.target.value)} />
                </FormRow>
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" checked={deleteConfirm} onChange={(e) => setDeleteConfirm(e.target.checked)} />
                  I understand this cannot be undone.
                </label>
                {deleteMsg && <p className="text-sm text-rose-300">{deleteMsg}</p>}
                <Button variant="destructive" disabled={!deletePwd || !deleteConfirm} onClick={deleteAccount}>
                  Delete my account
                </Button>
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}

function FormRow({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="space-y-2">
      <Label>{label}</Label>
      {children}
    </div>
  );
}
