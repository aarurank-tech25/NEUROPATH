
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

/**
 * Synchronous CSRF cookie reader.
 * The backend cookie may not be accessible from
 * JavaScript running on a different frontend domain.
 */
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

/**
 * Fetch the CSRF token from the backend.
 * Uses credentials so the backend receives its CSRF cookie.
 */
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

/**
 * Clear cached token after authentication changes
 * or a CSRF rejection.
 */
function clearCsrfTokenCache(): void {
  csrfTokenCache = null;
}

// --------------------------------------------------
// CSRF HEADER
// --------------------------------------------------

/**
 * Attach CSRF header to state-changing requests.
 * Fail closed if the backend token cannot be retrieved.
 */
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

/**
 * Read the response body only once.
 */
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

      await attachCsrfHeader(
        headers,
        "POST",
      );

      const response = await fetch(
        `${API_BASE}/api/auth/refresh`,
        {
          method: "POST",
          credentials: "include",
          headers,
        },
      );

      return response.ok;
    } catch {
      return false;
    } finally {
      // The backend rotates the CSRF cookie
      // after a successful refresh.
      clearCsrfTokenCache();
      refreshInFlight = null;
    }
  })();

  return refreshInFlight;
}

// --------------------------------------------------
// LOW-LEVEL API FETCH
// --------------------------------------------------

export async function apiFetch(
  path: string,
  options: RequestInit = {},
  allowRefresh = true,
): Promise<Response> {
  const method = (
    options.method ?? "GET"
  ).toUpperCase();

  const headers = new Headers(
    options.headers,
  );

  if (
    options.body &&
    !(options.body instanceof FormData) &&
    !headers.has("Content-Type")
  ) {
    headers.set(
      "Content-Type",
      "application/json",
    );
  }

  // Login and registration issue fresh cookies.
  // They do not require an existing CSRF token.
  if (!NO_CSRF_PATHS.has(path)) {
    await attachCsrfHeader(
      headers,
      method,
    );
  }

  let response: Response;

  try {
    response = await fetch(
      `${API_BASE}${path}`,
      {
        ...options,
        method,
        headers,
        credentials: "include",
      },
    );
  } catch {
    throw new ApiError(
      "Unable to reach the NEUROPATH server. Verify the backend is running.",
      0,
    );
  }

  // Clear cached CSRF token after successful
  // authentication or logout operations.
  if (
    response.ok &&
    RESET_CSRF_CACHE_PATHS.has(path)
  ) {
    clearCsrfTokenCache();
  }

  // Handle expired access sessions.
  if (
    response.status === 401 &&
    allowRefresh &&
    !NO_REFRESH_PATHS.has(path)
  ) {
    const refreshed =
      await attemptSessionRefresh();

    if (refreshed) {
      return apiFetch(
        path,
        options,
        false,
      );
    }
  }

  // Do not reuse a potentially stale CSRF token.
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

  const data = await readResponseBody(
    response,
  );

  if (!response.ok) {
    const message = parseErrorDetail(
      data,
      `Request failed with status ${response.status}.`,
    );

    throw new ApiError(
      message,
      response.status,
    );
  }

  return data as T;
}
