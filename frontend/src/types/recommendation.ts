export interface FactorDetail {
  label: string;
  weight_percent: number;
  score: number;
  contribution: number;
  note: string;
}

export interface RecommendationSkill {
  name: string;
  category: string;
  is_core: boolean;
  required_level: number;
  user_level: number;
  source?: string;
  importance_weight: number;
  met_required_level?: boolean;
  gap_levels?: number;
}

export interface RecommendationProject {
  title: string;
  type: string;
  source: string;
  matched_skills: string[];
}

export interface RecommendationItem {
  id: string | null;
  run_id: string | null;
  rank: number;
  career_id: string;
  career_slug: string;
  career_title: string;
  domain: string;
  experience_level: string | null;
  growth_outlook: string | null;
  description: string | null;
  match_score: number;
  readiness_level: string;
  rationale: string;
  why_matches: string[];
  factor_breakdown: Record<string, FactorDetail>;
  matching_skills: RecommendationSkill[];
  missing_skills: RecommendationSkill[];
  relevant_projects: RecommendationProject[];
  suggested_next_steps: string[];
  estimated_learning_hours: number;
  learning_effort: string;
  education_requirement: string;
  required_proficiency_avg: number;
  model_version: string;
  status: string;
  generated_at: string | null;
}

export interface RecommendationRunResponse {
  has_recommendations: boolean;
  run_id: string | null;
  generated_at: string | null;
  model_version: string;
  data_sources_used: string[];
  recommendations: RecommendationItem[];
}

export interface RecommendationHistoryRun {
  run_id: string;
  generated_at: string;
  status: string;
  top_career_title: string;
  top_match_score: number;
  items: RecommendationItem[];
}

export interface CareerCompareResponse {
  career_a: RecommendationItem;
  career_b: RecommendationItem;
  shared_required_skills: string[];
  unique_to_a: string[];
  unique_to_b: string[];
  score_difference: number;
  recommended_choice: string;
}

export interface HypotheticalSkill {
  name: string;
  proficiency_level: number;
  category?: string;
}

export interface WhatIfCareerDelta {
  career_id: string;
  career_title: string;
  domain: string;
  baseline_score: number;
  simulated_score: number;
  delta: number;
  baseline_readiness: string;
  simulated_readiness: string;
  baseline_missing_count: number;
  simulated_missing_count: number;
  newly_matched_skills: string[];
}

export interface WhatIfSimulateResponse {
  simulated_skills_applied: HypotheticalSkill[];
  comparisons: WhatIfCareerDelta[];
  persisted: boolean;
}
