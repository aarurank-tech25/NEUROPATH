
const CSRF_COOKIE_NAME = "neuropath_csrf_token";
const CSRF_HEADER_NAME = "X-CSRF-Token";

const STATE_CHANGING_METHODS = new Set([
  "POST",
  "PUT",
  "PATCH",
  "DELETE",
]);

const API_BASE = (
  import.meta.env.VITE_API_BASE_URL ?? ""
).replace(/\/$/, "");

// --------------------------------------------------
// API ERROR
// --------------------------------------------------

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

// --------------------------------------------------
// CSRF TOKEN MANAGEMENT
// --------------------------------------------------

let csrfTokenCache: string | null = null;
let csrfTokenRequest: Promise<string | null> | null = null;

export function getCsrfToken(): string | null {
  if (csrfTokenCache) {
    return csrfTokenCache;
  }

  try {
    const match = document.cookie
      .split(";")
      .map((part) => part.trim())
      .find((part) =>
        part.startsWith(`${CSRF_COOKIE_NAME}=`),
      );

    if (!match) {
      return null;
    }

    return decodeURIComponent(
      match.slice(CSRF_COOKIE_NAME.length + 1),
    );
  } catch {
    return null;
  }
}

async function fetchCsrfToken(): Promise<string | null> {
  if (csrfTokenCache) {
    return csrfTokenCache;
  }

  if (csrfTokenRequest) {
    return csrfTokenRequest;
  }

  csrfTokenRequest = (async () => {
    try {
      const response = await fetch(
        `${API_BASE}/api/auth/csrf`,
        {
          method: "GET",
          credentials: "include",
          cache: "no-store",
        },
      );

      if (!response.ok) {
        return null;
      }

      const data: { csrf_token?: unknown } =
        await response.json();

      if (
        typeof data.csrf_token !== "string" ||
        !data.csrf_token.trim()
      ) {
        return null;
      }

      csrfTokenCache = data.csrf_token;
      return csrfTokenCache;
    } catch {
      return null;
    } finally {
      csrfTokenRequest = null;
    }
  })();

  return csrfTokenRequest;
}

function clearCsrfTokenCache(): void {
  csrfTokenCache = null;
}

// --------------------------------------------------
// CSRF HEADER
// --------------------------------------------------

async function attachCsrfHeader(
  headers: Headers,
  method: string,
): Promise<void> {
  if (
    !STATE_CHANGING_METHODS.has(
      method.toUpperCase(),
    )
  ) {
    return;
  }

  if (headers.has(CSRF_HEADER_NAME)) {
    return;
  }

  const csrf = await fetchCsrfToken();

  if (!csrf) {
    throw new ApiError(
      "Unable to retrieve CSRF protection token. Please sign in again.",
      403,
    );
  }

  headers.set(CSRF_HEADER_NAME, csrf);
}

// --------------------------------------------------
// AUTHENTICATION PATH CONFIGURATION
// --------------------------------------------------

const NO_CSRF_PATHS = new Set([
  "/api/auth/login",
  "/api/auth/register",
]);

const NO_REFRESH_PATHS = new Set([
  "/api/auth/login",
  "/api/auth/register",
  "/api/auth/refresh",
  "/api/auth/logout",
  "/api/auth/logout-all",
]);

const RESET_CSRF_CACHE_PATHS = new Set([
  "/api/auth/login",
  "/api/auth/register",
  "/api/auth/logout",
  "/api/auth/logout-all",
]);

// --------------------------------------------------
// ERROR RESPONSE HANDLING
// --------------------------------------------------

function parseErrorDetail(
  data: unknown,
  fallback: string,
): string {
  if (
    typeof data === "string" &&
    data.trim()
  ) {
    return data;
  }

  if (
    !data ||
    typeof data !== "object"
  ) {
    return fallback;
  }

  const payload = data as Record<string, unknown>;
  const detail = payload.detail;

  if (typeof detail === "string") {
    return detail;
  }

  if (Array.isArray(detail)) {
    const messages = detail
      .map((item: unknown) => {
        if (
          item &&
          typeof item === "object"
        ) {
          const entry = item as Record<
            string,
            unknown
          >;

          if (typeof entry.msg === "string") {
            return entry.msg;
          }
        }

        return "";
      })
      .filter(Boolean);

    if (messages.length > 0) {
      return messages.join("; ");
    }
  }

  if (typeof payload.message === "string") {
    return payload.message;
  }

  return fallback;
}

