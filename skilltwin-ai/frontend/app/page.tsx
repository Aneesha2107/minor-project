import Link from "next/link";
import {
  Brain,
  BriefcaseBusiness,
  CheckCircle2,
  Compass,
  FileText,
  LineChart,
  ListChecks,
  ShieldCheck,
  Sparkles,
  Target,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { LandingNav } from "@/components/landing-nav";

const features = [
  {
    icon: FileText,
    title: "Resume intelligence",
    body: "Upload a PDF or DOCX. We extract education, projects, experience, certifications and skills — with a source excerpt for every claim. Nothing is invented.",
  },
  {
    icon: Brain,
    title: "Digital Skill Twin",
    body: "Skills are separated into claimed, resume-supported, assessment-verified and unknown. Evidence is stored over time and recalculated as it changes.",
  },
  {
    icon: BriefcaseBusiness,
    title: "Live hiring intelligence",
    body: "Vacancies are retrieved from authorised job-data providers and normalised with source attribution, freshness and verification status — never fabricated.",
  },
  {
    icon: Target,
    title: "Transparent matching",
    body: "A deterministic engine scores alignment across required skills, assessment evidence, projects, education and preferred skills. Every component is visible.",
  },
  {
    icon: ListChecks,
    title: "Practical verification",
    body: "Prove your SQL ability in a sandboxed challenge that is automatically graded against test cases. No arbitrary LLM scores.",
  },
  {
    icon: Compass,
    title: "Career roadmap",
    body: "Recommendations are derived from the skills that actually appear in your target vacancies and where your evidence is weakest.",
  },
];

const steps = [
  {
    title: "Build your Skill Twin",
    body: "Complete onboarding and upload your resume. We map every claim to the canonical skill catalogue and attach the supporting evidence.",
  },
  {
    title: "Verify with practical challenges",
    body: "Take SQL assessments that run against an isolated database. Passed challenges upgrade a skill to assessment-verified.",
  },
  {
    title: "Discover and match real jobs",
    body: "Browse vacancies from configured job sources, see a transparent match breakdown, and understand exactly which competency is missing.",
  },
  {
    title: "Grow and track applications",
    body: "Follow a prioritised roadmap, save roles, and track every application status — from saved to offer.",
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen">
      <LandingNav />

      <main>
        {/* Hero */}
        <section className="container relative pt-16 pb-20 md:pt-24">
          <div className="mx-auto max-w-3xl text-center animate-fade-in">
            <span className="inline-flex items-center gap-2 rounded-full border border-border bg-secondary/50 px-3 py-1 text-xs text-violet-200">
              <Sparkles className="h-3.5 w-3.5" /> Evidence over estimation
            </span>
            <h1 className="mt-6 text-4xl font-semibold leading-tight md:text-6xl">
              Measure what you can <span className="gradient-text">demonstrably do</span>
            </h1>
            <p className="mx-auto mt-5 max-w-2xl text-base text-muted-foreground md:text-lg">
              SkillTwin AI builds an evolving, evidence-based profile of your professional
              abilities — separating what you claim, what your resume supports, and what
              you have actually verified — then matches you to real vacancies with fully
              transparent scoring.
            </p>
            <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
              <Button asChild size="lg">
                <Link href="/register">Create your Skill Twin</Link>
              </Button>
              <Button asChild size="lg" variant="outline">
                <Link href="/login">Sign in</Link>
              </Button>
            </div>
            <p className="mt-4 text-xs text-muted-foreground">
              Runs in development mode with a deterministic AI provider and clearly-labelled
              demonstration listings — no paid services required to explore.
            </p>
          </div>

          <div className="mx-auto mt-16 grid max-w-4xl grid-cols-2 gap-4 md:grid-cols-4">
            {[
              ["4", "evidence states"],
              ["5", "match components"],
              ["100%", "deterministic scoring"],
              ["0", "fabricated vacancies"],
            ].map(([value, label]) => (
              <div key={label} className="card-surface px-4 py-5 text-center">
                <div className="text-2xl font-semibold gradient-text">{value}</div>
                <div className="mt-1 text-xs text-muted-foreground">{label}</div>
              </div>
            ))}
          </div>
        </section>

        {/* Skill Twin concept */}
        <section className="container py-16" id="skill-twin">
          <div className="grid gap-10 md:grid-cols-2 md:items-center">
            <div>
              <h2 className="text-3xl font-semibold">The Digital Skill Twin</h2>
              <p className="mt-4 text-muted-foreground">
                A keyword platform cannot tell the difference between a skill you listed
                and a skill you can use. The Skill Twin can.
              </p>
              <ul className="mt-6 space-y-3 text-sm">
                {[
                  "Claimed — self-reported only, treated as the weakest evidence.",
                  "Resume-supported — appears in your projects or experience.",
                  "Assessment-verified — you passed a practical, graded challenge.",
                  "Insufficient evidence — we explicitly say when we do not know.",
                ].map((item) => (
                  <li key={item} className="flex items-start gap-3">
                    <CheckCircle2 className="mt-0.5 h-4 w-4 text-violet-300" />
                    <span className="text-muted-foreground">{item}</span>
                  </li>
                ))}
              </ul>
            </div>
            <div className="card-surface p-6">
              <div className="flex items-center justify-between text-sm">
                <span className="font-medium">Skill evidence overview</span>
                <span className="text-muted-foreground">live from your profile</span>
              </div>
              <div className="mt-5 space-y-4">
                {[
                  ["SQL", "Assessment verified", "emerald"],
                  ["Python", "Resume supported", "violet"],
                  ["Power BI", "Insufficient evidence", "slate"],
                ].map(([skill, status]) => (
                  <div key={skill} className="space-y-2">
                    <div className="flex items-center justify-between text-sm">
                      <span>{skill}</span>
                      <span className="text-xs text-muted-foreground">{status}</span>
                    </div>
                    <div className="h-2 overflow-hidden rounded-full bg-secondary">
                      <div
                        className={`h-full rounded-full ${
                          status === "Assessment verified"
                            ? "w-11/12 bg-emerald-400/70"
                            : status === "Resume supported"
                              ? "w-2/3 bg-violet-400/70"
                              : "w-1/5 bg-slate-400/50"
                        }`}
                      />
                    </div>
                  </div>
                ))}
              </div>
              <p className="mt-5 text-xs text-muted-foreground">
                Evidence completeness measures how much proof exists — never an arbitrary
                proficiency score.
              </p>
            </div>
          </div>
        </section>

        {/* Features */}
        <section className="container py-16" id="features">
          <h2 className="text-center text-3xl font-semibold">Built for real career decisions</h2>
          <p className="mx-auto mt-3 max-w-2xl text-center text-muted-foreground">
            Every feature is grounded in data you can inspect — from resume extraction to
            match explanations.
          </p>
          <div className="mt-12 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
            {features.map((f) => (
              <div key={f.title} className="card-surface p-6">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/15 text-violet-200">
                  <f.icon className="h-5 w-5" />
                </div>
                <h3 className="mt-4 font-medium">{f.title}</h3>
                <p className="mt-2 text-sm text-muted-foreground">{f.body}</p>
              </div>
            ))}
          </div>
        </section>

        {/* How it works */}
        <section className="container py-16" id="how-it-works">
          <h2 className="text-center text-3xl font-semibold">How it works</h2>
          <div className="mt-12 grid gap-6 md:grid-cols-2 lg:grid-cols-4">
            {steps.map((s, i) => (
              <div key={s.title} className="relative">
                <div className="card-surface h-full p-6">
                  <div className="text-sm font-semibold text-violet-300">Step {i + 1}</div>
                  <h3 className="mt-2 font-medium">{s.title}</h3>
                  <p className="mt-2 text-sm text-muted-foreground">{s.body}</p>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Hiring intelligence + verification */}
        <section className="container grid gap-6 py-16 md:grid-cols-2">
          <div className="card-surface p-8">
            <BriefcaseBusiness className="h-6 w-6 text-violet-300" />
            <h3 className="mt-4 text-xl font-semibold">Honest hiring intelligence</h3>
            <p className="mt-3 text-sm text-muted-foreground">
              We only show vacancies from job sources that are actually configured. When
              live credentials are absent, the platform says so and offers clearly-labelled
              demonstration listings instead of inventing employers. Every listing carries
              its source, attribution and freshness state.
            </p>
          </div>
          <div className="card-surface p-8">
            <ShieldCheck className="h-6 w-6 text-violet-300" />
            <h3 className="mt-4 text-xl font-semibold">Practical verification, done safely</h3>
            <p className="mt-3 text-sm text-muted-foreground">
              Assessments execute against an isolated, read-only database with statement
              timeouts and resource limits. Your queries never touch the application
              database, and grading is deterministic against expected result sets.
            </p>
          </div>
        </section>

        {/* CTA */}
        <section className="container pb-24">
          <div className="card-surface flex flex-col items-center gap-4 px-8 py-14 text-center">
            <LineChart className="h-7 w-7 text-violet-300" />
            <h2 className="text-3xl font-semibold">Start with evidence, not adjectives</h2>
            <p className="max-w-xl text-sm text-muted-foreground">
              Build your Skill Twin, verify what you can, and see exactly how each
              improvement changes your job matches.
            </p>
            <Button asChild size="lg">
              <Link href="/register">Get started free</Link>
            </Button>
          </div>
        </section>
      </main>

      <footer className="border-t border-border/60">
        <div className="container flex flex-col items-center justify-between gap-3 py-8 text-sm text-muted-foreground md:flex-row">
          <span>SkillTwin AI — evidence-based career intelligence.</span>
          <span>
            Job data is attributed to its source. Demonstration listings are always labelled.
          </span>
        </div>
      </footer>
    </div>
  );
}
