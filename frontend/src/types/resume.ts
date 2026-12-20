export interface CareerListItem {
  id: string;
  slug: string;
  title: string;
  domain: string;
  experience_level: string | null;
  growth_outlook: string | null;
  description: string | null;
  required_skill_count: number;
}

export interface ResumeSkillItem {
  name: string;
  category: string;
}

export interface ResumeEntryBlock {
  title: string;
  date_range: string | null;
  description: string;
  bullets: string[];
}

export interface ResumeEducationEntry {
  title: string;
  degree: string | null;
  cgpa: string | null;
  graduation_year: string | null;
  details: string | null;
}

export interface ResumeParsedData {
  name: string | null;
  contact: {
    email: string | null;
    phone: string | null;
    linkedin_url: string | null;
    github_url: string | null;
  };
  summary: string | null;
  education: ResumeEducationEntry[];
  technical_skills: ResumeSkillItem[];
  soft_skills: string[];
  projects: ResumeEntryBlock[];
  internships: ResumeEntryBlock[];
  experience: ResumeEntryBlock[];
  certifications: string[];
  detected_sections: string[];
  extraction_warnings?: string[];
  layout_metrics?: {
    page_count: number;
    word_count: number;
    bullet_lines: number;
    avg_words_per_page: number;
    has_multi_page: boolean;
  };
}

export interface QualitySectionScore {
  key: string;
  label: string;
  score: number;
  max_score: number;
}

export interface SkillDistributionItem {
  category: string;
  count: number;
}

export interface QualityRecommendation {
  priority: "high" | "medium" | "low";
  area: string;
  message: string;
}

export interface ResumeAnalysisResults {
  overall_score: number;
  quality_tier: string;
  methodology_note: string;
  sections: QualitySectionScore[];
  skill_distribution: SkillDistributionItem[];
  signals: {
    word_count: number;
    page_count: number;
    bullet_lines: number;
    technical_skill_count: number;
    soft_skill_count: number;
    project_count: number;
    experience_count: number;
    education_count: number;
    certification_count: number;
    action_verb_hits: number;
    quantified_metrics: number;
  };
  missing_sections: string[];
  recommendations: QualityRecommendation[];
}

export interface MatchedCareerSkill {
  name: string;
  category: string;
  is_core: boolean;
  required_level: number;
  importance_weight: number;
}

export interface RelevantProject {
  title: string;
  date_range: string | null;
  matched_skills: string[];
}

export interface CareerMatchResult {
  career_id: string;
  career_slug: string;
  career_title: string;
  domain: string;
  match_score: number;
  skill_coverage_percent: number;
  matched_skill_count: number;
  total_required_skills: number;
  readiness_level: string;
  readiness_note: string;
  matching_skills: MatchedCareerSkill[];
  missing_skills: MatchedCareerSkill[];
  relevant_projects: RelevantProject[];
  recommendations: string[];
  methodology_note: string;
}

export interface ResumeSummaryItem {
  id: string;
  title: string;
  original_filename: string;
  content_type: string | null;
  file_size_bytes: number | null;
  parse_status: string;
  extraction_method: string | null;
  is_scanned: boolean;
  page_count: number | null;
  word_count: number | null;
  quality_score: string | number | null;
  target_career_id: string | null;
  target_career_title: string | null;
  match_score: number | null;
  is_primary: boolean;
  analyzed_at: string | null;
  created_at: string;
}

export interface ResumeDetailResponse {
  id: string;
  user_id: string;
  title: string;
  original_filename: string;
  content_type: string | null;
  file_size_bytes: number | null;
  parse_status: string;
  extraction_method: string | null;
  is_scanned: boolean;
  page_count: number | null;
  word_count: number | null;
  quality_score: string | number | null;
  target_career_id: string | null;
  is_primary: boolean;
  error_message: string | null;
  raw_text: string | null;
  parsed_data: ResumeParsedData | null;
  confirmed_skills: ResumeSkillItem[] | null;
  analysis_results: ResumeAnalysisResults | null;
  career_match: CareerMatchResult | null;
  analyzed_at: string | null;
  created_at: string;
  updated_at: string;
}
