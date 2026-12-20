import { apiRequest } from "./client";

/* eslint-disable @typescript-eslint/no-explicit-any */

export function fetchPlacementDashboard(): Promise<any> {
  return apiRequest("/api/placement/dashboard");
}

export function fetchJobs(params?: { q?: string; location?: string; listing_type?: string }): Promise<any[]> {
  const sp = new URLSearchParams();
  if (params?.q) sp.set("q", params.q);
  if (params?.location) sp.set("location", params.location);
  if (params?.listing_type) sp.set("listing_type", params.listing_type);
  const qs = sp.toString();
  return apiRequest(`/api/placement/jobs${qs ? `?${qs}` : ""}`);
}

export function fetchCompanies(): Promise<any[]> {
  return apiRequest("/api/placement/companies");
}

export function fetchAtsHistory(): Promise<any[]> {
  return apiRequest("/api/placement/ats");
}

export function runAtsAnalysis(payload: {
  resume_id: string;
  job_title: string;
  job_description: string;
}): Promise<any> {
  return apiRequest("/api/placement/ats/analyze", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchApplications(): Promise<any[]> {
  return apiRequest("/api/placement/applications");
}

export function createApplication(payload: {
  job_id?: string;
  company_name: string;
  role_title: string;
  stage?: string;
  notes?: string;
}): Promise<any> {
  return apiRequest("/api/placement/applications", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateApplication(
  id: string,
  payload: { stage?: string; notes?: string },
): Promise<any> {
  return apiRequest(`/api/placement/applications/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function deleteApplication(id: string): Promise<any> {
  return apiRequest(`/api/placement/applications/${id}`, { method: "DELETE" });
}

export function fetchScheduledInterviews(): Promise<any[]> {
  return apiRequest("/api/placement/interviews/schedule");
}

export function scheduleInterview(payload: {
  company_name: string;
  role_title: string;
  round_name: string;
  scheduled_at: string;
  duration_minutes: number;
  notes?: string;
}): Promise<any> {
  return apiRequest("/api/placement/interviews/schedule", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchMockInterviews(): Promise<any[]> {
  return apiRequest("/api/placement/mock-interviews");
}

export function startMockInterview(payload: {
  mode: string;
  target_role: string;
  company_name?: string;
  duration_minutes: number;
}): Promise<any> {
  return apiRequest("/api/placement/mock-interviews", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function answerMockQuestion(
  sessionId: string,
  questionId: string,
  answerText: string,
): Promise<any> {
  return apiRequest(`/api/placement/mock-interviews/${sessionId}/answer`, {
    method: "POST",
    body: JSON.stringify({ question_id: questionId, answer_text: answerText }),
  });
}

export function fetchTechAssessments(): Promise<any[]> {
  return apiRequest("/api/placement/assessments");
}

export function submitTechAssessment(
  assessmentId: string,
  answers: Record<string, string>,
): Promise<any> {
  return apiRequest(`/api/placement/assessments/${assessmentId}/submit`, {
    method: "POST",
    body: JSON.stringify({ answers }),
  });
}

export function sendPlacementCoach(message: string): Promise<any> {
  return apiRequest("/api/placement/coach/chat", {
    method: "POST",
    body: JSON.stringify({ message }),
  });
}
