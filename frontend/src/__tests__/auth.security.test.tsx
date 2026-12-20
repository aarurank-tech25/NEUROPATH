
import {
  describe,
  it,
  expect,
  vi,
  beforeEach,
  afterEach,
} from "vitest";

import { apiRequest } from "../api/client";

describe("Frontend Cookie & CSRF Security", () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it("sends credentials: include and X-CSRF-Token on state-changing requests", async () => {
    const csrfResponse = new Response(
      JSON.stringify({
        csrf_token: "test-csrf-value",
      }),
      {
        status: 200,
        headers: {
          "Content-Type": "application/json",
          "Cache-Control": "no-store",
        },
      },
    );

    const logoutResponse = new Response(
      JSON.stringify({
        message: "Signed out successfully.",
      }),
      {
        status: 200,
        headers: {
          "Content-Type": "application/json",
        },
      },
    );

    const fetchMock = vi.fn()
      .mockResolvedValueOnce(csrfResponse)
      .mockResolvedValueOnce(logoutResponse);

    vi.stubGlobal("fetch", fetchMock);

    await apiRequest<{ message: string }>(
      "/api/auth/logout",
      {
        method: "POST",
      },
    );

    // First request fetches the CSRF token.
    expect(fetchMock).toHaveBeenCalledTimes(2);

    const [csrfUrl, csrfInit] = fetchMock.mock.calls[0];

    expect(String(csrfUrl)).toContain("/api/auth/csrf");
    expect(csrfInit.credentials).toBe("include");
    expect(csrfInit.method).toBe("GET");

    // Second request performs the actual logout.
    const [logoutUrl, logoutInit] = fetchMock.mock.calls[1];

    expect(String(logoutUrl)).toContain("/api/auth/logout");
    expect(logoutInit.credentials).toBe("include");
    expect(logoutInit.method).toBe("POST");

    const headers = new Headers(logoutInit.headers);

    expect(headers.get("X-CSRF-Token")).toBe(
      "test-csrf-value",
    );
  });

  it("never stores JWT tokens in localStorage or sessionStorage", async () => {
    const loginResponse = new Response(
      JSON.stringify({
        access_token: "should-not-be-stored",
        expires_in: 900,
        user: {
          id: "u1",
          email: "user@example.com",
          full_name: "User",
        },
      }),
      {
        status: 200,
        headers: {
          "Content-Type": "application/json",
        },
      },
    );

    const fetchMock = vi.fn().mockResolvedValueOnce(
      loginResponse,
    );

    vi.stubGlobal("fetch", fetchMock);

    await apiRequest(
      "/api/auth/login",
      {
        method: "POST",
        body: JSON.stringify({
          email: "user@example.com",
          password: "Password!1",
        }),
      },
    );

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
  });
});
