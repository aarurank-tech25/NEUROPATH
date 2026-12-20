import { apiRequest } from "./client";
import type {
  CareerCompareResponse,
  HypotheticalSkill,
  RecommendationHistoryRun,
  RecommendationRunResponse,
  WhatIfSimulateResponse,
} from "../types/recommendation";

export function fetchLatestRecommendations(): Promise<RecommendationRunResponse> {
  return apiRequest<RecommendationRunResponse>("/api/recommendations", {
    method: "GET",
  });
}

export function generateRecommendations(): Promise<RecommendationRunResponse> {
  return apiRequest<RecommendationRunResponse>("/api/recommendations/generate", {
    method: "POST",
  });
}

export function fetchRecommendationHistory(): Promise<RecommendationHistoryRun[]> {
  return apiRequest<RecommendationHistoryRun[]>("/api/recommendations/history", {
    method: "GET",
  });
}

export function compareTwoCareers(
  careerA: string,
  careerB: string,
): Promise<CareerCompareResponse> {
  return apiRequest<CareerCompareResponse>(
    `/api/recommendations/compare?career_a=${encodeURIComponent(careerA)}&career_b=${encodeURIComponent(careerB)}`,
    { method: "GET" },
  );
}

export function runWhatIfSimulation(
  hypotheticalSkills: HypotheticalSkill[],
): Promise<WhatIfSimulateResponse> {
  return apiRequest<WhatIfSimulateResponse>("/api/recommendations/simulate", {
    method: "POST",
    body: JSON.stringify({ hypothetical_skills: hypotheticalSkills }),
  });
}
