import { ApiError, apiFetch, apiRequest } from "./client";
import type {
  CareerListItem,
  ResumeDetailResponse,
  ResumeSkillItem,
  ResumeSummaryItem,
} from "../types/resume";

export function fetchCareers(): Promise<CareerListItem[]> {
  return apiRequest<CareerListItem[]>("/api/careers", { method: "GET" });
}

export function fetchResumes(): Promise<ResumeSummaryItem[]> {
  return apiRequest<ResumeSummaryItem[]>("/api/resumes", { method: "GET" });
}

export function fetchResumeDetail(id: string): Promise<ResumeDetailResponse> {
  return apiRequest<ResumeDetailResponse>(`/api/resumes/${id}`, {
    method: "GET",
  });
}

export async function uploadResumeFile(params: {
  file: File;
  title?: string;
  targetCareerId?: string;
}): Promise<ResumeDetailResponse> {
  const formData = new FormData();
  formData.append("file", params.file);
  if (params.title && params.title.trim()) {
    formData.append("title", params.title.trim());
  }
  if (params.targetCareerId) {
    formData.append("target_career_id", params.targetCareerId);
  }

  const response = await apiFetch("/api/resumes/upload", {
    method: "POST",
    body: formData,
  });

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail =
      data && typeof data === "object" && typeof (data as { detail?: unknown }).detail === "string"
        ? (data as { detail: string }).detail
        : `Upload failed with status ${response.status}.`;
    throw new ApiError(detail, response.status);
  }

  return data as ResumeDetailResponse;
}

export function confirmResumeSkills(
  resumeId: string,
  skills: ResumeSkillItem[],
): Promise<ResumeDetailResponse> {
  return apiRequest<ResumeDetailResponse>(`/api/resumes/${resumeId}/skills`, {
    method: "PATCH",
    body: JSON.stringify({ skills }),
  });
}

export function matchResumeCareer(
  resumeId: string,
  careerId: string,
): Promise<ResumeDetailResponse> {
  return apiRequest<ResumeDetailResponse>(`/api/resumes/${resumeId}/match`, {
    method: "POST",
    body: JSON.stringify({ career_id: careerId }),
  });
}

export function setPrimaryResume(
  resumeId: string,
): Promise<ResumeDetailResponse> {
  return apiRequest<ResumeDetailResponse>(`/api/resumes/${resumeId}/primary`, {
    method: "PATCH",
  });
}

export function deleteResume(resumeId: string): Promise<{ message: string }> {
  return apiRequest<{ message: string }>(`/api/resumes/${resumeId}`, {
    method: "DELETE",
  });
}

export async function downloadResumeReportPdf(
  resumeId: string,
  resumeTitle: string,
): Promise<void> {
  const response = await apiFetch(`/api/resumes/${resumeId}/report`, {
    method: "GET",
  });

  if (!response.ok) {
    const data = await response.json().catch(() => null);
    const detail =
      data && typeof data === "object" && typeof (data as { detail?: unknown }).detail === "string"
        ? (data as { detail: string }).detail
        : `Report download failed with status ${response.status}.`;
    throw new ApiError(detail, response.status);
  }

  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  const safeName = resumeTitle.replace(/[^A-Za-z0-9._-]+/g, "_") || "resume";
  anchor.href = url;
  anchor.download = `NEUROPATH_Report_${safeName}.pdf`;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}
