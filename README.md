# NEUROPATH — AI-Powered Career Navigator & Placement Ecosystem

NEUROPATH is a full-stack career intelligence, skill-gap analysis, learning management, and placement readiness platform. Built with **React 19**, **TypeScript**, **FastAPI**, **PostgreSQL 18**, **SQLAlchemy 2**, and **Alembic**, it guides users from resume parsing and skill verification through personalized career roadmaps, LMS coursework, and mock interviews.

---

## Architecture Overview

```mermaid
flowchart LR
    U["Browser (React 19 + TypeScript + Vite)"] -->|"HTTPS /api (HttpOnly Cookies + X-CSRF-Token)"| API["FastAPI Backend"]
    subgraph Middleware ["Security & Rate Limiting"]
        SH["SecurityHeadersMiddleware (CSP, HSTS, X-Frame-Options)"]
        CORS["CORSMiddleware (Explicit Origins)"]
        RL["SlowAPI Rate Limiter"]
    end
    API --> Middleware
    API -->|"SQLAlchemy 2 + psycopg3"| DB["PostgreSQL 18 (127.0.0.1:5433)"]
    API -->|"Local Disk / S3-Compatible (boto3)"| ST["Resume Storage"]
    API -->|"Optional OpenAI / Gemini + Local Fallback"| AI["AI Learning Assistant"]
```

---

## Tech Stack

- **Frontend:** React 19, TypeScript, Vite, React Router 7, Lucide Icons (`frontend/`)
- **Backend:** Python, FastAPI, Uvicorn, Pydantic v2 (`backend/`)
- **Database & Migrations:** PostgreSQL 18 (`psycopg3`), SQLAlchemy 2, Alembic (`backend/alembic/`)
- **Security & Auth:** `pwdlib[argon2]` (Argon2id), `PyJWT` (HS256), HttpOnly cookies, double-submit CSRF, `slowapi`
- **Document & Storage:** `pymupdf`, `python-docx`, `pytesseract` (optional OCR), `reportlab`, `boto3` (S3/R2)

---

## Implemented Features (Phases 1–6)

1. **Phase 1 — Foundation & Auth:** User registration/login, Argon2id password hashing, 1:1 career profiles, skill catalog, and Alembic migrations.
2. **Phase 2 — Profile, Experience & Assessment:** Work/project experience tracking (`experiences.py`) and skill self-assessment (`assessment.py`).
3. **Phase 3 — Resume Analysis Engine:** PDF/DOCX upload, text extraction (`resume_extractor.py`) with optional Tesseract OCR fallback, skill parsing (`resume_parser.py`), ATS-style analysis (`resume_analyzer.py`), and downloadable PDF reports (`pdf_report.py`).
4. **Phase 4 — Career Recommendations & Roadmaps:** Weighted career matching (`career_matcher.py`, `recommendation_engine.py`) and milestone roadmap generation (`roadmap_generator.py`).
5. **Phase 5 — Learning Management System (LMS) & AI Assistant:** Courses, modules, completion tracking, gamification (`learning.py`, `gamification.py`), and an AI Learning Assistant (`ai_assistant.py`) with graceful local fallback when no external AI key is configured.
6. **Phase 6 — Placement Ecosystem:** Job matching, mock interviews, and placement readiness workflows (`placement.py`, `placement_engine.py`, `skill_verification.py`).

---

## Authentication & Security Architecture

- **HttpOnly Cookie Authentication (P1.3):** Access tokens (15 min) and refresh tokens (7 days, scoped to `/api/auth`) are stored in `HttpOnly`, `SameSite=lax` cookies (`Secure` auto-enabled when `ENVIRONMENT=production`). No JWTs are stored in `localStorage` or `sessionStorage`.
- **Refresh-Token Rotation & Reuse Detection:** `/api/auth/refresh` rotates refresh tokens within a `family_id`. Presenting a previously revoked/rotated token revokes the entire token family. `/api/auth/logout` and `/api/auth/logout-all` invalidate sessions server-side via `token_version` and token revocation.
- **CSRF & Origin Validation:** State-changing cookie-authenticated requests (`POST`, `PUT`, `PATCH`, `DELETE`) require a matching `neuropath_csrf_token` cookie + `X-CSRF-Token` header (`secrets.compare_digest`) and an allowed `Origin`.
- **Rate Limiting (P0):** SlowAPI rate limits login, registration, resume upload, AI chat, and mock interview endpoints, with `get_client_ip` only trusting `X-Forwarded-For` from explicitly configured `RATE_LIMIT_TRUSTED_PROXIES`.
- **HTTP Security Headers & CORS (P1.1):** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, strict API CSP, HSTS (in production over HTTPS), and explicit `CORS_ORIGINS` (wildcard `*` is rejected in production).
- **Resume Storage Isolation (P1.2):** User-scoped storage with path-traversal protection (`LocalStorageBackend`), S3/R2 support (`S3StorageBackend`), 10 MB upload limit, ownership checks, and orphan cleanup.

---

## Windows Local Setup

### 1. Database (Docker Compose)
```powershell
copy .env.example .env
# Edit .env and set a strong POSTGRES_PASSWORD
docker compose up -d
```
PostgreSQL 18 binds to `127.0.0.1:5433:5432` in development. (For production Docker overrides without host port exposure, see `docker-compose.prod.yml`.)

### 2. Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Edit backend\.env with your DATABASE_URL and a strong JWT_SECRET_KEY (32+ chars)
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend
```powershell
cd frontend
npm install
npm run dev
```
Frontend runs at `http://localhost:5173` and proxies `/api` requests to `http://127.0.0.1:8000`.

---

## Testing

See [docs/TESTING.md](file:///c:/Users/Aceus/Downloads/NEUROPATH/docs/TESTING.md) for full details.

- **Backend Security Suite (in-memory SQLite, isolated from PostgreSQL):**
  ```powershell
  cd backend
  .\.venv\Scripts\python.exe -m pytest -v
  ```
  **Verified Result:** `10 passed, 0 failed, 0 skipped` (covers login, HttpOnly cookies, refresh rotation/reuse detection, logout/logout-all, CSRF/Origin validation, security headers, CORS, production docs disabling, and rate limiting).
- **Frontend Security & Build Checks:**
  ```powershell
  cd frontend
  npm test
  npm run typecheck
  npm run build
  ```
  **Verified Result:** `2 passed` (Vitest), `tsc --noEmit` passed, `vite build` succeeded.

---

## API Documentation

- **Development:** Interactive Swagger UI at `http://127.0.0.1:8000/docs` and ReDoc at `http://127.0.0.1:8000/redoc`.
- **Production:** `/docs`, `/redoc`, and `/openapi.json` are automatically disabled when `ENVIRONMENT=production`.

---

## Limitations & Future Improvements

- **Deployment Infrastructure:** The repository is currently configured for local development; public deployment requires a reverse proxy with HTTPS termination, SPA fallback routing, and a Redis instance for multi-worker SlowAPI rate limiting.
- **Tesseract OCR:** Scanned-PDF OCR fallback requires `tesseract` installed on the host OS.
- **Screenshots / Demo:** *(Add hackathon demo screenshots or video link here.)*
- **Future Improvements:** Expanded end-to-end Playwright tests, CI/CD pipeline, and Redis-backed distributed rate limiting.
