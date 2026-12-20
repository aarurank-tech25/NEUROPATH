import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  Award,
  Briefcase,
  CheckCircle2,
  Compass,
  Download,
  FileText,
  FolderGit2,
  GraduationCap,
  Plus,
  Sparkles,
  Star,
  Trash2,
  Upload,
  X,
} from "lucide-react";
import {
  confirmResumeSkills,
  deleteResume,
  downloadResumeReportPdf,
  fetchCareers,
  fetchResumeDetail,
  fetchResumes,
  matchResumeCareer,
  setPrimaryResume,
  uploadResumeFile,
} from "../api/resumes";
import { ApiError } from "../api/client";
import { DashboardLayout } from "../components/DashboardLayout";
import type {
  CareerListItem,
  ResumeDetailResponse,
  ResumeSkillItem,
  ResumeSummaryItem,
} from "../types/resume";

const SKILL_CATEGORIES = [
  "Programming Languages",
  "Frameworks & Libraries",
  "Databases",
  "Tools & Platforms",
  "Core Concepts",
  "Other",
];

function formatBytes(bytes: number | null): string {
  if (!bytes) return "—";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function ScoreRing({ score }: { score: number }) {
  const clamped = Math.max(0, Math.min(100, score));
  const radius = 54;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (clamped / 100) * circumference;

  return (
    <div className="score-ring-wrap" aria-label={`Resume quality score ${clamped} out of 100`}>
      <svg width="132" height="132" viewBox="0 0 132 132">
        <circle
          cx="66"
          cy="66"
          r={radius}
          fill="none"
          stroke="#e3ded4"
          strokeWidth="10"
        />
        <circle
          cx="66"
          cy="66"
          r={radius}
          fill="none"
          stroke="#2a7478"
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          transform="rotate(-90 66 66)"
        />
      </svg>
      <div className="score-ring-center">
        <div className="score-ring-val">{Math.round(clamped)}</div>
        <div className="score-ring-max">/ 100</div>
      </div>
    </div>
  );
}

export function ResumesPage() {
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const [careers, setCareers] = useState<CareerListItem[]>([]);
  const [resumes, setResumes] = useState<ResumeSummaryItem[]>([]);
  const [selectedResume, setSelectedResume] = useState<ResumeDetailResponse | null>(null);

  const [isLoading, setIsLoading] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [isMatching, setIsMatching] = useState(false);
  const [isSavingSkills, setIsSavingSkills] = useState(false);
  const [isDownloadingPdf, setIsDownloadingPdf] = useState(false);
  const [dragActive, setDragActive] = useState(false);

  const [uploadTitle, setUploadTitle] = useState("");
  const [uploadCareerId, setUploadCareerId] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const [matchCareerId, setMatchCareerId] = useState("");
  const [editableSkills, setEditableSkills] = useState<ResumeSkillItem[]>([]);
  const [newSkillName, setNewSkillName] = useState("");
  const [newSkillCategory, setNewSkillCategory] = useState("Programming Languages");
  const [showRawText, setShowRawText] = useState(false);

  const [notice, setNotice] = useState<{ type: "success" | "error"; text: string } | null>(null);

  const showNotice = (type: "success" | "error", text: string) => {
    setNotice({ type, text });
    if (type === "success") {
      window.setTimeout(() => setNotice((curr) => (curr?.text === text ? null : curr)), 4500);
    }
  };

  const loadDetail = useCallback(async (resumeId: string) => {
    const detail = await fetchResumeDetail(resumeId);
    setSelectedResume(detail);
    setEditableSkills(detail.confirmed_skills ?? []);
    setMatchCareerId(detail.target_career_id ?? "");
  }, []);

  const loadInitial = useCallback(async () => {
    setIsLoading(true);
    try {
      const [careerList, resumeList] = await Promise.all([fetchCareers(), fetchResumes()]);
      setCareers(careerList);
      setResumes(resumeList);
      if (resumeList.length > 0) {
        await loadDetail(resumeList[0].id);
      } else {
        setSelectedResume(null);
      }
    } catch (err) {
      showNotice("error", err instanceof ApiError ? err.message : "Failed to load resumes.");
    } finally {
      setIsLoading(false);
    }
  }, [loadDetail]);

  useEffect(() => {
    void loadInitial();
  }, [loadInitial]);

  const validateAndStageFile = (file: File | undefined | null) => {
    if (!file) return;
    const ext = file.name.split(".").pop()?.toLowerCase() ?? "";
    if (ext !== "pdf" && ext !== "docx") {
      showNotice("error", "Only PDF (.pdf) and Word (.docx) resumes are supported.");
      return;
    }
    if (file.size === 0) {
      showNotice("error", "The selected file is empty.");
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      showNotice("error", "File size must be 10 MB or smaller.");
      return;
    }
    setSelectedFile(file);
    if (!uploadTitle.trim()) {
      setUploadTitle(file.name.replace(/\.[^/.]+$/, ""));
    }
    setNotice(null);
  };

  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) {
      showNotice("error", "Please choose a PDF or DOCX resume to analyze.");
      return;
    }
    setIsUploading(true);
    setNotice(null);
    try {
      const detail = await uploadResumeFile({
        file: selectedFile,
        title: uploadTitle.trim() || undefined,
        targetCareerId: uploadCareerId || undefined,
      });
      const updatedList = await fetchResumes();
      setResumes(updatedList);
      setSelectedResume(detail);
      setEditableSkills(detail.confirmed_skills ?? []);
      setMatchCareerId(detail.target_career_id ?? "");
      setSelectedFile(null);
      setUploadTitle("");
      if (fileInputRef.current) fileInputRef.current.value = "";
      showNotice("success", "Resume extracted, analyzed, and saved to PostgreSQL.");
    } catch (err) {
      showNotice("error", err instanceof ApiError ? err.message : "Failed to analyze resume.");
    } finally {
      setIsUploading(false);
    }
  };

  const handleSelectResume = async (resumeId: string) => {
    setNotice(null);
    try {
      await loadDetail(resumeId);
    } catch (err) {
      showNotice("error", err instanceof ApiError ? err.message : "Could not load resume details.");
    }
  };

  const handleAddEditableSkill = () => {
    const cleaned = newSkillName.trim();
    if (!cleaned) return;
    if (editableSkills.some((s) => s.name.toLowerCase() === cleaned.toLowerCase())) {
      setNewSkillName("");
      return;
    }
    setEditableSkills((prev) => [...prev, { name: cleaned, category: newSkillCategory }]);
    setNewSkillName("");
  };

  const handleRemoveEditableSkill = (name: string) => {
    setEditableSkills((prev) => prev.filter((s) => s.name !== name));
  };

  const handleSaveConfirmedSkills = async () => {
    if (!selectedResume) return;
    setIsSavingSkills(true);
    setNotice(null);
    try {
      const updated = await confirmResumeSkills(selectedResume.id, editableSkills);
      setSelectedResume(updated);
      setEditableSkills(updated.confirmed_skills ?? []);
      setResumes(await fetchResumes());
      showNotice("success", "Skills confirmed and analysis scores recalculated.");
    } catch (err) {
      showNotice("error", err instanceof ApiError ? err.message : "Could not update skills.");
    } finally {
      setIsSavingSkills(false);
    }
  };

  const handleRunCareerMatch = async () => {
    if (!selectedResume || !matchCareerId) {
      showNotice("error", "Select a target career to run matching.");
      return;
    }
    setIsMatching(true);
    setNotice(null);
    try {
      const updated = await matchResumeCareer(selectedResume.id, matchCareerId);
      setSelectedResume(updated);
      setResumes(await fetchResumes());
      showNotice("success", "Career match analysis updated.");
    } catch (err) {
      showNotice("error", err instanceof ApiError ? err.message : "Could not compute career match.");
    } finally {
      setIsMatching(false);
    }
  };

  const handleSetPrimary = async (resumeId: string) => {
    try {
      const updated = await setPrimaryResume(resumeId);
      setResumes(await fetchResumes());
      if (selectedResume?.id === resumeId) {
        setSelectedResume(updated);
      }
      showNotice("success", "Primary resume updated.");
    } catch (err) {
      showNotice("error", err instanceof ApiError ? err.message : "Could not set primary resume.");
    }
  };

  const handleDeleteResume = async (resumeId: string) => {
    try {
      await deleteResume(resumeId);
      const updatedList = await fetchResumes();
      setResumes(updatedList);
      if (selectedResume?.id === resumeId) {
        if (updatedList.length > 0) {
          await loadDetail(updatedList[0].id);
        } else {
          setSelectedResume(null);
        }
      }
      showNotice("success", "Resume deleted.");
    } catch (err) {
      showNotice("error", err instanceof ApiError ? err.message : "Could not delete resume.");
    }
  };

  const handleDownloadPdf = async () => {
    if (!selectedResume) return;
    setIsDownloadingPdf(true);
    setNotice(null);
    try {
      await downloadResumeReportPdf(selectedResume.id, selectedResume.title);
    } catch (err) {
      showNotice("error", err instanceof ApiError ? err.message : "Could not download PDF report.");
    } finally {
      setIsDownloadingPdf(false);
    }
  };

  const analysis = selectedResume?.analysis_results;
  const parsed = selectedResume?.parsed_data;
  const careerMatch = selectedResume?.career_match;

  const skillsChanged =
    JSON.stringify(editableSkills) !== JSON.stringify(selectedResume?.confirmed_skills ?? []);

  return (
    <DashboardLayout>
      <div className="page-header">
        <div>
          <div className="eyebrow">Resume Intelligence</div>
          <h1 className="page-title">Resume Upload &amp; Analysis</h1>
          <p className="page-subtitle">
            Upload PDF or DOCX resumes for real text extraction, transparent quality scoring, skill verification, and career matching.
          </p>
        </div>
        {selectedResume && (
          <button
            type="button"
            className="btn btn-primary"
            onClick={handleDownloadPdf}
            disabled={isDownloadingPdf}
          >
            <Download size={15} />
            <span>{isDownloadingPdf ? "Generating PDF…" : "Download PDF Report"}</span>
          </button>
        )}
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

      {isLoading ? (
        <div className="section-card" style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <div className="spinner" />
          <span>Loading your resumes and career benchmarks…</span>
        </div>
      ) : (
        <div className="resume-workspace-grid">
          {/* Left Column: Upload & Resume History */}
          <div style={{ display: "grid", gap: 20 }}>
            <form className="panel" onSubmit={handleUploadSubmit}>
              <div className="panel-header">
                <h2 className="panel-title">Upload Resume</h2>
                <span className="badge badge-teal">PDF / DOCX</span>
              </div>

              <div
                className={`upload-zone ${dragActive ? "drag-active" : ""}`}
                style={{ marginTop: 14 }}
                onClick={() => fileInputRef.current?.click()}
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragActive(true);
                }}
                onDragLeave={() => setDragActive(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDragActive(false);
                  validateAndStageFile(e.dataTransfer.files[0]);
                }}
              >
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".pdf,.docx"
                  style={{ display: "none" }}
                  onChange={(e) => validateAndStageFile(e.target.files?.[0])}
                />
                <Upload size={22} color="#2a7478" />
                <div className="upload-zone-title">
                  {selectedFile ? selectedFile.name : "Click or drop PDF / DOCX here"}
                </div>
                <div className="upload-zone-sub">
                  {selectedFile
                    ? `${formatBytes(selectedFile.size)} ready to analyze`
                    : "Max 10 MB · Real text extraction + OCR fallback"}
                </div>
              </div>

              <div style={{ display: "grid", gap: 12, marginTop: 14 }}>
                <div className="field">
                  <label className="field-label" htmlFor="r-title">Resume label</label>
                  <input
                    id="r-title"
                    className="field-input"
                    placeholder="e.g. Backend SWE Resume v2"
                    value={uploadTitle}
                    onChange={(e) => setUploadTitle(e.target.value)}
                  />
                </div>

                <div className="field">
                  <label className="field-label" htmlFor="r-career">Target career (optional)</label>
                  <select
                    id="r-career"
                    className="field-select"
                    value={uploadCareerId}
                    onChange={(e) => setUploadCareerId(e.target.value)}
                  >
                    <option value="">Analyze quality first</option>
                    {careers.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.title} ({c.domain})
                      </option>
                    ))}
                  </select>
                </div>

                <button
                  type="submit"
                  className="btn btn-primary btn-block"
                  disabled={isUploading || !selectedFile}
                >
                  <Sparkles size={15} />
                  <span>{isUploading ? "Extracting & Analyzing…" : "Analyze Resume"}</span>
                </button>
              </div>
            </form>

            <div className="panel">
              <div className="panel-header">
                <h2 className="panel-title">Resume History</h2>
                <span className="badge badge-navy">{resumes.length}</span>
              </div>

              {resumes.length > 0 ? (
                <div className="history-list">
                  {resumes.map((item) => {
                    const isActive = selectedResume?.id === item.id;
                    return (
                      <div
                        key={item.id}
                        className={`history-item ${isActive ? "active" : ""}`}
                        onClick={() => void handleSelectResume(item.id)}
                      >
                        <div className="history-item-top">
                          <div className="history-item-title">{item.title}</div>
                          {item.quality_score !== null && (
                            <span className="badge badge-teal">
                              {Math.round(Number(item.quality_score))}/100
                            </span>
                          )}
                        </div>
                        <div className="history-item-meta">
                          <span>{item.original_filename}</span>
                          <span>·</span>
                          <span>{formatBytes(item.file_size_bytes)}</span>
                          {item.target_career_title && (
                            <>
                              <span>·</span>
                              <span>{item.target_career_title} ({item.match_score ?? 0}%)</span>
                            </>
                          )}
                        </div>
                        <div
                          className="history-item-actions"
                          onClick={(e) => e.stopPropagation()}
                        >
                          {item.is_primary ? (
                            <span className="badge badge-navy">
                              <Star size={11} />
                              Primary
                            </span>
                          ) : (
                            <button
                              type="button"
                              className="btn btn-ghost"
                              style={{ padding: "4px 8px", fontSize: 12 }}
                              onClick={() => void handleSetPrimary(item.id)}
                            >
                              Set primary
                            </button>
                          )}
                          <button
                            type="button"
                            className="icon-btn icon-btn-danger"
                            style={{ width: 28, height: 28 }}
                            onClick={() => void handleDeleteResume(item.id)}
                            aria-label={`Delete ${item.title}`}
                          >
                            <Trash2 size={13} />
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <div className="empty-state" style={{ marginTop: 14 }}>
                  No resumes uploaded yet. Upload your first PDF or DOCX resume above.
                </div>
              )}
            </div>
          </div>

          {/* Right Column: Analysis Dashboard */}
          <div>
            {!selectedResume || !analysis || !parsed ? (
              <div className="section-card">
                <div className="empty-state">
                  Upload a PDF or DOCX resume on the left to inspect extracted sections, verify identified skills, evaluate quality scores, and run career-specific matching.
                </div>
              </div>
            ) : (
              <div style={{ display: "grid", gap: 20 }}>
                {/* Warnings if scanned / OCR */}
                {parsed.extraction_warnings && parsed.extraction_warnings.length > 0 && (
                  <div className="alert alert-success">
                    <AlertCircle size={16} style={{ flexShrink: 0, marginTop: 1 }} />
                    <span>{parsed.extraction_warnings.join(" ")}</span>
                  </div>
                )}

                {/* Quality Score Banner */}
                <div className="score-banner">
                  <ScoreRing score={analysis.overall_score} />
                  <div>
                    <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                      <span className="eyebrow">Resume Quality Score</span>
                      <span className="badge badge-teal">{analysis.quality_tier}</span>
                      <span className="badge">{selectedResume.extraction_method}</span>
                    </div>
                    <h2 className="section-title" style={{ marginTop: 6 }}>
                      {selectedResume.title}
                    </h2>
                    <p className="section-desc" style={{ marginTop: 6 }}>
                      {analysis.signals.word_count} words · {analysis.signals.page_count} page(s) ·{" "}
                      {analysis.signals.technical_skill_count} technical skills ·{" "}
                      {analysis.signals.project_count} projects · {analysis.signals.experience_count} experience entries
                    </p>
                    <p className="field-hint" style={{ marginTop: 8 }}>
                      {analysis.methodology_note}
                    </p>
                  </div>
                </div>

                {/* Section Score Breakdown & Skill Distribution Charts */}
                <div className="analysis-two-col">
                  <div className="panel">
                    <div className="panel-header">
                      <h3 className="panel-title">Quality Breakdown</h3>
                      <span className="badge badge-navy">100 pts total</span>
                    </div>
                    <div className="breakdown-list">
                      {analysis.sections.map((sec) => {
                        const pct = sec.max_score
                          ? Math.round((sec.score / sec.max_score) * 100)
                          : 0;
                        return (
                          <div key={sec.key} className="breakdown-row">
                            <div className="breakdown-meta">
                              <span>{sec.label}</span>
                              <strong>
                                {sec.score} / {sec.max_score}
                              </strong>
                            </div>
                            <div className="bar-track">
                              <div
                                className="bar-fill-navy"
                                style={{ width: `${pct}%` }}
                              />
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  <div className="panel">
                    <div className="panel-header">
                      <h3 className="panel-title">Skill Category Distribution</h3>
                      <span className="badge badge-teal">
                        {editableSkills.length} confirmed
                      </span>
                    </div>
                    {analysis.skill_distribution.length > 0 ? (
                      <div className="breakdown-list">
                        {analysis.skill_distribution.map((item) => {
                          const maxCount = Math.max(
                            ...analysis.skill_distribution.map((d) => d.count),
                            1,
                          );
                          const pct = Math.round((item.count / maxCount) * 100);
                          return (
                            <div key={item.category} className="breakdown-row">
                              <div className="breakdown-meta">
                                <span>{item.category}</span>
                                <strong>{item.count}</strong>
                              </div>
                              <div className="bar-track">
                                <div
                                  className="bar-fill-teal"
                                  style={{ width: `${pct}%` }}
                                />
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    ) : (
                      <div className="empty-state" style={{ marginTop: 14 }}>
                        No categorized skills confirmed yet.
                      </div>
                    )}
                  </div>
                </div>

                {/* Skill Identification Confirmation & Correction */}
                <div className="panel">
                  <div className="panel-header">
                    <div>
                      <h3 className="panel-title">Identified Technical Skills (Confirm &amp; Correct)</h3>
                      <p className="field-hint" style={{ marginTop: 2 }}>
                        Review normalized skills extracted from your resume. Add missing ones or remove false positives, then save to recalculate scores.
                      </p>
                    </div>
                    <button
                      type="button"
                      className="btn btn-primary"
                      disabled={isSavingSkills || !skillsChanged}
                      onClick={handleSaveConfirmedSkills}
                    >
                      <CheckCircle2 size={14} />
                      <span>{isSavingSkills ? "Saving…" : "Confirm Skills"}</span>
                    </button>
                  </div>

                  <div className="tag-input-row" style={{ marginTop: 14, flexWrap: "wrap" }}>
                    <input
                      type="text"
                      className="field-input"
                      style={{ flex: "1 1 200px" }}
                      placeholder="Add missing skill (e.g. FastAPI, Docker, SQL)"
                      value={newSkillName}
                      onChange={(e) => setNewSkillName(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") {
                          e.preventDefault();
                          handleAddEditableSkill();
                        }
                      }}
                    />
                    <select
                      className="field-select"
                      style={{ width: 210 }}
                      value={newSkillCategory}
                      onChange={(e) => setNewSkillCategory(e.target.value)}
                    >
                      {SKILL_CATEGORIES.map((cat) => (
                        <option key={cat} value={cat}>{cat}</option>
                      ))}
                    </select>
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={handleAddEditableSkill}
                      disabled={!newSkillName.trim()}
                    >
                      <Plus size={14} />
                      <span>Add</span>
                    </button>
                  </div>

                  {editableSkills.length > 0 ? (
                    <div className="tag-list" style={{ marginTop: 14 }}>
                      {editableSkills.map((sk) => (
                        <span key={sk.name} className="tag-chip" title={sk.category}>
                          <span>{sk.name}</span>
                          <button
                            type="button"
                            className="tag-chip-remove"
                            onClick={() => handleRemoveEditableSkill(sk.name)}
                            aria-label={`Remove ${sk.name}`}
                          >
                            <X size={12} />
                          </button>
                        </span>
                      ))}
                    </div>
                  ) : (
                    <div className="empty-state" style={{ marginTop: 14 }}>
                      No skills listed. Add skills above and click Confirm Skills.
                    </div>
                  )}
                </div>

                {/* Career-Specific Matching */}
                <div className="panel">
                  <div className="panel-header">
                    <div>
                      <h3 className="panel-title">Career-Specific Matching</h3>
                      <p className="field-hint" style={{ marginTop: 2 }}>
                        Compare your confirmed resume skills against weighted benchmarks in PostgreSQL.
                      </p>
                    </div>
                    {careerMatch && (
                      <span className="badge badge-teal">
                        {careerMatch.match_score}% Match · {careerMatch.readiness_level}
                      </span>
                    )}
                  </div>

                  <div className="tag-input-row" style={{ marginTop: 14, flexWrap: "wrap" }}>
                    <select
                      className="field-select"
                      style={{ flex: "1 1 260px" }}
                      value={matchCareerId}
                      onChange={(e) => setMatchCareerId(e.target.value)}
                    >
                      <option value="">Select a target career…</option>
                      {careers.map((c) => (
                        <option key={c.id} value={c.id}>
                          {c.title} — {c.domain} ({c.required_skill_count} skills)
                        </option>
                      ))}
                    </select>
                    <button
                      type="button"
                      className="btn btn-teal"
                      onClick={handleRunCareerMatch}
                      disabled={isMatching || !matchCareerId}
                    >
                      <Compass size={15} />
                      <span>{isMatching ? "Matching…" : "Run Career Match"}</span>
                    </button>
                  </div>

                  {careerMatch ? (
                    <div style={{ marginTop: 18 }}>
                      <div className="progress-meta">
                        <span>
                          <strong>{careerMatch.career_title}</strong> · {careerMatch.readiness_note}
                        </span>
                        <strong>
                          {careerMatch.matched_skill_count}/{careerMatch.total_required_skills} skills ({careerMatch.skill_coverage_percent}%)
                        </strong>
                      </div>
                      <div className="progress-track">
                        <div
                          className="progress-fill"
                          style={{ width: `${careerMatch.skill_coverage_percent}%` }}
                        />
                      </div>

                      <div className="match-skill-grid">
                        <div className="parsed-block">
                          <div className="parsed-block-title">
                            Matching Skills ({careerMatch.matching_skills.length})
                          </div>
                          <div className="tag-list" style={{ marginTop: 10 }}>
                            {careerMatch.matching_skills.length > 0 ? (
                              careerMatch.matching_skills.map((s) => (
                                <span key={s.name} className="tag-chip">
                                  {s.name}{s.is_core ? " · Core" : ""}
                                </span>
                              ))
                            ) : (
                              <span className="field-hint">No matching skills detected yet.</span>
                            )}
                          </div>
                        </div>

                        <div className="parsed-block">
                          <div className="parsed-block-title">
                            Missing Skills ({careerMatch.missing_skills.length})
                          </div>
                          <div className="tag-list" style={{ marginTop: 10 }}>
                            {careerMatch.missing_skills.length > 0 ? (
                              careerMatch.missing_skills.map((s) => (
                                <span key={s.name} className="skill-chip-missing">
                                  {s.name}{s.is_core ? " · Core" : ""}
                                </span>
                              ))
                            ) : (
                              <span className="badge badge-teal">All required skills covered</span>
                            )}
                          </div>
                        </div>
                      </div>

                      {careerMatch.relevant_projects.length > 0 && (
                        <div className="parsed-block" style={{ marginTop: 14 }}>
                          <div className="parsed-block-title">Relevant Projects</div>
                          <div style={{ marginTop: 8, display: "grid", gap: 6 }}>
                            {careerMatch.relevant_projects.map((p) => (
                              <div key={p.title} className="review-line">
                                <strong>{p.title}</strong> — uses {p.matched_skills.join(", ")}
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {careerMatch.recommendations.length > 0 && (
                        <div className="rec-list">
                          {careerMatch.recommendations.map((msg) => (
                            <div key={msg} className="rec-item">
                              <span className="prio-pill prio-medium">Career Fit</span>
                              <span>{msg}</span>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  ) : (
                    <div className="empty-state" style={{ marginTop: 14 }}>
                      Choose a target career above and click “Run Career Match” to evaluate skill coverage and gaps.
                    </div>
                  )}
                </div>

                {/* Extracted Sections: Contact, Education, Projects, Experience */}
                <div className="analysis-two-col">
                  <div className="panel">
                    <div className="panel-header">
                      <h3 className="panel-title">Contact &amp; Education</h3>
                      <GraduationCap size={16} className="metric-icon" />
                    </div>
                    <ul className="detail-list">
                      <li className="detail-row">
                        <span className="detail-key">Detected Name</span>
                        <span className="detail-val">{parsed.name ?? "Not detected"}</span>
                      </li>
                      <li className="detail-row">
                        <span className="detail-key">Email</span>
                        <span className="detail-val">{parsed.contact.email ?? "Not detected"}</span>
                      </li>
                      <li className="detail-row">
                        <span className="detail-key">Phone</span>
                        <span className="detail-val">{parsed.contact.phone ?? "Not detected"}</span>
                      </li>
                      <li className="detail-row">
                        <span className="detail-key">LinkedIn</span>
                        <span className="detail-val detail-mono">
                          {parsed.contact.linkedin_url ?? "Not detected"}
                        </span>
                      </li>
                      <li className="detail-row">
                        <span className="detail-key">GitHub</span>
                        <span className="detail-val detail-mono">
                          {parsed.contact.github_url ?? "Not detected"}
                        </span>
                      </li>
                    </ul>

                    {parsed.education.length > 0 && (
                      <div className="parsed-block-list">
                        {parsed.education.map((edu, idx) => (
                          <div key={`${edu.title}-${idx}`} className="parsed-block">
                            <div className="parsed-block-title">{edu.title}</div>
                            <div className="parsed-block-sub">
                              {[
                                edu.degree,
                                edu.graduation_year ? `Class of ${edu.graduation_year}` : null,
                                edu.cgpa ? `CGPA ${edu.cgpa}` : null,
                              ]
                                .filter(Boolean)
                                .join(" · ") || "Education entry"}
                            </div>
                            {edu.details && <div className="parsed-block-desc">{edu.details}</div>}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  <div className="panel">
                    <div className="panel-header">
                      <h3 className="panel-title">Projects &amp; Experience</h3>
                      <FolderGit2 size={16} className="metric-icon" />
                    </div>
                    <div className="parsed-block-list">
                      {parsed.projects.map((proj, idx) => (
                        <div key={`p-${idx}`} className="parsed-block">
                          <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                            <span className="parsed-block-title">{proj.title}</span>
                            <span className="badge">Project</span>
                          </div>
                          {proj.date_range && <div className="parsed-block-sub">{proj.date_range}</div>}
                          {proj.description && <div className="parsed-block-desc">{proj.description}</div>}
                        </div>
                      ))}
                      {parsed.experience.map((exp, idx) => (
                        <div key={`e-${idx}`} className="parsed-block">
                          <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                            <span className="parsed-block-title">{exp.title}</span>
                            <span className="badge badge-navy">
                              <Briefcase size={11} />
                              Experience
                            </span>
                          </div>
                          {exp.date_range && <div className="parsed-block-sub">{exp.date_range}</div>}
                          {exp.description && <div className="parsed-block-desc">{exp.description}</div>}
                        </div>
                      ))}
                      {parsed.certifications.length > 0 && (
                        <div className="parsed-block">
                          <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                            <span className="parsed-block-title">Certifications</span>
                            <Award size={14} className="metric-icon" />
                          </div>
                          <div className="parsed-block-desc">
                            {parsed.certifications.join(" · ")}
                          </div>
                        </div>
                      )}
                      {parsed.projects.length === 0 &&
                        parsed.experience.length === 0 &&
                        parsed.certifications.length === 0 && (
                          <div className="empty-state">
                            No structured project or experience sections detected in the extracted text.
                          </div>
                        )}
                    </div>
                  </div>
                </div>

                {/* Quality Recommendations & Raw Text Toggle */}
                <div className="panel">
                  <div className="panel-header">
                    <h3 className="panel-title">Improvement Recommendations</h3>
                    <button
                      type="button"
                      className="btn btn-ghost"
                      style={{ padding: "5px 10px", fontSize: 12.5 }}
                      onClick={() => setShowRawText((prev) => !prev)}
                    >
                      <FileText size={14} />
                      <span>{showRawText ? "Hide Extracted Text" : "Inspect Extracted Text"}</span>
                    </button>
                  </div>

                  {analysis.missing_sections.length > 0 && (
                    <div className="missing-pills">
                      <span className="missing-label">Missing / recommended:</span>
                      {analysis.missing_sections.map((sec) => (
                        <span key={sec} className="badge">{sec}</span>
                      ))}
                    </div>
                  )}

                  {analysis.recommendations.length > 0 ? (
                    <div className="rec-list">
                      {analysis.recommendations.map((rec, idx) => (
                        <div key={`${rec.area}-${idx}`} className="rec-item">
                          <span className={`prio-pill prio-${rec.priority}`}>
                            {rec.priority}
                          </span>
                          <div>
                            <strong style={{ color: "#12233b" }}>{rec.area}:</strong> {rec.message}
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="empty-state" style={{ marginTop: 14 }}>
                      All evaluated quality checks look strong.
                    </div>
                  )}

                  {showRawText && selectedResume.raw_text && (
                    <pre className="raw-text-box">{selectedResume.raw_text}</pre>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}
