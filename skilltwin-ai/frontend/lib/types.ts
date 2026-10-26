// Shared API types (mirrors the backend Pydantic schemas).

export type UserRole = "STUDENT" | "ADMIN";

export type EvidenceStatus =
  | "CLAIMED"
  | "RESUME_SUPPORTED"
  | "ASSESSMENT_VERIFIED"
  | "NEEDS_REASSESSMENT"
  | "INSUFFICIENT_EVIDENCE";

export type JobStatus =
  | "OPEN_CONFIRMED"
  | "OPEN_UNVERIFIED"
  | "CLOSED_CONFIRMED"
  | "EXPIRED"
  | "STALE"
  | "UNKNOWN";

export type EligibilityStatus =
  | "APPEARS_ELIGIBLE"
  | "POSSIBLE_MISMATCH"
  | "INELIGIBLE_BASED_ON_STATED_REQUIREMENTS"
  | "ELIGIBILITY_UNKNOWN";

export type SkillMatchLevel =
  | "DEMONSTRATED"
  | "RESUME_SUPPORTED"
  | "CLAIMED_UNVERIFIED"
  | "MISSING_EVIDENCE"
  | "NOT_PRESENT";

export type Difficulty = "BEGINNER" | "INTERMEDIATE" | "ADVANCED";
export type WorkMode = "REMOTE" | "HYBRID" | "ONSITE" | "UNKNOWN";
export type EmploymentType =
  | "FULL_TIME"
  | "INTERNSHIP"
  | "PART_TIME"
  | "CONTRACT"
  | "UNKNOWN";

export type RecommendationStatus =
  | "SUGGESTED"
  | "PLANNED"
  | "IN_PROGRESS"
  | "COMPLETED"
  | "DISMISSED";

export type ApplicationStatus =
  | "SAVED"
  | "PLANNED"
  | "APPLIED"
  | "ASSESSMENT"
  | "INTERVIEW"
  | "OFFER"
  | "REJECTED"
  | "WITHDRAWN";

export interface User {
  id: number;
  email: string;
  full_name: string | null;
  role: UserRole;
  onboarding_completed: boolean;
  created_at: string;
}

export interface Profile {
  id: number;
  display_name: string | null;
  degree: string | null;
  institution: string | null;
  graduation_year: number | null;
  experience_years: number | null;
  bio: string | null;
  target_roles: string[];
  preferred_cities: string[];
  preferred_states: string[];
  preferred_country: string | null;
  work_mode: WorkMode;
  employment_preference: string | null;
  expected_salary_min: number | null;
  expected_salary_max: number | null;
  salary_currency: string | null;
  available_from: string | null;
  profile_completeness: number;
}

export interface MeResponse {
  user: User;
  profile: Profile | null;
}

export interface AuthResponse {
  user: User;
  onboarding_required: boolean;
}

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface Resume {
  id: number;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  extraction_status: string;
  extraction_error: string | null;
  parser: string | null;
  ai_provider: string | null;
  used_mock_ai: boolean;
  is_active: boolean;
  reviewed_at: string | null;
  created_at: string;
  extracted?: Record<string, unknown> | null;
}

export interface SkillEvidenceLite {
  id: number;
  source_type: string;
  source_ref: string | null;
  excerpt: string | null;
  confidence: number;
  created_at: string;
}

export interface SkillTwinSkill {
  skill_id: number;
  slug: string;
  name: string;
  category: string | null;
  status: EvidenceStatus;
  self_reported_proficiency: number | null;
  best_assessment_score: number | null;
  assessments_passed: number;
  assessments_attempted: number;
  project_count: number;
  evidence_count: number;
  evidence_completeness: number;
  last_evidence_at: string | null;
  last_assessed_at: string | null;
  has_assessment: boolean;
  suggested_assessment_id: number | null;
  evidence: SkillEvidenceLite[];
  updated_at: string | null;
}

export interface SkillTwin {
  summary: {
    total_skills: number;
    by_status: Record<string, number>;
    verified_count: number;
    resume_supported_count: number;
    claimed_only_count: number;
    evidence_coverage: number;
  };
  skills: SkillTwinSkill[];
  categories: string[];
}

export interface JobBrief {
  id: number;
  title: string;
  company_name: string | null;
  location: string | null;
  city: string | null;
  state: string | null;
  country: string | null;
  work_mode: WorkMode;
  employment_type: EmploymentType;
  is_internship: boolean;
  is_entry_level: boolean | null;
  salary_min: number | null;
  salary_max: number | null;
  salary_currency: string | null;
  salary_period: string | null;
  required_skills: string[];
  preferred_skills: string[];
  posted_at: string | null;
  first_seen_at: string | null;
  last_checked_at: string | null;
  last_verified_at: string | null;
  status: JobStatus;
  verification_status: string;
  is_demo: boolean;
  source_key: string | null;
  source_name: string | null;
  apply_url: string | null;
  match_score: number | null;
  eligibility_status: EligibilityStatus | null;
}

