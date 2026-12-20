import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { BrandMark } from "../components/BrandMark";
import { useAuth } from "../context/AuthContext";

const ARCHITECTURE_STEPS = [
  {
    index: "01",
    title: "Verified Accounts & Profiles",
    description:
      "PostgreSQL persistence with Argon2id password hashing and server-revocable JWT sessions.",
  },
  {
    index: "02",
    title: "Skills & Resume Ingestion",
    description:
      "Structured schema ready for proficiency tracking, uploaded documents, and parsed metadata.",
  },
  {
    index: "03",
    title: "Career Matching Engine",
    description:
      "Normalized roles, weighted skill benchmarks, and explainable recommendation records.",
  },
  {
    index: "04",
    title: "Milestone Roadmaps",
    description:
      "Ordered learning plans linked directly to target careers and missing competencies.",
  },
];

export function LandingPage() {
  const { isAuthenticated } = useAuth();

  return (
    <div className="landing-page">
      <header className="landing-nav">
        <Link to="/">
          <BrandMark />
        </Link>
        <div className="landing-nav-actions">
          {isAuthenticated ? (
            <Link to="/dashboard" className="btn btn-primary">
              Open workspace
              <ArrowRight size={15} />
            </Link>
          ) : (
            <>
              <Link to="/login" className="btn btn-ghost">
                Sign in
              </Link>
              <Link to="/register" className="btn btn-primary">
                Create account
              </Link>
            </>
          )}
        </div>
      </header>

      <section className="landing-hero">
        <div>
          <div className="eyebrow">NEUROPATH · Career &amp; Skill Intelligence</div>
          <h1 className="landing-title">
            A calm, rigorous workspace for navigating your next career move.
          </h1>
          <p className="landing-subtitle">
            Built on a durable relational foundation—connecting your profile,
            skills, resumes, career benchmarks, and learning roadmaps inside one
            cohesive system. No mock data, no noise.
          </p>
          <div className="landing-cta-row">
            {isAuthenticated ? (
              <Link to="/dashboard" className="btn btn-primary">
                Go to dashboard
                <ArrowRight size={15} />
              </Link>
            ) : (
              <>
                <Link to="/register" className="btn btn-primary">
                  Get started
                  <ArrowRight size={15} />
                </Link>
                <Link to="/login" className="btn btn-secondary">
                  Sign in to existing account
                </Link>
              </>
            )}
          </div>
        </div>

        <aside className="landing-ledger" aria-label="Platform architecture">
          <div className="landing-ledger-header">
            <span className="panel-title">Platform Architecture</span>
            <span className="badge badge-teal">Phase 1 Live</span>
          </div>
          <ul className="landing-ledger-list">
            {ARCHITECTURE_STEPS.map((item) => (
              <li key={item.index} className="landing-ledger-item">
                <span className="ledger-index">{item.index}</span>
                <div>
                  <div className="ledger-title">{item.title}</div>
                  <div className="ledger-desc">{item.description}</div>
                </div>
              </li>
            ))}
          </ul>
        </aside>
      </section>

      <footer className="landing-footer">
        <div className="landing-footer-inner">
          <span>NEUROPATH</span>
          <span>FastAPI · SQLAlchemy · PostgreSQL · React TypeScript</span>
        </div>
      </footer>
    </div>
  );
}
