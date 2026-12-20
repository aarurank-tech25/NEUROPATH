import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  ArrowRight,
  Briefcase,
  CheckCircle2,
  Compass,
  GraduationCap,
  Pencil,
  Plus,
  Save,
  Sparkles,
  Trash2,
  UserCircle,
} from "lucide-react";
import {
  addUserSkill,
  createExperience,
  deleteExperience,
  deleteUserSkill,
  fetchFullProfile,
  updateExperience,
  updateProfile,
  updateUserSkill,
} from "../api/profile";
import { ApiError } from "../api/client";
import { DashboardLayout } from "../components/DashboardLayout";
import { TagInput } from "../components/TagInput";
import { useAuth } from "../context/AuthContext";
import type {
  ExperienceItem,
  ExperienceType,
  FullProfileResponse,
  UserSkill,
} from "../types/profile";

type ProfileTab = "personal" | "education" | "skills" | "goals" | "experience";

const SKILL_CATEGORIES = [
  "Programming",
  "Web & Mobile",
  "Data & AI",
  "Databases",
  "Cloud & DevOps",
  "Tools & Systems",
  "Design & Product",
  "Other",
];

const PROFICIENCY_LABELS: Record<number, string> = {
  1: "Beginner",
  2: "Elementary",
  3: "Intermediate",
  4: "Advanced",
  5: "Expert",
};

const SOFT_SKILL_SUGGESTIONS = [
  "Communication",
  "Problem Solving",
  "Team Collaboration",
  "Critical Thinking",
  "Leadership",
  "Time Management",
  "Adaptability",
  "Presentation",
];

const INTEREST_SUGGESTIONS = [
  "Applied AI",
  "Full-Stack Engineering",
  "Product Design",
  "Data Systems",
  "Cybersecurity",
  "Cloud Infrastructure",
  "Research",
  "Entrepreneurship",
];

const DOMAIN_SUGGESTIONS = [
  "Software Engineering",
  "Data Science & Analytics",
  "Artificial Intelligence / ML",
  "Cloud & DevOps",
  "Product Management",
  "Cybersecurity",
  "FinTech",
  "HealthTech",
];

const EXPERIENCE_TYPES: Array<{ value: ExperienceType; label: string }> = [
  { value: "internship", label: "Internship" },
  { value: "full_time", label: "Full-time Role" },
  { value: "part_time", label: "Part-time Role" },
  { value: "research", label: "Research Assistant" },
  { value: "freelance", label: "Freelance / Consulting" },
  { value: "project", label: "Major Project" },
];

function formatDateRange(exp: ExperienceItem): string {
  const fmt = (d: string) => {
    const parsed = new Date(`${d}T00:00:00`);
    if (Number.isNaN(parsed.getTime())) return d;
    return parsed.toLocaleDateString(undefined, { month: "short", year: "numeric" });
  };
  return `${fmt(exp.start_date)} — ${exp.is_current ? "Present" : exp.end_date ? fmt(exp.end_date) : "—"}`;
}

const EMPTY_EXP_FORM = {
  entry_type: "internship" as ExperienceType,
  organization: "",
  role_title: "",
  location: "",
  start_date: "",
  end_date: "",
  is_current: false,
  description: "",
  highlights: [] as string[],
};

