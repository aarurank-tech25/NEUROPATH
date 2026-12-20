import { apiRequest } from "./client";

/* eslint-disable @typescript-eslint/no-explicit-any */

export function fetchLearningDashboard(): Promise<any> {
  return apiRequest("/api/learning/dashboard");
}

export function fetchCourses(params?: {
  q?: string;
  category?: string;
  difficulty?: string;
}): Promise<any> {
  const sp = new URLSearchParams();
  if (params?.q) sp.set("q", params.q);
  if (params?.category) sp.set("category", params.category);
  if (params?.difficulty) sp.set("difficulty", params.difficulty);
  const qs = sp.toString();
  return apiRequest(`/api/learning/courses${qs ? `?${qs}` : ""}`);
}

export function fetchCourseDetail(courseId: string): Promise<any> {
  return apiRequest(`/api/learning/courses/${courseId}`);
}

export function enrollCourse(courseId: string): Promise<any> {
  return apiRequest(`/api/learning/courses/${courseId}/enroll`, { method: "POST" });
}

export function fetchEnrollments(): Promise<any[]> {
  return apiRequest("/api/learning/enrollments");
}

export function completeLesson(lessonId: string): Promise<any> {
  return apiRequest(`/api/learning/lessons/${lessonId}/complete`, { method: "POST" });
}

export function fetchRoadmaps(): Promise<any[]> {
  return apiRequest("/api/learning/roadmaps");
}

export function generateRoadmap(careerId?: string): Promise<any> {
  return apiRequest("/api/learning/roadmaps/generate", {
    method: "POST",
    body: JSON.stringify({ career_id: careerId || null }),
  });
}

export function toggleRoadmapStep(stepId: string, isCompleted: boolean): Promise<any> {
  return apiRequest(`/api/learning/roadmaps/steps/${stepId}`, {
    method: "PATCH",
    body: JSON.stringify({ is_completed: isCompleted }),
  });
}

export function fetchQuizzes(): Promise<any[]> {
  return apiRequest("/api/learning/quizzes");
}

export function fetchQuiz(quizId: string): Promise<any> {
  return apiRequest(`/api/learning/quizzes/${quizId}`);
}

export function submitQuiz(
  quizId: string,
  answers: Record<string, string[]>,
): Promise<any> {
  return apiRequest(`/api/learning/quizzes/${quizId}/submit`, {
    method: "POST",
    body: JSON.stringify({ answers }),
  });
}

export function fetchProjects(): Promise<any[]> {
  return apiRequest("/api/learning/projects");
}

export function submitProject(
  projectId: string,
  payload: { description: string; repository_url?: string; demo_url?: string },
): Promise<any> {
  return apiRequest(`/api/learning/projects/${projectId}/submit`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchPlanner(): Promise<any> {
  return apiRequest("/api/learning/planner");
}

export function updatePlannerSettings(payload: {
  weekly_hours_target: number;
  daily_minutes_goal: number;
  preferred_days: string[];
}): Promise<any> {
  return apiRequest("/api/learning/planner/settings", {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function createPlannerTask(payload: {
  title: string;
  description?: string;
  task_type: string;
  scheduled_date: string;
  estimated_minutes: number;
}): Promise<any> {
  return apiRequest("/api/learning/planner/tasks", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updatePlannerTask(
  taskId: string,
  payload: { status?: string; scheduled_date?: string },
): Promise<any> {
  return apiRequest(`/api/learning/planner/tasks/${taskId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function deletePlannerTask(taskId: string): Promise<any> {
  return apiRequest(`/api/learning/planner/tasks/${taskId}`, { method: "DELETE" });
}

export function fetchLearningAnalytics(): Promise<any> {
  return apiRequest("/api/learning/analytics");
}

export function fetchAchievements(): Promise<any> {
  return apiRequest("/api/learning/achievements");
}

export function sendAssistantMessage(payload: {
  message: string;
  course_id?: string;
  lesson_id?: string;
}): Promise<any> {
  return apiRequest("/api/learning/assistant/chat", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