async function readResponseBody(
  response: Response,
): Promise<unknown> {
  const body = await response.text();

  if (!body) {
    return undefined;
  }

  try {
    return JSON.parse(body) as unknown;
  } catch {
    return body;
  }
}

// --------------------------------------------------
// SESSION REFRESH
// --------------------------------------------------

let refreshInFlight: Promise<boolean> | null = null;

async function attemptSessionRefresh(): Promise<boolean> {
  if (refreshInFlight) {
    return refreshInFlight;
  }

  refreshInFlight = (async () => {
    try {
      const headers = new Headers();

      await attachCsrfHeader(headers, "POST");

      const response = await fetch(
        `${API_BASE}/api/auth/refresh`,
        {
          method: "POST",
          credentials: "include",
          headers,
          cache: "no-store",
        },
      );

      return response.ok;
    } catch {
      return false;
    } finally {
      clearCsrfTokenCache();
      refreshInFlight = null;
    }
  })();

  return refreshInFlight;
}

// --------------------------------------------------
// LOW-LEVEL API FETCH
// --------------------------------------------------

async function sendApiRequest(
  path: string,
  options: RequestInit,
): Promise<Response> {
  const method = (
    options.method ?? "GET"
  ).toUpperCase();

  const headers = new Headers(options.headers);

  if (
    options.body &&
    !(options.body instanceof FormData) &&
    !headers.has("Content-Type")
  ) {
    headers.set("Content-Type", "application/json");
  }

  if (!NO_CSRF_PATHS.has(path)) {
    await attachCsrfHeader(headers, method);
  }

  try {
    return await fetch(`${API_BASE}${path}`, {
      ...options,
      method,
      headers,
      credentials: "include",
    });
  } catch {
    throw new ApiError(
      "Unable to reach the NEUROPATH server. Verify the backend is running.",
      0,
    );
  }
}

// --------------------------------------------------
// CROSS-TAB SESSION COORDINATION
// --------------------------------------------------

const SESSION_REFRESH_LOCK = "neuropath-session-refresh";

async function handleUnauthorized(
  path: string,
  options: RequestInit,
  originalResponse: Response,
): Promise<Response> {
  // Fallback for browsers without Web Locks.
  if (
    typeof navigator === "undefined" ||
    !navigator.locks
  ) {
    const refreshed = await attemptSessionRefresh();

    return refreshed
      ? sendApiRequest(path, options)
      : originalResponse;
  }

  return navigator.locks.request(
    SESSION_REFRESH_LOCK,
    async () => {
      // Another tab may already have refreshed.
      clearCsrfTokenCache();

      const retryResponse = await sendApiRequest(
        path,
        options,
      );

      if (retryResponse.status !== 401) {
        return retryResponse;
      }

      // Refresh while holding the cross-tab lock.
      const refreshed = await attemptSessionRefresh();

      if (!refreshed) {
        return retryResponse;
      }

      // Retry with newly rotated cookies.
      return sendApiRequest(path, options);
    },
  );
}

// --------------------------------------------------
// PUBLIC API FETCH
// --------------------------------------------------

export async function apiFetch(
  path: string,
  options: RequestInit = {},
  allowRefresh = true,
): Promise<Response> {
  const response = await sendApiRequest(path, options);

  if (
    response.ok &&
    RESET_CSRF_CACHE_PATHS.has(path)
  ) {
    clearCsrfTokenCache();
  }

  if (
    response.status === 401 &&
    allowRefresh &&
    !NO_REFRESH_PATHS.has(path)
  ) {
    return handleUnauthorized(
      path,
      options,
      response,
    );
  }

  if (response.status === 403) {
    clearCsrfTokenCache();
  }

  return response;
}

// --------------------------------------------------
// HIGH-LEVEL API REQUEST
// --------------------------------------------------

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const response = await apiFetch(
    path,
    options,
    true,
  );

  const data = await readResponseBody(response);

  if (!response.ok) {
    const message = parseErrorDetail(
      data,
      `Request failed with status ${response.status}.`,
    );

    throw new ApiError(message, response.status);
  }

  return data as T;
}