export function ProfilePage() {
  const { refreshUser } = useAuth();
  const [activeTab, setActiveTab] = useState<ProfileTab>("personal");
  const [data, setData] = useState<FullProfileResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [globalError, setGlobalError] = useState<string | null>(null);
  const [notice, setNotice] = useState<{ type: "success" | "error"; text: string } | null>(null);

  // Personal & Links form
  const [fullName, setFullName] = useState("");
  const [headline, setHeadline] = useState("");
  const [location, setLocation] = useState("");
  const [currentRole, setCurrentRole] = useState("");
  const [targetRole, setTargetRole] = useState("");
  const [experienceYears, setExperienceYears] = useState("");
  const [linkedinUrl, setLinkedinUrl] = useState("");
  const [portfolioUrl, setPortfolioUrl] = useState("");
  const [bio, setBio] = useState("");

  // Education form
  const [educationLevel, setEducationLevel] = useState("");
  const [degree, setDegree] = useState("");
  const [department, setDepartment] = useState("");
  const [college, setCollege] = useState("");
  const [graduationYear, setGraduationYear] = useState("");
  const [cgpa, setCgpa] = useState("");

  // Soft skills, interests & goals form
  const [softSkills, setSoftSkills] = useState<string[]>([]);
  const [interests, setInterests] = useState<string[]>([]);
  const [preferredDomains, setPreferredDomains] = useState<string[]>([]);
  const [careerGoals, setCareerGoals] = useState("");
  const [workStyle, setWorkStyle] = useState("");

  const [savingSection, setSavingSection] = useState<string | null>(null);

  // Technical skills form
  const [skillName, setSkillName] = useState("");
  const [skillCategory, setSkillCategory] = useState("Programming");
  const [skillProficiency, setSkillProficiency] = useState(3);
  const [skillYears, setSkillYears] = useState("");
  const [editingSkillId, setEditingSkillId] = useState<string | null>(null);
  const [editProficiency, setEditProficiency] = useState(3);
  const [editSkillYears, setEditSkillYears] = useState("");

  // Experience form
  const [showExpForm, setShowExpForm] = useState(false);
  const [editingExpId, setEditingExpId] = useState<string | null>(null);
  const [expForm, setExpForm] = useState(EMPTY_EXP_FORM);

  const hydrateForms = useCallback((res: FullProfileResponse) => {
    setData(res);
    const p = res.profile;
    setFullName(res.full_name ?? "");
    setHeadline(p.headline ?? "");
    setLocation(p.location ?? "");
    setCurrentRole(p.current_role ?? "");
    setTargetRole(p.target_role ?? "");
    setExperienceYears(p.experience_years !== null && p.experience_years !== undefined ? String(p.experience_years) : "");
    setLinkedinUrl(p.linkedin_url ?? "");
    setPortfolioUrl(p.portfolio_url ?? "");
    setBio(p.bio ?? "");

    setEducationLevel(p.education_level ?? "");
    setDegree(p.degree ?? "");
    setDepartment(p.department ?? "");
    setCollege(p.college ?? "");
    setGraduationYear(p.graduation_year !== null && p.graduation_year !== undefined ? String(p.graduation_year) : "");
    setCgpa(p.cgpa !== null && p.cgpa !== undefined ? String(p.cgpa) : "");

    setSoftSkills(p.soft_skills ?? []);
    setInterests(p.interests ?? []);
    setPreferredDomains(p.preferred_domains ?? []);
    setCareerGoals(p.career_goals ?? "");
    setWorkStyle(p.work_style ?? "");
  }, []);

  const loadProfile = useCallback(async () => {
    setIsLoading(true);
    setGlobalError(null);
    try {
      const res = await fetchFullProfile();
      hydrateForms(res);
    } catch (err) {
      setGlobalError(err instanceof ApiError ? err.message : "Failed to load profile.");
    } finally {
      setIsLoading(false);
    }
  }, [hydrateForms]);

  useEffect(() => {
    void loadProfile();
  }, [loadProfile]);

  const showNotice = (type: "success" | "error", text: string) => {
    setNotice({ type, text });
    if (type === "success") {
      window.setTimeout(() => setNotice((curr) => (curr?.text === text ? null : curr)), 4500);
    }
  };

  const handleSavePersonal = async (e: React.FormEvent) => {
    e.preventDefault();
    setNotice(null);
    if (fullName.trim().length < 2) {
      showNotice("error", "Full name must be at least 2 characters.");
      return;
    }
    const yearsNum = experienceYears.trim() === "" ? null : Number(experienceYears);
    if (yearsNum !== null && (Number.isNaN(yearsNum) || yearsNum < 0 || yearsNum > 60)) {
      showNotice("error", "Experience years must be a number between 0 and 60.");
      return;
    }
    setSavingSection("personal");
    try {
      const updated = await updateProfile({
        full_name: fullName.trim(),
        headline: headline.trim() || null,
        location: location.trim() || null,
        current_role: currentRole.trim() || null,
        target_role: targetRole.trim() || null,
        experience_years: yearsNum,
        linkedin_url: linkedinUrl.trim() || null,
        portfolio_url: portfolioUrl.trim() || null,
        bio: bio.trim() || null,
      });
      hydrateForms(updated);
      await refreshUser();
      showNotice("success", "Personal details saved to PostgreSQL.");
    } catch (err) {
      showNotice("error", err instanceof ApiError ? err.message : "Unable to save personal details.");
    } finally {
      setSavingSection(null);
    }
  };

  const handleSaveEducation = async (e: React.FormEvent) => {
    e.preventDefault();
    setNotice(null);
    const gradYearNum = graduationYear.trim() === "" ? null : Number(graduationYear);
    if (
      gradYearNum !== null &&
      (!Number.isInteger(gradYearNum) || gradYearNum < 1970 || gradYearNum > 2040)
    ) {
      showNotice("error", "Graduation year must be a whole year between 1970 and 2040.");
      return;
    }
    const cgpaNum = cgpa.trim() === "" ? null : Number(cgpa);
    if (cgpaNum !== null && (Number.isNaN(cgpaNum) || cgpaNum < 0 || cgpaNum > 10)) {
      showNotice("error", "CGPA must be between 0.00 and 10.00.");
      return;
    }
    setSavingSection("education");
    try {
      const updated = await updateProfile({
        education_level: educationLevel.trim() || null,
        degree: degree.trim() || null,
        department: department.trim() || null,
        college: college.trim() || null,
        graduation_year: gradYearNum,
        cgpa: cgpaNum,
      });
      hydrateForms(updated);
      await refreshUser();
      showNotice("success", "Education details saved.");
    } catch (err) {
      showNotice("error", err instanceof ApiError ? err.message : "Unable to save education details.");
    } finally {
      setSavingSection(null);
    }
  };

  const handleSaveGoals = async (e: React.FormEvent) => {
    e.preventDefault();
    setNotice(null);
    setSavingSection("goals");
    try {
      const updated = await updateProfile({
        soft_skills: softSkills,
        interests,
        preferred_domains: preferredDomains,
        career_goals: careerGoals.trim() || null,
        target_role: targetRole.trim() || null,
        work_style: workStyle || null,
      });
      hydrateForms(updated);
      await refreshUser();
      showNotice("success", "Skills, interests, and career goals saved.");
    } catch (err) {
      showNotice("error", err instanceof ApiError ? err.message : "Unable to save career goals.");
    } finally {
      setSavingSection(null);
    }
  };

  const handleAddSkill = async (e: React.FormEvent) => {
    e.preventDefault();
    setNotice(null);
    if (!skillName.trim()) {
      showNotice("error", "Enter a technical skill name.");
      return;
    }
    const yrs = skillYears.trim() === "" ? null : Number(skillYears);
    if (yrs !== null && (Number.isNaN(yrs) || yrs < 0 || yrs > 50)) {
      showNotice("error", "Years of experience must be between 0 and 50.");
      return;
    }
    setSavingSection("add-skill");
    try {
      await addUserSkill({
        name: skillName.trim(),
        category: skillCategory,
        proficiency_level: skillProficiency,
        years_experience: yrs,
      });
      setSkillName("");
      setSkillProficiency(3);
      setSkillYears("");
      const refreshed = await fetchFullProfile();
      hydrateForms(refreshed);
      showNotice("success", "Technical skill added.");
    } catch (err) {
      showNotice("error", err instanceof ApiError ? err.message : "Could not add skill.");
    } finally {
      setSavingSection(null);
    }
  };

  const startEditSkill = (skill: UserSkill) => {
    setEditingSkillId(skill.id);
    setEditProficiency(skill.proficiency_level);
    setEditSkillYears(skill.years_experience !== null && skill.years_experience !== undefined ? String(skill.years_experience) : "");
  };

  const handleUpdateSkill = async (skillId: string) => {
    setNotice(null);
    const yrs = editSkillYears.trim() === "" ? null : Number(editSkillYears);
    if (yrs !== null && (Number.isNaN(yrs) || yrs < 0 || yrs > 50)) {
      showNotice("error", "Years of experience must be between 0 and 50.");
      return;
    }
    setSavingSection(`edit-skill-${skillId}`);
    try {
      await updateUserSkill(skillId, {
        proficiency_level: editProficiency,
        years_experience: yrs,
      });
      setEditingSkillId(null);
      const refreshed = await fetchFullProfile();
      hydrateForms(refreshed);
      showNotice("success", "Skill proficiency updated.");
    } catch (err) {
      showNotice("error", err instanceof ApiError ? err.message : "Could not update skill.");
    } finally {
      setSavingSection(null);
    }
  };

  const handleDeleteSkill = async (skill: UserSkill) => {
    setNotice(null);
    try {
      await deleteUserSkill(skill.id);
      const refreshed = await fetchFullProfile();
      hydrateForms(refreshed);
      showNotice("success", `Removed ${skill.name}.`);
    } catch (err) {
      showNotice("error", err instanceof ApiError ? err.message : "Could not remove skill.");
    }
  };

  const openNewExperience = () => {
    setEditingExpId(null);
    setExpForm(EMPTY_EXP_FORM);
    setShowExpForm(true);
    setNotice(null);
  };

  const openEditExperience = (exp: ExperienceItem) => {
    setEditingExpId(exp.id);
    setExpForm({
      entry_type: exp.entry_type,
      organization: exp.organization,
      role_title: exp.role_title,
      location: exp.location ?? "",
      start_date: exp.start_date,
      end_date: exp.end_date ?? "",
      is_current: exp.is_current,
      description: exp.description ?? "",
      highlights: exp.highlights ?? [],
    });
    setShowExpForm(true);
    setNotice(null);
  };

  const handleSaveExperience = async (e: React.FormEvent) => {
    e.preventDefault();
    setNotice(null);
    if (expForm.organization.trim().length < 2 || expForm.role_title.trim().length < 2) {
      showNotice("error", "Organization and role title are required (at least 2 characters each).");
      return;
    }
    if (!expForm.start_date) {
      showNotice("error", "Please select a start date.");
      return;
    }
    if (!expForm.is_current && expForm.end_date && expForm.end_date < expForm.start_date) {
      showNotice("error", "End date cannot be earlier than start date.");
      return;
    }
    setSavingSection("experience");
    const payload = {
      entry_type: expForm.entry_type,
      organization: expForm.organization.trim(),
      role_title: expForm.role_title.trim(),
      location: expForm.location.trim() || null,
      start_date: expForm.start_date,
      end_date: expForm.is_current ? null : expForm.end_date || null,
      is_current: expForm.is_current,
      description: expForm.description.trim() || null,
      highlights: expForm.highlights,
    };
    try {
      if (editingExpId) {
        await updateExperience(editingExpId, payload);
        showNotice("success", "Experience record updated.");
      } else {
        await createExperience(payload);
        showNotice("success", "Experience record added.");
      }
      setShowExpForm(false);
      setEditingExpId(null);
      setExpForm(EMPTY_EXP_FORM);
      const refreshed = await fetchFullProfile();
      hydrateForms(refreshed);
    } catch (err) {
      showNotice("error", err instanceof ApiError ? err.message : "Could not save experience.");
    } finally {
      setSavingSection(null);
    }
  };

  const handleDeleteExperience = async (exp: ExperienceItem) => {
    setNotice(null);
    try {
      await deleteExperience(exp.id);
      const refreshed = await fetchFullProfile();
      hydrateForms(refreshed);
      showNotice("success", `Deleted ${exp.role_title} at ${exp.organization}.`);
    } catch (err) {
      showNotice("error", err instanceof ApiError ? err.message : "Could not delete experience.");
    }
  };

  const tabs: Array<{ key: ProfileTab; label: string; icon: React.ReactNode }> = [
    { key: "personal", label: "Personal Details", icon: <UserCircle size={15} /> },
    { key: "education", label: "Education", icon: <GraduationCap size={15} /> },
    { key: "skills", label: `Technical Skills (${data?.skills.length ?? 0})`, icon: <Sparkles size={15} /> },
    { key: "goals", label: "Soft Skills & Goals", icon: <Compass size={15} /> },
    { key: "experience", label: `Experience (${data?.experiences.length ?? 0})`, icon: <Briefcase size={15} /> },
  ];

  return (
    <DashboardLayout databaseConnected={!globalError}>
      <div className="page-header">
        <div>
          <div className="eyebrow">Student Profile</div>
          <h1 className="page-title">Profile &amp; Background</h1>
          <p className="page-subtitle">
            Maintain accurate academic, technical, and career records. Every change is saved directly to PostgreSQL.
          </p>
        </div>
        <Link to="/assessment" className="btn btn-teal">
          <span>
            {data?.assessment.status === "completed"
              ? "View Career Assessment"
              : data?.assessment.exists
                ? "Resume Career Assessment"
                : "Start Career Assessment"}
          </span>
          <ArrowRight size={15} />
        </Link>
      </div>

      {globalError && (
        <div className="alert alert-error" role="alert" style={{ marginTop: 20 }}>
          <AlertCircle size={16} style={{ flexShrink: 0, marginTop: 1 }} />
          <span>{globalError}</span>
        </div>
      )}

      {isLoading ? (
        <div className="section-card" style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <div className="spinner" />
          <span>Loading your saved profile…</span>
        </div>
      ) : (
        <>
          <div className="completion-card">
            <div className="progress-meta">
              <span>Profile completion</span>
              <strong>{data?.completion_percent ?? 0}%</strong>
            </div>
            <div className="progress-track">
              <div
                className="progress-fill"
                style={{ width: `${data?.completion_percent ?? 0}%` }}
              />
            </div>
            {data && data.missing_sections.length > 0 ? (
              <div className="missing-pills">
                <span className="missing-label">Still needed:</span>
                {data.missing_sections.map((section) => (
                  <span key={section} className="badge">
                    {section}
                  </span>
                ))}
              </div>
            ) : (
              <div className="missing-pills">
                <span className="badge badge-teal">
                  <CheckCircle2 size={13} />
                  All profile sections completed
                </span>
              </div>
            )}
          </div>

          <div className="tab-bar" role="tablist" aria-label="Profile sections">
            {tabs.map((tab) => (
              <button
                key={tab.key}
                type="button"
                role="tab"
                aria-selected={activeTab === tab.key}
                className={`tab-btn ${activeTab === tab.key ? "active" : ""}`}
                onClick={() => {
                  setActiveTab(tab.key);
                  setNotice(null);
                }}
              >
                {tab.icon}
                <span>{tab.label}</span>
              </button>
            ))}
          </div>

          {notice && (
            <div
              className={`alert ${notice.type === "success" ? "alert-success" : "alert-error"}`}
              role={notice.type === "error" ? "alert" : "status"}
              style={{ marginTop: 18 }}
            >
              {notice.type === "success" ? (
                <CheckCircle2 size={16} style={{ flexShrink: 0, marginTop: 1 }} />
              ) : (
                <AlertCircle size={16} style={{ flexShrink: 0, marginTop: 1 }} />
              )}
              <span>{notice.text}</span>
            </div>
          )}

          {activeTab === "personal" && (
            <form className="section-card" onSubmit={handleSavePersonal}>
              <div className="section-header">
                <div>
                  <h2 className="section-title">Personal Details</h2>
                  <p className="section-desc">
                    Core identity and summary displayed across your workspace.
                  </p>
                </div>
                <span className="badge badge-navy">{data?.email}</span>
              </div>

              <div className="form-grid">
                <div className="field">
                  <label className="field-label" htmlFor="p-full-name">Full name</label>
                  <input
                    id="p-full-name"
                    className="field-input"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    required
                  />
                </div>
                <div className="field">
                  <label className="field-label" htmlFor="p-location">Location</label>
                  <input
                    id="p-location"
                    className="field-input"
                    placeholder="Bengaluru, India"
                    value={location}
                    onChange={(e) => setLocation(e.target.value)}
                  />
                </div>
                <div className="field form-grid-full">
                  <label className="field-label" htmlFor="p-headline">Professional headline</label>
                  <input
                    id="p-headline"
                    className="field-input"
                    placeholder="Final-year Computer Science student focused on backend engineering"
                    value={headline}
                    onChange={(e) => setHeadline(e.target.value)}
                  />
                </div>
                <div className="field">
                  <label className="field-label" htmlFor="p-current-role">Current status / role</label>
                  <input
                    id="p-current-role"
                    className="field-input"
                    placeholder="B.Tech Student / Software Intern"
                    value={currentRole}
                    onChange={(e) => setCurrentRole(e.target.value)}
                  />
                </div>
                <div className="field">
                  <label className="field-label" htmlFor="p-exp-years">Years of experience</label>
                  <input
                    id="p-exp-years"
                    type="number"
                    min="0"
                    max="60"
                    className="field-input"
                    placeholder="0"
                    value={experienceYears}
                    onChange={(e) => setExperienceYears(e.target.value)}
                  />
                </div>
                <div className="field">
                  <label className="field-label" htmlFor="p-linkedin">LinkedIn URL</label>
                  <input
                    id="p-linkedin"
                    type="url"
                    className="field-input"
                    placeholder="https://linkedin.com/in/yourname"
                    value={linkedinUrl}
                    onChange={(e) => setLinkedinUrl(e.target.value)}
                  />
                </div>
                <div className="field">
                  <label className="field-label" htmlFor="p-portfolio">Portfolio / GitHub URL</label>
                  <input
                    id="p-portfolio"
                    type="url"
                    className="field-input"
                    placeholder="https://github.com/yourname"
                    value={portfolioUrl}
                    onChange={(e) => setPortfolioUrl(e.target.value)}
                  />
                </div>
                <div className="field form-grid-full">
                  <label className="field-label" htmlFor="p-bio">Short bio</label>
                  <textarea
                    id="p-bio"
                    className="field-textarea"
                    placeholder="Summarize your academic focus, projects, and the kind of problems you enjoy solving."
                    value={bio}
                    onChange={(e) => setBio(e.target.value)}
                  />
                </div>
              </div>

              <div className="form-actions">
                <span className="field-hint">Only fields on this tab are updated; other sections stay intact.</span>
                <button
                  type="submit"
                  className="btn btn-primary"
                  disabled={savingSection === "personal"}
                >
                  <Save size={15} />
                  <span>{savingSection === "personal" ? "Saving…" : "Save Personal Details"}</span>
                </button>
              </div>
            </form>
          )}

          {activeTab === "education" && (
            <form className="section-card" onSubmit={handleSaveEducation}>
              <div className="section-header">
                <div>
                  <h2 className="section-title">Education Details</h2>
                  <p className="section-desc">
                    Record your degree, department, institution, graduation year, and CGPA.
                  </p>
                </div>
              </div>

              <div className="form-grid">
                <div className="field">
                  <label className="field-label" htmlFor="ed-level">Education level</label>
                  <select
                    id="ed-level"
                    className="field-select"
                    value={educationLevel}
                    onChange={(e) => setEducationLevel(e.target.value)}
                  >
                    <option value="">Select level</option>
                    <option value="Undergraduate">Undergraduate</option>
                    <option value="Postgraduate">Postgraduate</option>
                    <option value="Doctorate">Doctorate</option>
                    <option value="Diploma">Diploma</option>
                    <option value="High School">High School</option>
                  </select>
                </div>
                <div className="field">
                  <label className="field-label" htmlFor="ed-degree">Degree</label>
                  <input
                    id="ed-degree"
                    className="field-input"
                    placeholder="B.Tech / B.Sc / M.Tech / MBA"
                    value={degree}
                    onChange={(e) => setDegree(e.target.value)}
                  />
                </div>
                <div className="field">
                  <label className="field-label" htmlFor="ed-dept">Department / Major</label>
                  <input
                    id="ed-dept"
                    className="field-input"
                    placeholder="Computer Science & Engineering"
                    value={department}
                    onChange={(e) => setDepartment(e.target.value)}
                  />
                </div>
                <div className="field">
                  <label className="field-label" htmlFor="ed-college">College / University</label>
                  <input
                    id="ed-college"
                    className="field-input"
                    placeholder="Institute name"
                    value={college}
                    onChange={(e) => setCollege(e.target.value)}
                  />
                </div>
                <div className="field">
                  <label className="field-label" htmlFor="ed-year">Graduation year</label>
                  <input
                    id="ed-year"
                    type="number"
                    min="1970"
                    max="2040"
                    className="field-input"
                    placeholder="2027"
                    value={graduationYear}
                    onChange={(e) => setGraduationYear(e.target.value)}
                  />
                </div>
                <div className="field">
                  <label className="field-label" htmlFor="ed-cgpa">CGPA (out of 10.00)</label>
                  <input
                    id="ed-cgpa"
                    type="number"
                    step="0.01"
                    min="0"
                    max="10"
                    className="field-input"
                    placeholder="8.65"
                    value={cgpa}
                    onChange={(e) => setCgpa(e.target.value)}
                  />
                </div>
              </div>

              <div className="form-actions">
                <span className="field-hint">If your institution uses a 4.0 scale, enter your CGPA directly (0–10 supported).</span>
                <button
                  type="submit"
                  className="btn btn-primary"
                  disabled={savingSection === "education"}
                >
                  <Save size={15} />
                  <span>{savingSection === "education" ? "Saving…" : "Save Education Details"}</span>
                </button>
              </div>
            </form>
          )}

          {activeTab === "skills" && (
            <div className="section-card">
              <div className="section-header">
                <div>
                  <h2 className="section-title">Technical Skills</h2>
                  <p className="section-desc">
                    Track languages, frameworks, tools, and platforms with proficiency levels (1–5).
                  </p>
                </div>
                <span className="badge badge-teal">{data?.skills.length ?? 0} saved</span>
              </div>

              <form onSubmit={handleAddSkill} className="exp-form-box">
                <div className="form-grid">
                  <div className="field">
                    <label className="field-label" htmlFor="sk-name">Skill name</label>
                    <input
                      id="sk-name"
                      className="field-input"
                      placeholder="e.g. Python, React, PostgreSQL"
                      value={skillName}
                      onChange={(e) => setSkillName(e.target.value)}
                      required
                    />
                  </div>
                  <div className="field">
                    <label className="field-label" htmlFor="sk-cat">Category</label>
                    <select
                      id="sk-cat"
                      className="field-select"
                      value={skillCategory}
                      onChange={(e) => setSkillCategory(e.target.value)}
                    >
                      {SKILL_CATEGORIES.map((cat) => (
                        <option key={cat} value={cat}>{cat}</option>
                      ))}
                    </select>
                  </div>
                  <div className="field form-grid-full">
                    <span className="field-label">Proficiency level</span>
                    <div className="proficiency-picker">
                      {[1, 2, 3, 4, 5].map((level) => (
                        <button
                          key={level}
                          type="button"
                          className={`prof-btn ${skillProficiency === level ? "selected" : ""}`}
                          onClick={() => setSkillProficiency(level)}
                        >
                          {level} · {PROFICIENCY_LABELS[level]}
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="field">
                    <label className="field-label" htmlFor="sk-years">Years experience (optional)</label>
                    <input
                      id="sk-years"
                      type="number"
                      step="0.5"
                      min="0"
                      max="50"
                      className="field-input"
                      placeholder="1.5"
                      value={skillYears}
                      onChange={(e) => setSkillYears(e.target.value)}
                    />
                  </div>
                  <div className="field" style={{ justifyContent: "flex-end" }}>
                    <button
                      type="submit"
                      className="btn btn-primary"
                      disabled={savingSection === "add-skill"}
                    >
                      <Plus size={15} />
                      <span>{savingSection === "add-skill" ? "Adding…" : "Add Technical Skill"}</span>
                    </button>
                  </div>
                </div>
              </form>

              {data && data.skills.length > 0 ? (
                <div className="skill-list">
                  {data.skills.map((skill) => {
                    const isEditing = editingSkillId === skill.id;
                    return (
                      <div key={skill.id} className="skill-row">
                        <div className="skill-info">
                          <div className="skill-name">{skill.name}</div>
                          <div className="skill-meta">
                            <span>{skill.category}</span>
                            <span>·</span>
                            <span>
                              {PROFICIENCY_LABELS[skill.proficiency_level] ?? `Level ${skill.proficiency_level}`}
                            </span>
                            {skill.years_experience !== null && skill.years_experience !== undefined && (
                              <>
                                <span>·</span>
                                <span>{skill.years_experience} yrs</span>
                              </>
                            )}
                          </div>
                        </div>

                        {isEditing ? (
                          <div className="skill-controls" style={{ flexWrap: "wrap" }}>
                            <select
                              className="field-select"
                              style={{ width: 155, padding: "7px 10px" }}
                              value={editProficiency}
                              onChange={(e) => setEditProficiency(Number(e.target.value))}
                            >
                              {[1, 2, 3, 4, 5].map((lvl) => (
                                <option key={lvl} value={lvl}>
                                  {lvl} · {PROFICIENCY_LABELS[lvl]}
                                </option>
                              ))}
                            </select>
                            <input
                              type="number"
                              step="0.5"
                              min="0"
                              max="50"
                              className="field-input"
                              style={{ width: 82, padding: "7px 10px" }}
                              placeholder="yrs"
                              value={editSkillYears}
                              onChange={(e) => setEditSkillYears(e.target.value)}
                            />
                            <button
                              type="button"
                              className="btn btn-primary"
                              style={{ padding: "7px 12px" }}
                              onClick={() => handleUpdateSkill(skill.id)}
                              disabled={savingSection === `edit-skill-${skill.id}`}
                            >
                              Save
                            </button>
                            <button
                              type="button"
                              className="btn btn-ghost"
                              style={{ padding: "7px 10px" }}
                              onClick={() => setEditingSkillId(null)}
                            >
                              Cancel
                            </button>
                          </div>
                        ) : (
                          <div className="skill-controls">
                            <div className="prof-dots" title={`Proficiency ${skill.proficiency_level} of 5`}>
                              {[1, 2, 3, 4, 5].map((dot) => (
                                <span
                                  key={dot}
                                  className={`prof-dot ${dot <= skill.proficiency_level ? "filled" : ""}`}
                                />
                              ))}
                            </div>
                            <button
                              type="button"
                              className="icon-btn"
                              onClick={() => startEditSkill(skill)}
                              aria-label={`Edit ${skill.name}`}
                            >
                              <Pencil size={14} />
                            </button>
                            <button
                              type="button"
                              className="icon-btn icon-btn-danger"
                              onClick={() => handleDeleteSkill(skill)}
                              aria-label={`Delete ${skill.name}`}
                            >
                              <Trash2 size={14} />
                            </button>
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              ) : (
                <div className="empty-state">
                  No technical skills recorded yet. Add your first skill above to begin mapping your capabilities.
                </div>
              )}
            </div>
          )}

          {activeTab === "goals" && (
            <form className="section-card" onSubmit={handleSaveGoals}>
              <div className="section-header">
                <div>
                  <h2 className="section-title">Soft Skills, Interests &amp; Career Goals</h2>
                  <p className="section-desc">
                    Capture interpersonal strengths, areas of curiosity, target domains, and long-term direction.
                  </p>
                </div>
              </div>

              <div className="form-grid">
                <div className="form-grid-full">
                  <TagInput
                    id="g-soft-skills"
                    label="Soft skills"
                    values={softSkills}
                    onChange={setSoftSkills}
                    placeholder="Add a soft skill (e.g. Communication)"
                    suggestions={SOFT_SKILL_SUGGESTIONS}
                  />
                </div>

                <div className="form-grid-full">
                  <TagInput
                    id="g-interests"
                    label="Interests"
                    values={interests}
                    onChange={setInterests}
                    placeholder="Add an interest (e.g. Applied AI)"
                    suggestions={INTEREST_SUGGESTIONS}
                  />
                </div>

                <div className="form-grid-full">
                  <TagInput
                    id="g-domains"
                    label="Preferred domains"
                    values={preferredDomains}
                    onChange={setPreferredDomains}
                    placeholder="Add a domain (e.g. FinTech)"
                    suggestions={DOMAIN_SUGGESTIONS}
                  />
                </div>

                <div className="field">
                  <label className="field-label" htmlFor="g-target-role">Target role</label>
                  <input
                    id="g-target-role"
                    className="field-input"
                    placeholder="e.g. Machine Learning Engineer"
                    value={targetRole}
                    onChange={(e) => setTargetRole(e.target.value)}
                  />
                </div>

                <div className="field">
                  <label className="field-label" htmlFor="g-work-style">Preferred work arrangement</label>
                  <select
                    id="g-work-style"
                    className="field-select"
                    value={workStyle}
                    onChange={(e) => setWorkStyle(e.target.value)}
                  >
                    <option value="">Select preference</option>
                    <option value="Hybrid">Hybrid</option>
                    <option value="Remote">Remote</option>
                    <option value="On-site">On-site</option>
                    <option value="Flexible">Flexible</option>
                  </select>
                </div>

                <div className="field form-grid-full">
                  <label className="field-label" htmlFor="g-career-goals">Career goals</label>
                  <textarea
                    id="g-career-goals"
                    className="field-textarea"
                    placeholder="Describe the roles, impact, and growth trajectory you are working toward."
                    value={careerGoals}
                    onChange={(e) => setCareerGoals(e.target.value)}
                  />
                </div>
              </div>

              <div className="form-actions">
                <span className="field-hint">Press Enter or click Add after typing each tag before saving.</span>
                <button
                  type="submit"
                  className="btn btn-primary"
                  disabled={savingSection === "goals"}
                >
                  <Save size={15} />
                  <span>{savingSection === "goals" ? "Saving…" : "Save Soft Skills & Goals"}</span>
                </button>
              </div>
            </form>
          )}

          {activeTab === "experience" && (
            <div className="section-card">
              <div className="section-header">
                <div>
                  <h2 className="section-title">Experience &amp; Internships</h2>
                  <p className="section-desc">
                    Document internships, roles, research assistantships, freelance engagements, or major projects.
                  </p>
                </div>
                {!showExpForm && (
                  <button type="button" className="btn btn-primary" onClick={openNewExperience}>
                    <Plus size={15} />
                    <span>Add Experience</span>
                  </button>
                )}
              </div>

              {showExpForm && (
                <form className="exp-form-box" onSubmit={handleSaveExperience}>
                  <div className="form-grid">
                    <div className="field">
                      <label className="field-label" htmlFor="ex-type">Type</label>
                      <select
                        id="ex-type"
                        className="field-select"
                        value={expForm.entry_type}
                        onChange={(e) =>
                          setExpForm((prev) => ({
                            ...prev,
                            entry_type: e.target.value as ExperienceType,
                          }))
                        }
                      >
                        {EXPERIENCE_TYPES.map((opt) => (
                          <option key={opt.value} value={opt.value}>{opt.label}</option>
                        ))}
                      </select>
                    </div>
                    <div className="field">
                      <label className="field-label" htmlFor="ex-org">Organization / Company</label>
                      <input
                        id="ex-org"
                        className="field-input"
                        placeholder="Acme Labs"
                        value={expForm.organization}
                        onChange={(e) => setExpForm((prev) => ({ ...prev, organization: e.target.value }))}
                        required
                      />
                    </div>
                    <div className="field">
                      <label className="field-label" htmlFor="ex-role">Role / Title</label>
                      <input
                        id="ex-role"
                        className="field-input"
                        placeholder="Software Engineering Intern"
                        value={expForm.role_title}
                        onChange={(e) => setExpForm((prev) => ({ ...prev, role_title: e.target.value }))}
                        required
                      />
                    </div>
                    <div className="field">
                      <label className="field-label" htmlFor="ex-loc">Location (optional)</label>
                      <input
                        id="ex-loc"
                        className="field-input"
                        placeholder="Remote / Bengaluru"
                        value={expForm.location}
                        onChange={(e) => setExpForm((prev) => ({ ...prev, location: e.target.value }))}
                      />
                    </div>
                    <div className="field">
                      <label className="field-label" htmlFor="ex-start">Start date</label>
                      <input
                        id="ex-start"
                        type="date"
                        className="field-input"
                        value={expForm.start_date}
                        onChange={(e) => setExpForm((prev) => ({ ...prev, start_date: e.target.value }))}
                        required
                      />
                    </div>
                    <div className="field">
                      <label className="field-label" htmlFor="ex-end">End date</label>
                      <input
                        id="ex-end"
                        type="date"
                        className="field-input"
                        value={expForm.end_date}
                        onChange={(e) => setExpForm((prev) => ({ ...prev, end_date: e.target.value }))}
                        disabled={expForm.is_current}
                      />
                    </div>
                    <div className="field form-grid-full">
                      <label className="checkbox-row">
                        <input
                          type="checkbox"
                          checked={expForm.is_current}
                          onChange={(e) =>
                            setExpForm((prev) => ({
                              ...prev,
                              is_current: e.target.checked,
                              end_date: e.target.checked ? "" : prev.end_date,
                            }))
                          }
                        />
                        <span>I am currently working in this role</span>
                      </label>
                    </div>
                    <div className="field form-grid-full">
                      <label className="field-label" htmlFor="ex-desc">Description &amp; responsibilities</label>
                      <textarea
                        id="ex-desc"
                        className="field-textarea"
                        placeholder="Outline what you built, owned, or researched."
                        value={expForm.description}
                        onChange={(e) => setExpForm((prev) => ({ ...prev, description: e.target.value }))}
                      />
                    </div>
                    <div className="form-grid-full">
                      <TagInput
                        id="ex-highlights"
                        label="Key tools or outcomes"
                        values={expForm.highlights}
                        onChange={(next) => setExpForm((prev) => ({ ...prev, highlights: next }))}
                        placeholder="e.g. FastAPI, Reduced latency by 30%"
                      />
                    </div>
                  </div>

                  <div className="form-actions">
                    <span className="field-hint">
                      {editingExpId ? "Editing existing record." : "Saved immediately to PostgreSQL."}
                    </span>
                    <div className="form-actions-group">
                      <button
                        type="button"
                        className="btn btn-ghost"
                        onClick={() => {
                          setShowExpForm(false);
                          setEditingExpId(null);
                          setExpForm(EMPTY_EXP_FORM);
                        }}
                      >
                        Cancel
                      </button>
                      <button
                        type="submit"
                        className="btn btn-primary"
                        disabled={savingSection === "experience"}
                      >
                        <Save size={15} />
                        <span>
                          {savingSection === "experience"
                            ? "Saving…"
                            : editingExpId
                              ? "Update Experience"
                              : "Save Experience"}
                        </span>
                      </button>
                    </div>
                  </div>
                </form>
              )}

              {data && data.experiences.length > 0 ? (
                <div className="exp-list">
                  {data.experiences.map((exp) => (
                    <article key={exp.id} className="exp-card">
                      <div className="exp-card-top">
                        <div>
                          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                            <h3 className="exp-role">{exp.role_title}</h3>
                            <span className="badge">
                              {EXPERIENCE_TYPES.find((t) => t.value === exp.entry_type)?.label ?? exp.entry_type}
                            </span>
                          </div>
                          <div className="exp-org">{exp.organization}</div>
                          <div className="exp-dates">
                            {formatDateRange(exp)}
                            {exp.location ? ` · ${exp.location}` : ""}
                          </div>
                        </div>

                        <div className="skill-controls">
                          <button
                            type="button"
                            className="icon-btn"
                            onClick={() => openEditExperience(exp)}
                            aria-label={`Edit ${exp.role_title}`}
                          >
                            <Pencil size={14} />
                          </button>
                          <button
                            type="button"
                            className="icon-btn icon-btn-danger"
                            onClick={() => handleDeleteExperience(exp)}
                            aria-label={`Delete ${exp.role_title}`}
                          >
                            <Trash2 size={14} />
                          </button>
                        </div>
                      </div>

                      {exp.description && <p className="exp-desc">{exp.description}</p>}

                      {exp.highlights && exp.highlights.length > 0 && (
                        <div className="exp-highlights">
                          {exp.highlights.map((item) => (
                            <span key={item} className="badge badge-teal">{item}</span>
                          ))}
                        </div>
                      )}
                    </article>
                  ))}
                </div>
              ) : (
                !showExpForm && (
                  <div className="empty-state">
                    No experience or internship entries added yet. Click “Add Experience” to record your work history or major projects.
                  </div>
                )
              )}
            </div>
          )}
        </>
      )}
    </DashboardLayout>
  );
}
