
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

    expect(fetchMock).toHaveBeenCalledTimes(2);

    const [csrfUrl, csrfInit] = fetchMock.mock.calls[0];

    expect(String(csrfUrl)).toContain("/api/auth/csrf");
    expect(csrfInit.credentials).toBe("include");
    expect(csrfInit.method).toBe("GET");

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

  it("uses the cross-tab lock and refreshes the session after a 401 response", async () => {
    const lockRequest = vi.fn(
      async (
        _name: string,
        callback: () => Promise<Response>,
      ) => callback(),
    );

    vi.stubGlobal("navigator", {
      locks: {
        request: lockRequest,
      },
    });

    const fetchMock = vi.fn()
      // First protected request returns 401.
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            detail: "Unauthorized",
          }),
          { status: 401 },
        ),
      )
      // Retry inside the lock also returns 401.
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            detail: "Unauthorized",
          }),
          { status: 401 },
        ),
      )
      // Fetch CSRF token.
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            csrf_token: "refresh-csrf-token",
          }),
          {
            status: 200,
            headers: {
              "Content-Type": "application/json",
            },
          },
        ),
      )
      // Refresh succeeds.
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            message: "Session refreshed",
          }),
          { status: 200 },
        ),
      )
      // Original protected request succeeds.
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            message: "Dashboard loaded",
          }),
          { status: 200 },
        ),
      );

    vi.stubGlobal("fetch", fetchMock);

    const result = await apiRequest<{
      message: string;
    }>("/api/dashboard/overview");

    expect(result.message).toBe("Dashboard loaded");

    expect(lockRequest).toHaveBeenCalledTimes(1);
    expect(lockRequest.mock.calls[0][0]).toBe(
      "neuropath-session-refresh",
    );

    expect(fetchMock).toHaveBeenCalledTimes(5);

    expect(String(fetchMock.mock.calls[2][0])).toContain(
      "/api/auth/csrf",
    );

    expect(String(fetchMock.mock.calls[3][0])).toContain(
      "/api/auth/refresh",
    );

    expect(String(fetchMock.mock.calls[4][0])).toContain(
      "/api/dashboard/overview",
    );
  });
});
