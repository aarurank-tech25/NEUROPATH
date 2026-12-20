export interface Profile {
  id: string;
  user_id: string;
  headline: string | null;
  bio: string | null;
  current_role: string | null;
  target_role: string | null;
  experience_years: number | null;
  education_level: string | null;
  location: string | null;
  linkedin_url: string | null;
  portfolio_url: string | null;
  onboarding_completed: boolean;

  degree: string | null;
  department: string | null;
  college: string | null;
  graduation_year: number | null;
  cgpa: string | number | null;
  soft_skills: string[] | null;
  interests: string[] | null;
  career_goals: string | null;
  preferred_domains: string[] | null;
  work_style: string | null;

  created_at: string;
  updated_at: string;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  is_verified: boolean;
  last_login_at: string | null;
  created_at: string;
  updated_at: string;
  profile: Profile | null;
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface RegisterPayload {
  full_name: string;
  email: string;
  password: string;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface DashboardCounts {
  skills: number;
  experiences: number;
  resumes: number;
  recommendations: number;
  roadmaps: number;
  available_careers: number;
}

export interface DashboardAssessmentSummary {
  exists: boolean;
  status: string;
  current_step: number;
  progress_percent: number;
  submitted_at: string | null;
}

export interface DashboardTopRecommendation {
  career_title: string;
  domain: string;
  match_score: number;
  readiness_level: string;
  missing_skills_count: number;
}

export interface DashboardOverview {
  user: User;
  counts: DashboardCounts;
  profile_completion_percent: number;
  missing_sections: string[];
  assessment: DashboardAssessmentSummary;
  top_recommendation: DashboardTopRecommendation | null;
  database_connected: boolean;
}
