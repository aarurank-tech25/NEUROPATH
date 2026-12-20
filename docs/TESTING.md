# NEUROPATH — Automated Security Testing Guide

## 1. Backend Security Tests

### Dependencies
- `pytest` (installed in `backend/.venv`)
- `httpx` (included in `backend/requirements.txt`, used by FastAPI `TestClient`)

### Isolation & Environment
`backend/tests/conftest.py` sets safe test-only environment variables (`DATABASE_URL=sqlite+pysqlite:///:memory:`, `ENVIRONMENT=development`, `RATE_LIMIT_STORAGE_URI=memory://`) and overrides `get_db` with an in-memory SQLite session. It **never** connects to or modifies the development PostgreSQL database. SlowAPI's in-memory storage is reset before each test.

### Running Backend Tests
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

## 2. Frontend Security Tests

### Dependencies
- `vitest`, `jsdom`, `@testing-library/react`, `@testing-library/jest-dom` (in `frontend/package.json` `devDependencies`)

### Running Frontend Tests
```powershell
cd frontend
npm test
```

## 3. Mocked vs Real Integration Tests
- **Backend**: Uses FastAPI `TestClient` with real middleware (`SecurityHeadersMiddleware`, `CORSMiddleware`, `SlowAPIMiddleware`), real JWT/cookie/CSRF/refresh-token logic, and an isolated in-memory SQLite database.
- **Frontend**: Uses Vitest (`jsdom`) with mocked `fetch` responses to verify cookie credentials (`credentials: "include"`), `X-CSRF-Token` header attachment, and absence of `localStorage`/`sessionStorage` token storage.
