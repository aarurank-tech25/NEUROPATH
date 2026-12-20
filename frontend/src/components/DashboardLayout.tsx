import React, { useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  Briefcase,
  ClipboardCheck,
  Compass,
  FileText,
  LayoutDashboard,
  LogOut,
  Map,
  UserCircle,
} from "lucide-react";
import { BrandMark } from "./BrandMark";
import { useAuth } from "../context/AuthContext";

interface DashboardLayoutProps {
  children: React.ReactNode;
  databaseConnected?: boolean;
}

const UPCOMING_NAV: Array<{ label: string; icon: typeof Map }> = [];

function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "U";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export function DashboardLayout({
  children,
  databaseConnected = true,
}: DashboardLayoutProps) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [signingOut, setSigningOut] = useState(false);

  const handleLogout = async () => {
    setSigningOut(true);
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <BrandMark variant="dark" />
        </div>

        <div className="sidebar-section-label">Workspace</div>
        <nav className="sidebar-nav" aria-label="Primary">
          <NavLink
            to="/dashboard"
            className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
          >
            <span className="nav-item-left">
              <LayoutDashboard size={16} />
              <span>Overview</span>
            </span>
          </NavLink>
          <NavLink
            to="/profile"
            className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
          >
            <span className="nav-item-left">
              <UserCircle size={16} />
              <span>Profile</span>
            </span>
          </NavLink>
          <NavLink
            to="/assessment"
            className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
          >
            <span className="nav-item-left">
              <ClipboardCheck size={16} />
              <span>Assessment</span>
            </span>
          </NavLink>
          <NavLink
            to="/resumes"
            className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
          >
            <span className="nav-item-left">
              <FileText size={16} />
              <span>Resumes</span>
            </span>
          </NavLink>
          <NavLink
            to="/recommendations"
            className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
          >
            <span className="nav-item-left">
              <Compass size={16} />
              <span>Recommendations</span>
            </span>
          </NavLink>
          <NavLink
            to="/learning"
            className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
          >
            <span className="nav-item-left">
              <Map size={16} />
              <span>Learning (LMS)</span>
            </span>
          </NavLink>
          <NavLink
            to="/placement"
            className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
          >
            <span className="nav-item-left">
              <Briefcase size={16} />
              <span>Placement</span>
            </span>
          </NavLink>
        </nav>

        {UPCOMING_NAV.length > 0 && (
          <>
            <div className="sidebar-section-label">Upcoming Modules</div>
            <div className="sidebar-nav">
              {UPCOMING_NAV.map(({ label, icon: Icon }) => (
                <div
                  key={label}
                  className="nav-item nav-item-disabled"
                  title={`${label} module will be implemented in upcoming phases`}
                >
                  <span className="nav-item-left">
                    <Icon size={16} />
                    <span>{label}</span>
                  </span>
                  <span className="nav-pill">Soon</span>
                </div>
              ))}
            </div>
          </>
        )}

        <div className="sidebar-footer">
          {user && (
            <div className="sidebar-user">
              <div className="avatar" aria-hidden="true">
                {getInitials(user.full_name)}
              </div>
              <div className="sidebar-user-meta">
                <div className="sidebar-user-name">{user.full_name}</div>
                <div className="sidebar-user-email">{user.email}</div>
              </div>
            </div>
          )}

          <button
            type="button"
            className="sidebar-logout"
            onClick={handleLogout}
            disabled={signingOut}
          >
            <LogOut size={15} />
            <span>{signingOut ? "Signing out…" : "Sign out"}</span>
          </button>
        </div>
      </aside>

      <div className="main-column">
        <header className="topbar">
          <div className="topbar-title">Executive Workspace</div>
          <div className="topbar-right">
            <span className="badge badge-teal">
              <span className={`dot ${databaseConnected ? "" : "dot-error"}`} />
              {databaseConnected ? "PostgreSQL Connected" : "Database Unavailable"}
            </span>
            <span className="badge badge-navy">Phase 6 Active</span>
          </div>
        </header>

        <main className="workspace">{children}</main>
      </div>
    </div>
  );
}
