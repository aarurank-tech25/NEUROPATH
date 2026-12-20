import type { Profile } from "./auth";

export interface UserSkill {
  id: string;
  skill_id: string;
  name: string;
  category: string;
  proficiency_level: number;
  years_experience: string | number | null;
  source: string;
  created_at: string;
  updated_at: string;
}

export interface SkillCatalogItem {
  id: string;
  name: string;
  category: string;
}

export interface UserSkillCreatePayload {
  name: string;
  category: string;
  proficiency_level: number;
  years_experience?: number | null;
}

export interface UserSkillUpdatePayload {
  proficiency_level?: number;
  years_experience?: number | null;
}

export type ExperienceType =
  | "internship"
  | "full_time"
  | "part_time"
  | "freelance"
  | "research"
  | "project";

export interface ExperienceItem {
  id: string;
  user_id: string;
  entry_type: ExperienceType;
  organization: string;
  role_title: string;
  location: string | null;
  start_date: string;
  end_date: string | null;
  is_current: boolean;
  description: string | null;
  highlights: string[] | null;
  created_at: string;
  updated_at: string;
}

export interface ExperiencePayload {
  entry_type: ExperienceType;
  organization: string;
  role_title: string;
  location?: string | null;
  start_date: string;
  end_date?: string | null;
  is_current: boolean;
  description?: string | null;
  highlights?: string[];
}

export interface AssessmentSummary {
  exists: boolean;
  status: string;
  current_step: number;
  completed_steps: number[];
  progress_percent: number;
  submitted_at: string | null;
}

export interface AssessmentAnswers {
  background?: {
    education_stage?: string;
    degree?: string;
    department?: string;
    graduation_year?: string;
    cgpa_band?: string;
    notable_coursework?: string[];
  };
  technical_profile?: {
    primary_areas?: string[];
    strongest_tools?: string[];
    coding_comfort?: number;
    project_count?: string;
    hands_on_summary?: string;
  };
  strengths_interests?: {
    work_strengths?: string[];
    problem_solving_style?: string;
    collaboration_mode?: string;
    interests?: string[];
  };
  career_preferences?: {
    preferred_domains?: string[];
    target_roles?: string[];
    work_arrangement?: string;
    company_preference?: string;
    location_preference?: string;
  };
  goals_readiness?: {
    one_year_goal?: string;
    long_term_vision?: string;
    weekly_learning_hours?: string;
    target_timeline?: string;
    biggest_challenge?: string;
  };
}

export interface AssessmentResponse {
  exists: boolean;
  id: string | null;
  user_id: string;
  status: string;
  current_step: number;
  completed_steps: number[];
  progress_percent: number;
  answers: AssessmentAnswers;
  submitted_at: string | null;
  updated_at: string | null;
}

export interface FullProfileResponse {
  id: string;
  email: string;
  full_name: string;
  profile: Profile;
  skills: UserSkill[];
  experiences: ExperienceItem[];
  assessment: AssessmentSummary;
  completion_percent: number;
  missing_sections: string[];
}

export interface ProfileUpdatePayload {
  full_name?: string;
  headline?: string | null;
  bio?: string | null;
  current_role?: string | null;
  target_role?: string | null;
  experience_years?: number | null;
  education_level?: string | null;
  location?: string | null;
  linkedin_url?: string | null;
  portfolio_url?: string | null;
  degree?: string | null;
  department?: string | null;
  college?: string | null;
  graduation_year?: number | null;
  cgpa?: number | null;
  soft_skills?: string[];
  interests?: string[];
  career_goals?: string | null;
  preferred_domains?: string[];
  work_style?: string | null;
}
