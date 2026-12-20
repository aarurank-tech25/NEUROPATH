import React from "react";
import { Link } from "react-router-dom";
import { Compass, Layers, ShieldCheck } from "lucide-react";
import { BrandMark } from "./BrandMark";

interface AuthLayoutProps {
  children: React.ReactNode;
}

export function AuthLayout({ children }: AuthLayoutProps) {
  return (
    <div className="auth-shell">
      <aside className="auth-aside">
        <div>
          <Link to="/">
            <BrandMark variant="dark" />
          </Link>
        </div>

        <div className="auth-aside-body">
          <div className="auth-aside-eyebrow">Career &amp; Skill Intelligence</div>
          <h2 className="auth-aside-title">
            Structured guidance for deliberate career transitions.
          </h2>
          <p className="auth-aside-copy">
            Map your current capabilities, evaluate verified role requirements,
            and execute a focused roadmap tailored to your actual experience.
          </p>

          <div className="auth-pillars">
            <div className="auth-pillar">
              <span className="auth-pillar-icon">
                <ShieldCheck size={15} />
              </span>
              <span>PostgreSQL-backed accounts with Argon2id hashing &amp; JWT sessions</span>
            </div>
            <div className="auth-pillar">
              <span className="auth-pillar-icon">
                <Layers size={15} />
              </span>
              <span>Unified relational schema for resumes, skills &amp; target roles</span>
            </div>
            <div className="auth-pillar">
              <span className="auth-pillar-icon">
                <Compass size={15} />
              </span>
              <span>Clear, milestone-driven roadmaps without clutter or guesswork</span>
            </div>
          </div>
        </div>

        <div className="auth-aside-footer">
          <span>NEUROPATH Platform</span>
          <span>Phase 1 · Foundation</span>
        </div>
      </aside>

      <main className="auth-main">{children}</main>
    </div>
  );
}
