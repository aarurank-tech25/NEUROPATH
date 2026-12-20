import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { apiRequest } from "../api/client";

describe("Frontend Cookie & CSRF Security", () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
    Object.defineProperty(document, "cookie", {
      writable: true,
      value: "neuropath_csrf_token=test-csrf-value",
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("sends credentials: include and X-CSRF-Token on state-changing requests", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ message: "Signed out successfully." }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      })
    );
    vi.stubGlobal("fetch", fetchMock);

    await apiRequest<{ message: string }>("/api/auth/logout", {
      method: "POST",
    });

    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [, init] = fetchMock.mock.calls[0];
    expect(init.credentials).toBe("include");
    const headers = new Headers(init.headers);
    expect(headers.get("X-CSRF-Token")).toBe("test-csrf-value");
  });

  it("never stores JWT tokens in localStorage or sessionStorage", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          access_token: "should-not-be-stored",
          expires_in: 900,
          user: { id: "u1", email: "user@example.com", full_name: "User" },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );
    vi.stubGlobal("fetch", fetchMock);

    await apiRequest("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email: "user@example.com", password: "Password!1" }),
    });

    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
  });
});
