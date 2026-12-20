import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  ArrowRight,
  Briefcase,
  ClipboardCheck,
  RefreshCw,
  Sparkles,
  UserCheck,
} from "lucide-react";
import { fetchDashboardOverview } from "../api/auth";
import { ApiError } from "../api/client";
import { DashboardLayout } from "../components/DashboardLayout";
import { useAuth } from "../context/AuthContext";
import type { DashboardOverview } from "../types/auth";

function formatTimestamp(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function DashboardPage() {
  const { user: contextUser } = useAuth();
  const [overview, setOverview] = useState<DashboardOverview | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  const loadOverview = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await fetchDashboardOverview();
      setOverview(data);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Could not load live workspace metrics.",
      );
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    void loadOverview();
  }, []);

  const activeUser = overview?.user ?? contextUser;
  const counts = overview?.counts;
  const assessment = overview?.assessment;
  const completion = overview?.profile_completion_percent ?? 0;
  const topRec = overview?.top_recommendation;

  return (
    <DashboardLayout databaseConnected={overview?.database_connected ?? !error}>
      <div className="page-header">
        <div>
          <div className="eyebrow">Overview</div>
          <h1 className="page-title">
            Welcome, {activeUser?.full_name.split(" ")[0] ?? "Member"}
          </h1>
          <p className="page-subtitle">
            Manage your student profile, track skills and experiences, and complete your career assessment.
          </p>
        </div>
        <button
          type="button"
          className="btn btn-secondary"
          onClick={loadOverview}
          disabled={isLoading}
        >
          <RefreshCw size={14} />
          <span>{isLoading ? "Refreshing…" : "Refresh"}</span>
        </button>
      </div>

      {error && (
        <div className="alert alert-error" role="alert" style={{ marginTop: 20 }}>
          <AlertCircle size={16} style={{ flexShrink: 0, marginTop: 1 }} />
          <span>{error}</span>
        </div>
      )}

      <section className="metrics-grid" aria-label="Workspace record counts">
        <div className="metric-card">
          <div className="metric-header">
            <span>Profile Completion</span>
            <UserCheck size={15} className="metric-icon" />
          </div>
          <div className="metric-value">{overview ? `${completion}%` : "—"}</div>
          <div className="metric-caption">
            {overview && overview.missing_sections.length === 0
              ? "All sections completed"
              : `${overview?.missing_sections.length ?? "—"} section(s) remaining`}
          </div>
        </div>

        <div className="metric-card">
          <div className="metric-header">
            <span>Technical Skills</span>
            <Sparkles size={15} className="metric-icon" />
          </div>
          <div className="metric-value">{counts ? counts.skills : "—"}</div>
          <div className="metric-caption">Saved in user_skills</div>
        </div>

        <div className="metric-card">
          <div className="metric-header">
            <span>Experiences</span>
            <Briefcase size={15} className="metric-icon" />
          </div>
          <div className="metric-value">{counts ? counts.experiences : "—"}</div>
          <div className="metric-caption">Internships, roles &amp; projects</div>
        </div>

        <div className="metric-card">
          <div className="metric-header">
            <span>Career Assessment</span>
            <ClipboardCheck size={15} className="metric-icon" />
          </div>
          <div className="metric-value">
            {assessment ? `${assessment.progress_percent}%` : "—"}
          </div>
          <div className="metric-caption">
            {assessment?.status === "completed"
              ? "Submitted"
              : assessment?.exists
                ? `In progress · Step ${assessment.current_step}`
                : "Not started yet"}
          </div>
        </div>
      </section>

      <section className="content-grid">
        <div className="panel">
          <div className="panel-header">
            <h2 className="panel-title">Authenticated Account</h2>
            <span className="badge badge-teal">JWT Verified</span>
          </div>

          <ul className="detail-list">
            <li className="detail-row">
              <span className="detail-key">Full name</span>
              <span className="detail-val">{activeUser?.full_name ?? "—"}</span>
            </li>
            <li className="detail-row">
              <span className="detail-key">Email address</span>
              <span className="detail-val">{activeUser?.email ?? "—"}</span>
            </li>
            <li className="detail-row">
              <span className="detail-key">Education</span>
              <span className="detail-val">
                {activeUser?.profile?.degree
                  ? `${activeUser.profile.degree}${activeUser.profile.department ? ` · ${activeUser.profile.department}` : ""}`
                  : "Not added yet"}
              </span>
            </li>
            <li className="detail-row">
              <span className="detail-key">Target role</span>
              <span className="detail-val">
                {activeUser?.profile?.target_role ?? "Not specified yet"}
              </span>
            </li>
            <li className="detail-row">
              <span className="detail-key">Onboarding</span>
              <span className="detail-val">
                {activeUser?.profile?.onboarding_completed
                  ? "Completed"
                  : "Pending assessment"}
              </span>
            </li>
            <li className="detail-row">
              <span className="detail-key">Last sign-in</span>
              <span className="detail-val">
                {formatTimestamp(activeUser?.last_login_at)}
              </span>
            </li>
          </ul>
        </div>

        <div className="panel">
          <div className="panel-header">
            <h2 className="panel-title">Phase 2 Next Steps</h2>
            <span className="badge badge-navy">Actionable</span>
          </div>

          <div className="module-list">
            <div className="module-row">
              <div>
                <div className="module-name">Student Profile &amp; Skills</div>
                <div className="module-meta">
                  Update education, technical skills, soft skills, goals, and experiences.
                </div>
              </div>
              <Link to="/profile" className="btn btn-primary" style={{ padding: "8px 14px" }}>
                <span>Open</span>
                <ArrowRight size={14} />
              </Link>
            </div>

            <div className="module-row">
              <div>
                <div className="module-name">5-Step Career Assessment</div>
                <div className="module-meta">
                  {assessment?.status === "completed"
                    ? "Completed — review or update your saved answers anytime."
                    : assessment?.exists
                      ? `${assessment.progress_percent}% saved — resume at Step ${assessment.current_step}.`
                      : "Capture your technical strengths, preferences, and timeline."}
                </div>
              </div>
              <Link to="/assessment" className="btn btn-teal" style={{ padding: "8px 14px" }}>
                <span>
                  {assessment?.status === "completed"
                    ? "View"
                    : assessment?.exists
                      ? "Resume"
                      : "Start"}
                </span>
                <ArrowRight size={14} />
              </Link>
            </div>

            <div className="module-row">
              <div>
                <div className="module-name">Resume Analysis Engine</div>
                <div className="module-meta">
                  {counts && counts.resumes > 0
                    ? `${counts.resumes} resume(s) analyzed — inspect quality scores, skill gaps & PDF reports.`
                    : "Upload a PDF or DOCX resume for real extraction and career matching."}
                </div>
              </div>
              <Link to="/resumes" className="btn btn-primary" style={{ padding: "8px 14px" }}>
                <span>{counts && counts.resumes > 0 ? "Open" : "Upload"}</span>
                <ArrowRight size={14} />
              </Link>
            </div>

            <div className="module-row">
              <div>
                <div className="module-name">Career Recommendations</div>
                <div className="module-meta">
                  {topRec
                    ? `Top match: ${topRec.career_title} (${topRec.match_score.toFixed(1)}% · ${topRec.readiness_level} · ${topRec.missing_skills_count} skill gap(s))`
                    : "Generate explainable Top 5 career matches, comparisons, and What-If simulations."}
                </div>
              </div>
              <Link to="/recommendations" className="btn btn-teal" style={{ padding: "8px 14px" }}>
                <span>{topRec ? "Explore" : "Generate"}</span>
                <ArrowRight size={14} />
              </Link>
            </div>
          </div>
        </div>
      </section>
    </DashboardLayout>
  );
}
