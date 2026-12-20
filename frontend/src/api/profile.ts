import { apiRequest } from "./client";
import type {
  AssessmentResponse,
  ExperienceItem,
  ExperiencePayload,
  FullProfileResponse,
  ProfileUpdatePayload,
  SkillCatalogItem,
  UserSkill,
  UserSkillCreatePayload,
  UserSkillUpdatePayload,
} from "../types/profile";

export function fetchFullProfile(): Promise<FullProfileResponse> {
  return apiRequest<FullProfileResponse>("/api/profile", { method: "GET" });
}

export function updateProfile(
  payload: ProfileUpdatePayload,
): Promise<FullProfileResponse> {
  return apiRequest<FullProfileResponse>("/api/profile", {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function fetchSkillCatalog(q = ""): Promise<SkillCatalogItem[]> {
  const qs = q.trim() ? `?q=${encodeURIComponent(q.trim())}` : "";
  return apiRequest<SkillCatalogItem[]>(`/api/skills/catalog${qs}`, {
    method: "GET",
  });
}

export function addUserSkill(
  payload: UserSkillCreatePayload,
): Promise<UserSkill> {
  return apiRequest<UserSkill>("/api/skills", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateUserSkill(
  id: string,
  payload: UserSkillUpdatePayload,
): Promise<UserSkill> {
  return apiRequest<UserSkill>(`/api/skills/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function deleteUserSkill(id: string): Promise<{ message: string }> {
  return apiRequest<{ message: string }>(`/api/skills/${id}`, {
    method: "DELETE",
  });
}

export function createExperience(
  payload: ExperiencePayload,
): Promise<ExperienceItem> {
  return apiRequest<ExperienceItem>("/api/experiences", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateExperience(
  id: string,
  payload: Partial<ExperiencePayload>,
): Promise<ExperienceItem> {
  return apiRequest<ExperienceItem>(`/api/experiences/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function deleteExperience(id: string): Promise<{ message: string }> {
  return apiRequest<{ message: string }>(`/api/experiences/${id}`, {
    method: "DELETE",
  });
}

export function fetchAssessment(): Promise<AssessmentResponse> {
  return apiRequest<AssessmentResponse>("/api/assessment", { method: "GET" });
}

export function saveAssessmentStep(payload: {
  step_number: number;
  data: Record<string, unknown>;
  mark_completed: boolean;
  next_step?: number;
}): Promise<AssessmentResponse> {
  return apiRequest<AssessmentResponse>("/api/assessment/step", {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function submitAssessment(payload: {
  sync_empty_profile_fields: boolean;
}): Promise<AssessmentResponse> {
  return apiRequest<AssessmentResponse>("/api/assessment/submit", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
