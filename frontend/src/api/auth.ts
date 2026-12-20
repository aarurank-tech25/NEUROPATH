import { apiRequest } from "./client";
import type {
  AuthTokenResponse,
  DashboardOverview,
  LoginPayload,
  RegisterPayload,
  User,
} from "../types/auth";

export async function registerUser(
  payload: RegisterPayload,
): Promise<AuthTokenResponse> {
  return apiRequest<AuthTokenResponse>("/api/auth/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function loginUser(
  payload: LoginPayload,
): Promise<AuthTokenResponse> {
  return apiRequest<AuthTokenResponse>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchCurrentUser(): Promise<User> {
  return apiRequest<User>("/api/auth/me", { method: "GET" });
}

export async function logoutUser(): Promise<{ message: string }> {
  return apiRequest<{ message: string }>("/api/auth/logout", {
    method: "POST",
  });
}

export async function fetchDashboardOverview(): Promise<DashboardOverview> {
  return apiRequest<DashboardOverview>("/api/dashboard/overview", {
    method: "GET",
  });
}
