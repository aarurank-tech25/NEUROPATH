import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Compass,
  GitCompare,
  History,
  Plus,
  RefreshCw,
  Sliders,
  Sparkles,
  X,
} from "lucide-react";
import { fetchCareers } from "../api/resumes";
import {
  compareTwoCareers,
  fetchLatestRecommendations,
  fetchRecommendationHistory,
  generateRecommendations,
  runWhatIfSimulation,
} from "../api/recommendations";
import { ApiError } from "../api/client";
import { DashboardLayout } from "../components/DashboardLayout";
import type { CareerListItem } from "../types/resume";
import type {
  CareerCompareResponse,
  HypotheticalSkill,
  RecommendationHistoryRun,
  RecommendationItem,
  RecommendationRunResponse,
  WhatIfSimulateResponse,
} from "../types/recommendation";

type RecTab = "matches" | "compare" | "simulator" | "history";

const FACTOR_ORDER = [
  "technical_skills",
  "interest_match",
  "education_compatibility",
  "career_goal_alignment",
  "experience_relevance",
];

const PROF_LABELS: Record<number, string> = {
  1: "Beginner",
  2: "Elementary",
  3: "Intermediate",
  4: "Advanced",
  5: "Expert",
};

function formatDate(val: string | null | undefined): string {
  if (!val) return "—";
  const d = new Date(val);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function sourceLabel(src: string): string {
  const map: Record<string, string> = {
    profile_skills: "Profile Skills",
    resume_confirmed_skills: "Confirmed Resume Skills",
    career_assessment: "Career Assessment",
    student_profile: "Student Profile",
    profile_experiences: "Experiences",
  };
  return map[src] ?? src;
}

export function RecommendationsPage() {
  const [activeTab, setActiveTab] = useState<RecTab>("matches");
  const [run, setRun] = useState<RecommendationRunResponse | null>(null);
  const [history, setHistory] = useState<RecommendationHistoryRun[]>([]);
  const [careers, setCareers] = useState<CareerListItem[]>([]);
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const [isLoading, setIsLoading] = useState(true);
  const [isGenerating, setIsGenerating] = useState(false);
  const [notice, setNotice] = useState<{ type: "success" | "error"; text: string } | null>(null);

  // Compare state
  const [compareA, setCompareA] = useState("");
  const [compareB, setCompareB] = useState("");
  const [comparison, setComparison] = useState<CareerCompareResponse | null>(null);
  const [isComparing, setIsComparing] = useState(false);

  // What-If Simulator state
  const [simSkills, setSimSkills] = useState<HypotheticalSkill[]>([]);
  const [simName, setSimName] = useState("");
  const [simLevel, setSimLevel] = useState(4);
  const [simResult, setSimResult] = useState<WhatIfSimulateResponse | null>(null);
  const [isSimulating, setIsSimulating] = useState(false);

  const showNotice = (type: "success" | "error", text: string) => {
    setNotice({ type, text });
    if (type === "success") {
      window.setTimeout(() => setNotice((curr) => (curr?.text === text ? null : curr)), 4500);
    }
  };

  const loadAll = useCallback(async () => {
    setIsLoading(true);
    try {
      const [latest, hist, careerList] = await Promise.all([
        fetchLatestRecommendations(),
        fetchRecommendationHistory(),
        fetchCareers(),
      ]);
      setRun(latest);
      setHistory(hist);
      setCareers(careerList);
      if (latest.recommendations.length > 0) {
        setExpandedId(latest.recommendations[0].career_id);
      }
      if (careerList.length >= 2) {
        setCompareA(latest.recommendations[0]?.career_id ?? careerList[0].id);
        setCompareB(latest.recommendations[1]?.career_id ?? careerList[1].id);
      }
    } catch (err) {
      showNotice("error", err instanceof ApiError ? err.message : "Failed to load recommendations.");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleGenerate = async () => {
    setIsGenerating(true);
    setNotice(null);
    try {
      const created = await generateRecommendations();
      setRun(created);
      setHistory(await fetchRecommendationHistory());
      if (created.recommendations.length > 0) {
        setExpandedId(created.recommendations[0].career_id);
      }
      setActiveTab("matches");
      showNotice("success", "Top 5 career recommendations calculated and saved to PostgreSQL.");
    } catch (err) {
      showNotice("error", err instanceof ApiError ? err.message : "Could not generate recommendations.");
    } finally {
      setIsGenerating(false);
    }
  };

  const handleCompare = async () => {
    if (!compareA || !compareB) {
      showNotice("error", "Select two careers to compare.");
      return;
    }
    if (compareA === compareB) {
      showNotice("error", "Please select two different careers.");
      return;
    }
    setIsComparing(true);
    setNotice(null);
    try {
      const res = await compareTwoCareers(compareA, compareB);
      setComparison(res);
    } catch (err) {
      showNotice("error", err instanceof ApiError ? err.message : "Could not compare selected careers.");
    } finally {
      setIsComparing(false);
    }
  };

  const handleAddSimSkill = () => {
    const cleaned = simName.trim();
    if (!cleaned) return;
    setSimSkills((prev) => {
      const filtered = prev.filter((s) => s.name.toLowerCase() !== cleaned.toLowerCase());
      return [...filtered, { name: cleaned, proficiency_level: simLevel }];
    });
    setSimName("");
  };

  const handleRunSimulation = async () => {
    if (simSkills.length === 0) {
      showNotice("error", "Add at least one hypothetical skill to run the What-If simulation.");
      return;
    }
    setIsSimulating(true);
    setNotice(null);
    try {
      const res = await runWhatIfSimulation(simSkills);
      setSimResult(res);
    } catch (err) {
      showNotice("error", err instanceof ApiError ? err.message : "Could not run simulation.");
    } finally {
      setIsSimulating(false);
    }
  };

  const renderRecommendationCard = (item: RecommendationItem) => {
    const isExpanded = expandedId === item.career_id;
    return (
      <article key={`${item.career_id}-${item.rank}`} className="rec-card">
        <div className="rec-card-top">
          <div style={{ minWidth: 0 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
              <span className="rec-rank-badge">#{item.rank}</span>
              <span className="badge badge-navy">{item.domain}</span>
              <span className="badge badge-teal">{item.readiness_level}</span>
            </div>
            <h3 className="section-title" style={{ marginTop: 8 }}>
              {item.career_title}
            </h3>
            <p className="section-desc" style={{ marginTop: 4 }}>
              {item.rationale}
            </p>
          </div>
          <div className="rec-score-pill">
            <div className="rec-score-big">{item.match_score.toFixed(1)}%</div>
            <div className="rec-score-sub">
              {item.matching_skills.length}/{item.matching_skills.length + item.missing_skills.length} skills · {item.learning_effort} effort
            </div>
          </div>
        </div>

        {/* 5-Factor Weighted Breakdown */}
        <div className="factor-grid">
          {FACTOR_ORDER.map((key) => {
            const f = item.factor_breakdown[key];
            if (!f) return null;
            return (
              <div key={key} className="factor-box" title={f.note}>
                <div className="factor-box-label">
                  <span>{f.label.replace(" Compatibility", "").replace(" Alignment", "")}</span>
                  <span>{f.weight_percent}%</span>
                </div>
                <div className="factor-box-val">{f.score.toFixed(0)}%</div>
                <div className="factor-box-contrib">+{f.contribution.toFixed(1)} pts</div>
              </div>
            );
          })}
        </div>

        <div style={{ marginTop: 14, display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
          <span className="field-hint">
            Avg required proficiency: L{item.required_proficiency_avg} · Estimated gap effort: ~{item.estimated_learning_hours}h
          </span>
          <button
            type="button"
            className="btn btn-ghost"
            style={{ padding: "6px 10px", fontSize: 13 }}
            onClick={() => setExpandedId(isExpanded ? null : item.career_id)}
          >
            <span>{isExpanded ? "Hide Details" : "View Skills & Next Steps"}</span>
            {isExpanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
          </button>
        </div>

        {isExpanded && (
          <div style={{ marginTop: 16, paddingTop: 16, borderTop: "1px solid #efece4" }}>
            <div className="match-skill-grid" style={{ marginTop: 0 }}>
              <div className="parsed-block">
                <div className="parsed-block-title">
                  Matching Skills ({item.matching_skills.length})
                </div>
                <div className="tag-list" style={{ marginTop: 10 }}>
                  {item.matching_skills.length > 0 ? (
                    item.matching_skills.map((s) => (
                      <span key={s.name} className="tag-chip">
                        {s.name} · L{s.user_level}/L{s.required_level}
                        {s.source ? ` (${s.source})` : ""}
                      </span>
                    ))
                  ) : (
                    <span className="field-hint">No matching skills recorded yet.</span>
                  )}
                </div>
              </div>

              <div className="parsed-block">
                <div className="parsed-block-title">
                  Missing Skills ({item.missing_skills.length})
                </div>
                <div className="tag-list" style={{ marginTop: 10 }}>
                  {item.missing_skills.length > 0 ? (
                    item.missing_skills.map((s) => (
                      <span key={s.name} className="skill-chip-missing">
                        {s.name} · req L{s.required_level}
                        {s.is_core ? " · Core" : ""}
                      </span>
                    ))
                  ) : (
                    <span className="badge badge-teal">All required skills covered</span>
                  )}
                </div>
              </div>
            </div>

            {item.relevant_projects.length > 0 && (
              <div className="parsed-block" style={{ marginTop: 14 }}>
                <div className="parsed-block-title">Relevant Projects &amp; Experience</div>
                <div style={{ marginTop: 8, display: "grid", gap: 6 }}>
                  {item.relevant_projects.map((p) => (
                    <div key={p.title} className="review-line">
                      <strong>{p.title}</strong>{" "}
                      <span className="badge" style={{ marginLeft: 4 }}>{p.source}</span>
                      {p.matched_skills.length > 0 && (
                        <span> — {p.matched_skills.join(", ")}</span>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="rec-list">
              {item.suggested_next_steps.map((step) => (
                <div key={step} className="rec-item">
                  <span className="prio-pill prio-low">Next Step</span>
                  <span>{step}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </article>
    );
  };

  return (
    <DashboardLayout>
      <div className="page-header">
        <div>
          <div className="eyebrow">Career Intelligence</div>
          <h1 className="page-title">Career Recommendations</h1>
          <p className="page-subtitle">
            Explainable weighted matching across Technical Skills (35%), Interests (25%), Education (15%), Goals (15%), and Experience (10%).
          </p>
        </div>
        <button
          type="button"
          className="btn btn-primary"
          onClick={handleGenerate}
          disabled={isGenerating}
        >
          <RefreshCw size={15} />
          <span>
            {isGenerating
              ? "Calculating…"
              : run?.has_recommendations
                ? "Regenerate Top 5"
                : "Generate Recommendations"}
          </span>
        </button>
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

      <div className="tab-bar" role="tablist" aria-label="Recommendation tools">
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "matches"}
          className={`tab-btn ${activeTab === "matches" ? "active" : ""}`}
          onClick={() => setActiveTab("matches")}
        >
          <Compass size={15} />
          <span>Top 5 Matches</span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "compare"}
          className={`tab-btn ${activeTab === "compare" ? "active" : ""}`}
          onClick={() => setActiveTab("compare")}
        >
          <GitCompare size={15} />
          <span>Compare Careers</span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "simulator"}
          className={`tab-btn ${activeTab === "simulator" ? "active" : ""}`}
          onClick={() => setActiveTab("simulator")}
        >
          <Sliders size={15} />
          <span>What-If Simulator</span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "history"}
          className={`tab-btn ${activeTab === "history" ? "active" : ""}`}
          onClick={() => setActiveTab("history")}
        >
          <History size={15} />
          <span>History ({history.length})</span>
        </button>
      </div>

      {isLoading ? (
        <div className="section-card" style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <div className="spinner" />
          <span>Loading career recommendations and taxonomy…</span>
        </div>
      ) : (
        <>
          {activeTab === "matches" && (
            <div style={{ marginTop: 20, display: "grid", gap: 18 }}>
              {run?.has_recommendations ? (
                <>
                  {/* Career Compatibility Chart */}
                  <div className="panel">
                    <div className="panel-header">
                      <div>
                        <h2 className="panel-title">Career Compatibility Chart</h2>
                        <p className="field-hint" style={{ marginTop: 2 }}>
                          Generated {formatDate(run.generated_at)} · Sources:{" "}
                          {run.data_sources_used.length > 0
                            ? run.data_sources_used.map(sourceLabel).join(", ")
                            : "Baseline profile"}
                        </p>
                      </div>
                      <span className="badge badge-navy">{run.model_version}</span>
                    </div>
                    <div className="breakdown-list">
                      {run.recommendations.map((rec) => (
                        <div key={rec.career_id} className="breakdown-row">
                          <div className="breakdown-meta">
                            <span>
                              #{rec.rank} {rec.career_title}{" "}
                              <span style={{ color: "#6b7685", fontSize: 12 }}>
                                ({rec.readiness_level})
                              </span>
                            </span>
                            <strong>{rec.match_score.toFixed(1)}%</strong>
                          </div>
                          <div className="bar-track">
                            <div
                              className={rec.rank === 1 ? "bar-fill-teal" : "bar-fill-navy"}
                              style={{ width: `${Math.max(2, rec.match_score)}%` }}
                            />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Top 5 Detailed Cards */}
                  {run.recommendations.map((item) => renderRecommendationCard(item))}
                </>
              ) : (
                <div className="section-card">
                  <div className="empty-state">
                    <p style={{ marginBottom: 14 }}>
                      No recommendations generated yet. Click the button below to evaluate all indexed careers using your real profile, assessment, skills, experiences, and confirmed resume skills.
                    </p>
                    <button
                      type="button"
                      className="btn btn-primary"
                      onClick={handleGenerate}
                      disabled={isGenerating}
                    >
                      <Sparkles size={15} />
                      <span>{isGenerating ? "Calculating…" : "Generate My Top 5 Careers"}</span>
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}

          {activeTab === "compare" && (
            <div className="section-card">
              <div className="section-header">
                <div>
                  <h2 className="section-title">Side-by-Side Career Comparison</h2>
                  <p className="section-desc">
                    Compare two career tracks across weighted compatibility, education fit, missing skills, learning effort, and readiness.
                  </p>
                </div>
              </div>

              <div className="tag-input-row" style={{ flexWrap: "wrap" }}>
                <select
                  className="field-select"
                  style={{ flex: "1 1 220px" }}
                  value={compareA}
                  onChange={(e) => setCompareA(e.target.value)}
                >
                  {careers.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.title} ({c.domain})
                    </option>
                  ))}
                </select>
                <span className="field-hint">vs</span>
                <select
                  className="field-select"
                  style={{ flex: "1 1 220px" }}
                  value={compareB}
                  onChange={(e) => setCompareB(e.target.value)}
                >
                  {careers.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.title} ({c.domain})
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={handleCompare}
                  disabled={isComparing}
                >
                  <GitCompare size={15} />
                  <span>{isComparing ? "Comparing…" : "Compare"}</span>
                </button>
              </div>

              {comparison && (
                <>
                  <div className="alert alert-success" style={{ marginTop: 18 }}>
                    <CheckCircle2 size={16} style={{ flexShrink: 0, marginTop: 1 }} />
                    <span>{comparison.recommended_choice}</span>
                  </div>

                  <div className="compare-grid">
                    {[comparison.career_a, comparison.career_b].map((c) => (
                      <div key={c.career_id} className="parsed-block" style={{ padding: 18 }}>
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                          <h3 className="panel-title">{c.career_title}</h3>
                          <span className="badge badge-teal">{c.match_score.toFixed(1)}%</span>
                        </div>
                        <div className="field-hint" style={{ marginTop: 4 }}>
                          {c.domain} · {c.readiness_level} · {c.learning_effort} effort (~{c.estimated_learning_hours}h)
                        </div>
                        <p className="parsed-block-desc">{c.education_requirement}</p>

                        <div className="breakdown-list">
                          {FACTOR_ORDER.map((k) => {
                            const f = c.factor_breakdown[k];
                            if (!f) return null;
                            return (
                              <div key={k} className="breakdown-row">
                                <div className="breakdown-meta">
                                  <span>{f.label}</span>
                                  <strong>{f.score.toFixed(0)}%</strong>
                                </div>
                                <div className="bar-track">
                                  <div className="bar-fill-navy" style={{ width: `${f.score}%` }} />
                                </div>
                              </div>
                            );
                          })}
                        </div>

                        <div style={{ marginTop: 14 }}>
                          <div className="parsed-block-title">
                            Missing Skills ({c.missing_skills.length})
                          </div>
                          <div className="tag-list" style={{ marginTop: 8 }}>
                            {c.missing_skills.length > 0 ? (
                              c.missing_skills.map((m) => (
                                <span key={m.name} className="skill-chip-missing">
                                  {m.name}
                                </span>
                              ))
                            ) : (
                              <span className="badge badge-teal">None</span>
                            )}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>

                  <div className="review-grid">
                    <div className="review-box">
                      <div className="review-box-title">Shared Required Skills</div>
                      <div className="review-line">
                        {comparison.shared_required_skills.join(", ") || "None"}
                      </div>
                    </div>
                    <div className="review-box">
                      <div className="review-box-title">Unique Skills Split</div>
                      <div className="review-line">
                        <strong>{comparison.career_a.career_title}:</strong>{" "}
                        {comparison.unique_to_a.join(", ") || "None"}
                      </div>
                      <div className="review-line">
                        <strong>{comparison.career_b.career_title}:</strong>{" "}
                        {comparison.unique_to_b.join(", ") || "None"}
                      </div>
                    </div>
                  </div>
                </>
              )}
            </div>
          )}

          {activeTab === "simulator" && (
            <div className="section-card">
              <div className="section-header">
                <div>
                  <h2 className="section-title">What-If Career Simulator</h2>
                  <p className="section-desc">
                    Test how learning new skills or improving proficiency changes your career match scores. Nothing here modifies your saved profile.
                  </p>
                </div>
                <span className="badge badge-teal">Non-Destructive</span>
              </div>

              <div className="tag-input-row" style={{ flexWrap: "wrap" }}>
                <input
                  type="text"
                  className="field-input"
                  style={{ flex: "1 1 220px" }}
                  placeholder="Hypothetical skill (e.g. Kubernetes, PyTorch, AWS)"
                  value={simName}
                  onChange={(e) => setSimName(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") {
                      e.preventDefault();
                      handleAddSimSkill();
                    }
                  }}
                />
                <select
                  className="field-select"
                  style={{ width: 170 }}
                  value={simLevel}
                  onChange={(e) => setSimLevel(Number(e.target.value))}
                >
                  {[1, 2, 3, 4, 5].map((lvl) => (
                    <option key={lvl} value={lvl}>
                      L{lvl} · {PROF_LABELS[lvl]}
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={handleAddSimSkill}
                  disabled={!simName.trim()}
                >
                  <Plus size={14} />
                  <span>Add Skill</span>
                </button>
                <button
                  type="button"
                  className="btn btn-teal"
                  onClick={handleRunSimulation}
                  disabled={isSimulating || simSkills.length === 0}
                >
                  <ArrowRight size={15} />
                  <span>{isSimulating ? "Simulating…" : "Simulate Impact"}</span>
                </button>
              </div>

              {simSkills.length > 0 && (
                <div className="tag-list" style={{ marginTop: 14 }}>
                  {simSkills.map((sk) => (
                    <span key={sk.name} className="tag-chip">
                      <span>
                        {sk.name} (L{sk.proficiency_level})
                      </span>
                      <button
                        type="button"
                        className="tag-chip-remove"
                        onClick={() =>
                          setSimSkills((prev) => prev.filter((item) => item.name !== sk.name))
                        }
                        aria-label={`Remove ${sk.name}`}
                      >
                        <X size={12} />
                      </button>
                    </span>
                  ))}
                </div>
              )}

              {simResult ? (
                <div style={{ overflowX: "auto" }}>
                  <table className="sim-table">
                    <thead>
                      <tr>
                        <th>Career</th>
                        <th>Before</th>
                        <th>After</th>
                        <th>Impact</th>
                        <th>Readiness Shift</th>
                        <th>Newly Matched Skills</th>
                      </tr>
                    </thead>
                    <tbody>
                      {simResult.comparisons.map((row) => (
                        <tr key={row.career_id}>
                          <td>
                            <strong style={{ color: "#12233b" }}>{row.career_title}</strong>
                            <div className="field-hint">{row.domain}</div>
                          </td>
                          <td>{row.baseline_score.toFixed(1)}%</td>
                          <td>
                            <strong>{row.simulated_score.toFixed(1)}%</strong>
                          </td>
                          <td>
                            <span
                              className={
                                row.delta > 0
                                  ? "delta-positive"
                                  : row.delta < 0
                                    ? "delta-negative"
                                    : "delta-zero"
                              }
                            >
                              {row.delta > 0 ? `+${row.delta.toFixed(1)}` : row.delta.toFixed(1)} pts
                            </span>
                          </td>
                          <td>
                            <span className="field-hint">
                              {row.baseline_readiness} → <strong>{row.simulated_readiness}</strong>
                            </span>
                          </td>
                          <td>
                            {row.newly_matched_skills.length > 0 ? (
                              <span className="badge badge-teal">
                                {row.newly_matched_skills.join(", ")}
                              </span>
                            ) : (
                              <span className="field-hint">Proficiency boost only / no change</span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="empty-state" style={{ marginTop: 18 }}>
                  Add one or more hypothetical skills above and click “Simulate Impact” to inspect before-and-after match scores.
                </div>
              )}
            </div>
          )}

          {activeTab === "history" && (
            <div style={{ marginTop: 20, display: "grid", gap: 14 }}>
              {history.length > 0 ? (
                history.map((h) => (
                  <div key={h.run_id} className="history-run-card">
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
                      <div>
                        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                          <strong style={{ color: "#12233b" }}>Top Match: {h.top_career_title}</strong>
                          <span className={`badge ${h.status === "active" ? "badge-teal" : ""}`}>
                            {h.status === "active" ? "Latest" : "Archived"}
                          </span>
                        </div>
                        <div className="field-hint" style={{ marginTop: 4 }}>
                          Generated {formatDate(h.generated_at)} · Run ID {h.run_id.slice(0, 8)}
                        </div>
                      </div>
                      <span className="badge badge-navy">{h.top_match_score.toFixed(1)}%</span>
                    </div>
                    <div className="tag-list" style={{ marginTop: 12 }}>
                      {h.items.map((item) => (
                        <span key={item.career_id} className="badge">
                          #{item.rank} {item.career_title}: {item.match_score.toFixed(1)}%
                        </span>
                      ))}
                    </div>
                  </div>
                ))
              ) : (
                <div className="section-card">
                  <div className="empty-state">
                    No recommendation history recorded yet. Generate your first Top 5 matches to begin tracking progress over time.
                  </div>
                </div>
              )}
            </div>
          )}
        </>
      )}
    </DashboardLayout>
  );
}
