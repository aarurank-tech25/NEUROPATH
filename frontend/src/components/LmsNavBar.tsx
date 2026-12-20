import { NavLink } from "react-router-dom";
import {
  Award,
  BarChart3,
  BookOpen,
  Bot,
  Calendar,
  CheckSquare,
  FolderKanban,
  GraduationCap,
  LayoutGrid,
  Map,
} from "lucide-react";

const LMS_TABS = [
  { to: "/learning", label: "Dashboard", icon: LayoutGrid, end: true },
  { to: "/learning/courses", label: "Catalog", icon: BookOpen, end: false },
  { to: "/learning/my-learning", label: "My Learning", icon: GraduationCap, end: false },
  { to: "/learning/roadmaps", label: "Roadmap", icon: Map, end: false },
  { to: "/learning/quizzes", label: "Quizzes", icon: CheckSquare, end: false },
  { to: "/learning/projects", label: "Projects", icon: FolderKanban, end: false },
  { to: "/learning/planner", label: "Planner", icon: Calendar, end: false },
  { to: "/learning/analytics", label: "Analytics", icon: BarChart3, end: false },
  { to: "/learning/achievements", label: "Achievements", icon: Award, end: false },
  { to: "/learning/assistant", label: "AI Assistant", icon: Bot, end: false },
];

export function LmsNavBar() {
  return (
    <div className="tab-bar" role="tablist" aria-label="Learning Management System">
      {LMS_TABS.map(({ to, label, icon: Icon, end }) => (
        <NavLink
          key={to}
          to={to}
          end={end}
          className={({ isActive }) => `tab-btn ${isActive ? "active" : ""}`}
        >
          <Icon size={14} />
          <span>{label}</span>
        </NavLink>
      ))}
    </div>
  );
}