export interface JobDetail extends JobBrief {
  description: string | null;
  description_sha256: string | null;
  experience_min_years: number | null;
  experience_max_years: number | null;
  required_degree: string | null;
  min_graduation_year: number | null;
  application_deadline: string | null;
  source_url: string | null;
  requirements_extracted: Record<string, unknown> | null;
}

export interface SkillAlignment {
  skill_id: number | null;
  name: string;
  requirement_type: string;
  level: SkillMatchLevel;
  evidence_status: string | null;
  best_assessment_score: number | null;
}

export interface MatchComponent {
  key: string;
  label: string;
  weight: number;
  score: number;
  weighted: number;
  detail?: string | null;
}

export interface MatchResponse {
  job_id: number;
  overall_score: number;
  eligibility_status: EligibilityStatus;
  eligibility_reasons: string[];
  components: MatchComponent[];
  matched_skills: SkillAlignment[];
  missing_skills: SkillAlignment[];
  weak_skills: SkillAlignment[];
  explanation: string | null;
  uncertainty_notes: string[];
  scoring_model_version: string;
  calculated_at: string | null;
  job: JobDetail | null;
}

export interface Assessment {
  id: number;
  slug: string;
  title: string;
  skill_id: number;
  skill_name: string | null;
  kind: string;
  difficulty: Difficulty;
  task_description: string;
  dataset_schema: Record<string, string[]> | null;
  hints: string[];
  time_limit_seconds: number | null;
  pass_threshold: number;
  order_index: number;
  sample_questions?: {
    id: number;
    prompt: string | null;
    comparison: string;
    is_hidden: boolean;
  }[];
}

export interface Attempt {
  id: number;
  assessment_id: number;
  status: string;
  score: number | null;
  passed: boolean | null;
  execution_error: string | null;
  duration_ms: number | null;
  submitted_at: string | null;
  created_at: string;
}

export interface TestResult {
  index: number;
  passed: boolean;
  expected_columns: string[];
  actual_columns: string[];
  detail: string | null;
  error: string | null;
}

export interface SubmitResult {
  attempt: Attempt;
  score: number;
  passed: boolean;
  test_results: TestResult[];
  feedback: string;
  skill_updated: boolean;
  matches_recalculated: number;
}

export interface Recommendation {
  id: number;
  skill_id: number | null;
  title: string;
  kind: string;
  description: string | null;
  rationale: string | null;
  related_job_ids: number[];
  priority_score: number;
  status: RecommendationStatus;
  assessment_id: number | null;
  completed_at: string | null;
  created_at: string;
}

export interface Application {
  id: number;
  job_id: number;
  status: ApplicationStatus;
  applied_at: string | null;
  next_action_at: string | null;
  notes: string | null;
  submitted_by_user: boolean;
  created_at: string;
  updated_at: string;
  job_title: string | null;
  company_name: string | null;
  apply_url: string | null;
  is_demo: boolean | null;
}

export interface SavedJob {
  id: number;
  job_id: number;
  note: string | null;
  created_at: string;
}

export interface InterviewResponseItem {
  id: number;
  question_index: number;
  question: string;
  answer: string | null;
  rubric_scores: Record<string, number> | null;
  feedback: string | null;
  score: number | null;
}

export interface MockInterview {
  id: number;
  target_role: string;
  job_id: number | null;
  status: string;
  questions: string[];
  used_mock_ai: boolean;
  overall_score: number | null;
  completed_at: string | null;
  created_at: string;
  responses: InterviewResponseItem[];
}

export interface Dashboard {
  profile_completeness: number;
  onboarding_completed: boolean;
  skill_twin: SkillTwin;
  recommended_vacancies: JobBrief[];
  recent_opportunities: JobBrief[];
  skill_gaps: {
    id: number;
    title: string;
    kind: string;
    rationale: string | null;
    priority_score: number;
    skill_id: number | null;
  }[];
  next_action: {
    title: string;
    rationale: string | null;
    kind: string;
    recommendation_id: number | null;
  } | null;
  assessment_progress: { total_attempts: number; by_status: Record<string, number> };
  applications_summary: { total: number; by_status: Record<string, number> };
  counts: { verified_skills: number; total_skills: number; applications: number };
}

export interface JobSourceInfo {
  key: string;
  name: string;
  is_demo: boolean;
  is_enabled: boolean;
  is_configured: boolean;
  config_status: string | null;
  attribution: string | null;
  last_success_at: string | null;
}

export interface JobSyncLog {
  id: number;
  source_id: number;
  status: string;
  started_at: string;
  finished_at: string | null;
  duration_ms: number | null;
  fetched: number;
  imported: number;
  updated: number;
  duplicates_skipped: number;
  closed: number;
  message: string | null;
}

export interface AuditEvent {
  id: number;
  actor_user_id: number | null;
  action: string;
  target_type: string | null;
  target_id: string | null;
  detail: Record<string, unknown> | null;
  created_at: string;
}

export interface PublicConfig {
  app_env: string;
  database_backend: string;
  ai_provider: string;
  ai_configured: boolean;
  ai_display_name: string;
  ai_is_mock: boolean;
  job_providers: string[];
  adzuna_configured: boolean;
}
