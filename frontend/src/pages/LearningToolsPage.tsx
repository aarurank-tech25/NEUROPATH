import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  Award,
  Bot,
  Calendar,
  CheckCircle2,
  FolderKanban,
  Plus,
  Send,
  Sparkles,
  Trash2,
  Trophy,
} from "lucide-react";
import { fetchCareers } from "../api/resumes";
import {
  createPlannerTask,
  deletePlannerTask,
  fetchAchievements,
  fetchLearningAnalytics,
  fetchPlanner,
  fetchProjects,
  fetchQuiz,
  fetchQuizzes,
  fetchRoadmaps,
  generateRoadmap,
  sendAssistantMessage,
  submitProject,
  submitQuiz,
  toggleRoadmapStep,
  updatePlannerSettings,
  updatePlannerTask,
} from "../api/learning";
import { ApiError } from "../api/client";
import { DashboardLayout } from "../components/DashboardLayout";
import { LmsNavBar } from "../components/LmsNavBar";

/* eslint-disable @typescript-eslint/no-explicit-any */

export function RoadmapsPage() {
  const [roadmaps, setRoadmaps] = useState<any[]>([]);
  const [careers, setCareers] = useState<any[]>([]);
  const [selectedCareerId, setSelectedCareerId] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    const [r, c] = await Promise.all([fetchRoadmaps(), fetchCareers()]);
    setRoadmaps(r);
    setCareers(c);
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleGenerate = async () => {
    setBusy(true);
    setNotice(null);
    try {
      await generateRoadmap(selectedCareerId || undefined);
      setNotice("Personalized roadmap generated from your real skill gaps.");
      await load();
    } catch (err) {
      setNotice(err instanceof ApiError ? err.message : "Could not generate roadmap.");
    } finally {
      setBusy(false);
    }
  };

  const handleToggleStep = async (stepId: string, nextVal: boolean) => {
    await toggleRoadmapStep(stepId, nextVal);
    await load();
  };

  return (
    <DashboardLayout>
      <div className="page-header">
        <div>
          <div className="eyebrow">Personalized Learning</div>
          <h1 className="page-title">Career Roadmaps</h1>
          <p className="page-subtitle">Structured beginner-to-advanced milestones generated from Phase 4 gaps.</p>
        </div>
      </div>
      <LmsNavBar />

      {notice && (
        <div className="alert alert-success" style={{ marginTop: 16 }}>
          <CheckCircle2 size={16} />
          <span>{notice}</span>
        </div>
      )}

      <div className="panel" style={{ marginTop: 20 }}>
        <div className="tag-input-row" style={{ flexWrap: "wrap" }}>
          <select
            className="field-select"
            style={{ flex: "1 1 260px" }}
            value={selectedCareerId}
            onChange={(e) => setSelectedCareerId(e.target.value)}
          >
            <option value="">Use my top Phase 4 recommendation</option>
            {careers.map((c) => (
              <option key={c.id} value={c.id}>{c.title} ({c.domain})</option>
            ))}
          </select>
          <button type="button" className="btn btn-primary" disabled={busy} onClick={() => void handleGenerate()}>
            <Sparkles size={15} />
            <span>{busy ? "Generating…" : "Generate Roadmap"}</span>
          </button>
        </div>
      </div>

      {roadmaps.length === 0 ? (
        <div className="section-card">
          <div className="empty-state">No roadmaps yet. Click Generate Roadmap above to build one from your skill gaps.</div>
        </div>
      ) : (
        <div style={{ marginTop: 20, display: "grid", gap: 18 }}>
          {roadmaps.map((rm) => (
            <div key={rm.id} className="rec-card">
              <div className="rec-card-top">
                <div>
                  <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                    <span className="badge badge-navy">{rm.status}</span>
                    <span className="badge badge-teal">~{rm.target_duration_weeks} week(s)</span>
                  </div>
                  <h3 className="section-title" style={{ marginTop: 8 }}>{rm.title}</h3>
                  <p className="section-desc">{rm.summary}</p>
                </div>
                <div className="rec-score-pill">
                  <div className="rec-score-big">{Math.round(rm.progress_percent)}%</div>
                  <div className="rec-score-sub">Completed</div>
                </div>
              </div>
              <div className="progress-track" style={{ marginTop: 12 }}>
                <div className="progress-fill" style={{ width: `${rm.progress_percent}%` }} />
              </div>

              <div className="module-list" style={{ marginTop: 16 }}>
                {(rm.steps ?? []).map((st: any) => (
                  <div key={st.id} className="module-row">
                    <label className="checkbox-row" style={{ alignItems: "flex-start" }}>
                      <input
                        type="checkbox"
                        checked={st.is_completed}
                        onChange={(e) => void handleToggleStep(st.id, e.target.checked)}
                        style={{ marginTop: 4 }}
                      />
                      <div>
                        <div className="module-name">
                          {st.step_order}. {st.title}{" "}
                          <span className="badge" style={{ marginLeft: 6 }}>{st.phase_level}</span>
                        </div>
                        <div className="module-meta">{st.description}</div>
                      </div>
                    </label>
                    <div className="skill-controls">
                      <span className="badge badge-teal">~{st.estimated_hours}h</span>
                      {st.resource_url && (
                        <Link to={st.resource_url} className="btn btn-ghost" style={{ padding: "5px 10px", fontSize: 12 }}>
                          Open
                        </Link>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </DashboardLayout>
  );
}

export function QuizzesPage() {
  const [quizzes, setQuizzes] = useState<any[]>([]);
  const [activeQuiz, setActiveQuiz] = useState<any>(null);
  const [answers, setAnswers] = useState<Record<string, string[]>>({});
  const [result, setResult] = useState<any>(null);
  const [busy, setBusy] = useState(false);

  const loadList = useCallback(async () => {
    setQuizzes(await fetchQuizzes());
  }, []);

  useEffect(() => {
    void loadList();
  }, [loadList]);

  const openQuiz = async (quizId: string) => {
    setResult(null);
    setAnswers({});
    setActiveQuiz(await fetchQuiz(quizId));
  };

  const selectOption = (q: any, optionId: string) => {
    setAnswers((prev) => {
      if (q.question_type === "multiple_choice") {
        const curr = prev[q.id] ?? [];
        const next = curr.includes(optionId) ? curr.filter((x) => x !== optionId) : [...curr, optionId];
        return { ...prev, [q.id]: next };
      }
      return { ...prev, [q.id]: [optionId] };
    });
  };

  const handleSubmit = async () => {
    if (!activeQuiz) return;
    setBusy(true);
    try {
      const res = await submitQuiz(activeQuiz.id, answers);
      setResult(res);
      await loadList();
    } finally {
      setBusy(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="page-header">
        <div>
          <div className="eyebrow">Skill Verification</div>
          <h1 className="page-title">Quizzes &amp; Assessments</h1>
          <p className="page-subtitle">Instant server-side evaluation with explanations and provenance-tracked skill updates.</p>
        </div>
      </div>
      <LmsNavBar />

      <div className="resume-workspace-grid">
        <div className="panel">
          <div className="panel-header">
            <h2 className="panel-title">Available Quizzes</h2>
            <span className="badge badge-navy">{quizzes.length}</span>
          </div>
          <div className="history-list">
            {quizzes.map((q) => (
              <div
                key={q.id}
                className={`history-item ${activeQuiz?.id === q.id ? "active" : ""}`}
                onClick={() => void openQuiz(q.id)}
              >
                <div className="history-item-top">
                  <span className="history-item-title">{q.title}</span>
                  {q.passed && <span className="badge badge-teal">Passed</span>}
                </div>
                <div className="history-item-meta">
                  <span>{q.difficulty}</span>
                  <span>·</span>
                  <span>{q.question_count} Qs</span>
                  <span>·</span>
                  <span>Pass {q.passing_score}%</span>
                </div>
                {q.best_score !== null && (
                  <div className="field-hint" style={{ marginTop: 4 }}>Best score: {q.best_score}%</div>
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="section-card" style={{ marginTop: 0 }}>
          {!activeQuiz ? (
            <div className="empty-state">Select a quiz from the left to start your assessment.</div>
          ) : (
            <>
              <div className="section-header">
                <div>
                  <h2 className="section-title">{activeQuiz.title}</h2>
                  <p className="section-desc">{activeQuiz.description}</p>
                </div>
                <span className="badge badge-teal">+{activeQuiz.xp_reward} XP on pass</span>
              </div>

              {result ? (
                <div>
                  <div className={`alert ${result.passed ? "alert-success" : "alert-error"}`}>
                    {result.passed ? <CheckCircle2 size={16} /> : <AlertCircle size={16} />}
                    <span>
                      Score: <strong>{result.score_percent}%</strong> ({result.earned_points}/{result.total_points}) —{" "}
                      {result.passed ? "Passed!" : `Need ${result.passing_score}% to pass.`}
                      {result.xp_awarded > 0 ? ` (+${result.xp_awarded} XP)` : ""}
                    </span>
                  </div>
                  <div className="rec-list">
                    {(result.breakdown ?? []).map((b: any, idx: number) => (
                      <div key={b.question_id} className="parsed-block">
                        <div className="parsed-block-title">
                          Q{idx + 1}. {b.prompt}{" "}
                          <span className={`badge ${b.is_correct ? "badge-teal" : ""}`} style={{ marginLeft: 6 }}>
                            {b.is_correct ? "Correct" : "Incorrect"}
                          </span>
                        </div>
                        <div className="parsed-block-desc">{b.explanation}</div>
                      </div>
                    ))}
                  </div>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    style={{ marginTop: 16 }}
                    onClick={() => void openQuiz(activeQuiz.id)}
                  >
                    Retake Quiz
                  </button>
                </div>
              ) : (
                <div style={{ display: "grid", gap: 18 }}>
                  {(activeQuiz.questions ?? []).map((q: any, idx: number) => {
                    const selected = answers[q.id] ?? [];
                    return (
                      <div key={q.id} className="parsed-block">
                        <div className="parsed-block-title">
                          {idx + 1}. {q.prompt}
                        </div>
                        <div className="field-hint" style={{ marginTop: 2 }}>
                          {q.question_type === "multiple_choice" ? "Select all that apply" : "Select one answer"}
                        </div>
                        <div style={{ display: "grid", gap: 8, marginTop: 10 }}>
                          {q.options.map((opt: any) => (
                            <button
                              key={opt.id}
                              type="button"
                              className={`option-card ${selected.includes(opt.id) ? "selected" : ""}`}
                              onClick={() => selectOption(q, opt.id)}
                            >
                              <span>{opt.option_text}</span>
                            </button>
                          ))}
                        </div>
                      </div>
                    );
                  })}
                  <button type="button" className="btn btn-primary" disabled={busy} onClick={() => void handleSubmit()}>
                    <Send size={15} />
                    <span>{busy ? "Evaluating…" : "Submit Assessment"}</span>
                  </button>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </DashboardLayout>
  );
}

export function ProjectsPage() {
  const [projects, setProjects] = useState<any[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [desc, setDesc] = useState("");
  const [repoUrl, setRepoUrl] = useState("");
  const [demoUrl, setDemoUrl] = useState("");
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    const rows = await fetchProjects();
    setProjects(rows);
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSubmit = async (projectId: string) => {
    setNotice(null);
    try {
      const res = await submitProject(projectId, {
        description: desc,
        repository_url: repoUrl || undefined,
        demo_url: demoUrl || undefined,
      });
      setNotice(
        `Project submission recorded.${res.xp_awarded > 0 ? ` (+${res.xp_awarded} XP)` : ""}`,
      );
      setSelectedId(null);
      setDesc("");
      setRepoUrl("");
      setDemoUrl("");
      await load();
    } catch (err) {
      setNotice(err instanceof ApiError ? err.message : "Could not submit project.");
    }
  };

  return (
    <DashboardLayout>
      <div className="page-header">
        <div>
          <div className="eyebrow">Applied Practice</div>
          <h1 className="page-title">Project Workspace</h1>
          <p className="page-subtitle">Build career-aligned portfolio projects with structured objectives and milestones.</p>
        </div>
      </div>
      <LmsNavBar />

      {notice && (
        <div className="alert alert-success" style={{ marginTop: 16 }}>
          <CheckCircle2 size={16} />
          <span>{notice}</span>
        </div>
      )}

      <div style={{ marginTop: 20, display: "grid", gap: 16 }}>
        {projects.map((p) => (
          <article key={p.id} className="rec-card">
            <div className="rec-card-top">
              <div>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  <span className="badge badge-navy">{p.difficulty}</span>
                  {p.career_title && <span className="badge badge-teal">{p.career_title}</span>}
                  <span className="badge">~{p.estimated_hours}h · +{p.xp_reward} XP</span>
                  {p.submission && <span className="badge badge-teal">Submitted</span>}
                </div>
                <h3 className="section-title" style={{ marginTop: 8 }}>{p.title}</h3>
                <p className="section-desc">{p.description}</p>
              </div>
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => {
                  setSelectedId(selectedId === p.id ? null : p.id);
                  setDesc(p.submission?.description ?? "");
                  setRepoUrl(p.submission?.repository_url ?? "");
                  setDemoUrl(p.submission?.demo_url ?? "");
                }}
              >
                <FolderKanban size={15} />
                <span>{p.submission ? "Update Submission" : "Submit Project"}</span>
              </button>
            </div>

            <div className="tag-list" style={{ marginTop: 12 }}>
              {(p.required_skills ?? []).map((s: string) => (
                <span key={s} className="tag-chip">{s}</span>
              ))}
            </div>

            <div className="review-grid">
              <div className="review-box">
                <div className="review-box-title">Objectives</div>
                {(p.objectives ?? []).map((o: string) => (
                  <div key={o} className="review-line">• {o}</div>
                ))}
              </div>
              <div className="review-box">
                <div className="review-box-title">Milestones</div>
                {(p.milestones ?? []).map((m: string) => (
                  <div key={m} className="review-line">• {m}</div>
                ))}
              </div>
            </div>

            {p.submission?.feedback && (
              <div className="field-hint" style={{ marginTop: 10 }}>
                <strong>Status note:</strong> {p.submission.feedback}
              </div>
            )}

            {selectedId === p.id && (
              <div className="exp-form-box" style={{ marginTop: 16 }}>
                <div className="form-grid">
                  <div className="field form-grid-full">
                    <label className="field-label">Submission description (min 10 characters)</label>
                    <textarea
                      className="field-textarea"
                      value={desc}
                      onChange={(e) => setDesc(e.target.value)}
                      placeholder="Summarize your architecture, key decisions, and what you built."
                    />
                  </div>
                  <div className="field">
                    <label className="field-label">Repository URL (optional)</label>
                    <input className="field-input" value={repoUrl} onChange={(e) => setRepoUrl(e.target.value)} placeholder="https://github.com/..." />
                  </div>
                  <div className="field">
                    <label className="field-label">Live Demo URL (optional)</label>
                    <input className="field-input" value={demoUrl} onChange={(e) => setDemoUrl(e.target.value)} placeholder="https://..." />
                  </div>
                </div>
                <div className="form-actions">
                  <span className="field-hint">External repositories are not auto-executed in this environment.</span>
                  <button type="button" className="btn btn-teal" onClick={() => void handleSubmit(p.id)}>
                    Save Submission
                  </button>
                </div>
              </div>
            )}
          </article>
        ))}
      </div>
    </DashboardLayout>
  );
}

export function PlannerPage() {
  const [data, setData] = useState<any>(null);
  const [title, setTitle] = useState("");
  const [dateStr, setDateStr] = useState(() => new Date().toISOString().slice(0, 10));
  const [minutes, setMinutes] = useState(45);
  const [taskType, setTaskType] = useState("study");
  const [weeklyTarget, setWeeklyTarget] = useState(8);

  const load = useCallback(async () => {
    const res = await fetchPlanner();
    setData(res);
    setWeeklyTarget(res.settings.weekly_hours_target);
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;
    await createPlannerTask({
      title: title.trim(),
      task_type: taskType,
      scheduled_date: dateStr,
      estimated_minutes: minutes,
    });
    setTitle("");
    await load();
  };

  const handleSaveTarget = async () => {
    await updatePlannerSettings({
      weekly_hours_target: weeklyTarget,
      daily_minutes_goal: Math.max(15, Math.round((weeklyTarget * 60) / 5)),
      preferred_days: data?.settings?.preferred_days ?? ["Mon", "Tue", "Wed", "Thu", "Fri"],
    });
    await load();
  };

  return (
    <DashboardLayout>
      <div className="page-header">
        <div>
          <div className="eyebrow">Schedule &amp; Goals</div>
          <h1 className="page-title">Weekly Learning Planner</h1>
          <p className="page-subtitle">Set weekly study targets, schedule tasks, track missed items, and reschedule cleanly.</p>
        </div>
      </div>
      <LmsNavBar />

      {data && (
        <div className="content-grid">
          <div className="panel">
            <div className="panel-header">
              <h2 className="panel-title">Weekly Target</h2>
              <Calendar size={16} className="metric-icon" />
            </div>
            <div className="tag-input-row" style={{ marginTop: 14 }}>
              <input
                type="number"
                min={1}
                max={80}
                className="field-input"
                style={{ width: 120 }}
                value={weeklyTarget}
                onChange={(e) => setWeeklyTarget(Number(e.target.value))}
              />
              <span className="field-hint">hours / week</span>
              <button type="button" className="btn btn-secondary" onClick={() => void handleSaveTarget()}>
                Save Target
              </button>
            </div>
            <div className="progress-meta" style={{ marginTop: 16 }}>
              <span>Completed this week</span>
              <strong>{data.week_summary.completed_minutes} / {data.week_summary.target_minutes} min</strong>
            </div>
            <div className="progress-track">
              <div
                className="progress-fill"
                style={{
                  width: `${Math.min(100, Math.round((data.week_summary.completed_minutes / Math.max(data.week_summary.target_minutes, 1)) * 100))}%`,
                }}
              />
            </div>
          </div>

          <form className="panel" onSubmit={handleAdd}>
            <div className="panel-header">
              <h2 className="panel-title">Add Learning Task</h2>
            </div>
            <div className="form-grid" style={{ marginTop: 12 }}>
              <div className="field form-grid-full">
                <input className="field-input" placeholder="e.g. Complete FastAPI Auth Lesson" value={title} onChange={(e) => setTitle(e.target.value)} required />
              </div>
              <div className="field">
                <input type="date" className="field-input" value={dateStr} onChange={(e) => setDateStr(e.target.value)} required />
              </div>
              <div className="field">
                <select className="field-select" value={taskType} onChange={(e) => setTaskType(e.target.value)}>
                  <option value="study">Study</option>
                  <option value="lesson">Lesson</option>
                  <option value="quiz">Quiz</option>
                  <option value="project">Project</option>
                  <option value="milestone">Milestone</option>
                </select>
              </div>
              <div className="field">
                <input type="number" min={5} max={480} className="field-input" value={minutes} onChange={(e) => setMinutes(Number(e.target.value))} />
              </div>
              <button type="submit" className="btn btn-primary">
                <Plus size={14} />
                <span>Add Task</span>
              </button>
            </div>
          </form>
        </div>
      )}

      <div className="panel" style={{ marginTop: 20 }}>
        <div className="panel-header">
          <h2 className="panel-title">Scheduled Tasks</h2>
          <span className="badge badge-navy">{data?.tasks?.length ?? 0}</span>
        </div>
        {(data?.tasks ?? []).length === 0 ? (
          <div className="empty-state" style={{ marginTop: 14 }}>No learning tasks scheduled yet.</div>
        ) : (
          <div className="module-list">
            {data.tasks.map((t: any) => (
              <div key={t.id} className="module-row">
                <label className="checkbox-row">
                  <input
                    type="checkbox"
                    checked={t.status === "completed"}
                    onChange={(e) =>
                      void updatePlannerTask(t.id, { status: e.target.checked ? "completed" : "pending" }).then(load)
                    }
                  />
                  <div>
                    <div className="module-name">
                      {t.title}{" "}
                      <span className={`badge ${t.status === "missed" ? "badge-navy" : t.status === "completed" ? "badge-teal" : ""}`}>
                        {t.status}
                      </span>
                    </div>
                    <div className="module-meta">{t.scheduled_date} · {t.task_type} · {t.estimated_minutes} min</div>
                  </div>
                </label>
                <div className="skill-controls">
                  <button
                    type="button"
                    className="btn btn-ghost"
                    style={{ padding: "5px 9px", fontSize: 12 }}
                    onClick={() =>
                      void updatePlannerTask(t.id, {
                        scheduled_date: new Date(Date.now() + 86400000).toISOString().slice(0, 10),
                        status: "pending",
                      }).then(load)
                    }
                  >
                    Reschedule +1d
                  </button>
                  <button
                    type="button"
                    className="icon-btn icon-btn-danger"
                    onClick={() => void deletePlannerTask(t.id).then(load)}
                    aria-label={`Delete ${t.title}`}
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}

export function LearningAnalyticsPage() {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    fetchLearningAnalytics().then(setData);
  }, []);

  const maxAct = Math.max(...(data?.weekly_activity ?? []).map((d: any) => d.total), 1);

  return (
    <DashboardLayout>
      <div className="page-header">
        <div>
          <div className="eyebrow">Insights</div>
          <h1 className="page-title">Learning Analytics</h1>
          <p className="page-subtitle">Real PostgreSQL metrics across courses, lessons, quizzes, projects, and skill provenance.</p>
        </div>
      </div>
      <LmsNavBar />

      {data && (
        <>
          <section className="metrics-grid">
            <div className="metric-card">
              <div className="metric-header"><span>Overall Progress</span></div>
              <div className="metric-value">{data.overall_course_progress}%</div>
              <div className="metric-caption">{data.completed_courses}/{data.enrolled_courses} courses completed</div>
            </div>
            <div className="metric-card">
              <div className="metric-header"><span>Lessons Done</span></div>
              <div className="metric-value">{data.completed_lessons}</div>
              <div className="metric-caption">Streak: {data.streak_days} day(s)</div>
            </div>
            <div className="metric-card">
              <div className="metric-header"><span>Quiz Avg Score</span></div>
              <div className="metric-value">{data.average_quiz_score}%</div>
              <div className="metric-caption">{data.quiz_attempts_count} attempt(s)</div>
            </div>
            <div className="metric-card">
              <div className="metric-header"><span>Roadmap Completion</span></div>
              <div className="metric-value">{data.roadmap_completion_percent}%</div>
              <div className="metric-caption">{data.projects_completed} project(s) submitted</div>
            </div>
          </section>

          <div className="content-grid">
            <div className="panel">
              <div className="panel-header">
                <h2 className="panel-title">7-Day Learning Activity</h2>
              </div>
              <div className="breakdown-list">
                {data.weekly_activity.map((d: any) => (
                  <div key={d.date} className="breakdown-row">
                    <div className="breakdown-meta">
                      <span>{d.label} ({d.date})</span>
                      <strong>{d.total} ({d.lessons}L / {d.quizzes}Q)</strong>
                    </div>
                    <div className="bar-track">
                      <div className="bar-fill-teal" style={{ width: `${Math.round((d.total / maxAct) * 100)}%` }} />
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="panel">
              <div className="panel-header">
                <h2 className="panel-title">Skills by Verification Source</h2>
              </div>
              <ul className="detail-list">
                {Object.entries(data.skills_by_source ?? {}).map(([src, cnt]) => (
                  <li key={src} className="detail-row">
                    <span className="detail-key">{src.replace("_", " ")}</span>
                    <span className="detail-val">{String(cnt)}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </>
      )}
    </DashboardLayout>
  );
}

export function AchievementsPage() {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    fetchAchievements().then(setData);
  }, []);

  return (
    <DashboardLayout>
      <div className="page-header">
        <div>
          <div className="eyebrow">Gamification</div>
          <h1 className="page-title">Achievements &amp; Leaderboard</h1>
          <p className="page-subtitle">Deterministic server-side XP, duplicate-safe badges, and peer standings.</p>
        </div>
        {data && <span className="badge badge-teal"><Trophy size={13} /> {data.total_xp} XP · {data.streak_days}d streak</span>}
      </div>
      <LmsNavBar />

      {data && (
        <div className="content-grid">
          <div className="panel">
            <div className="panel-header">
              <h2 className="panel-title">Achievement Badges</h2>
              <Award size={16} className="metric-icon" />
            </div>
            <div className="module-list">
              {data.achievements.map((a: any) => (
                <div key={a.id} className="module-row">
                  <div>
                    <div className="module-name">{a.title}</div>
                    <div className="module-meta">{a.description}</div>
                  </div>
                  <span className={`badge ${a.unlocked ? "badge-teal" : ""}`}>
                    {a.unlocked ? `Unlocked (+${a.xp_bonus})` : `Locked (+${a.xp_bonus})`}
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div className="panel">
            <div className="panel-header">
              <h2 className="panel-title">Leaderboard</h2>
              <Trophy size={16} className="metric-icon" />
            </div>
            <ul className="detail-list">
              {data.leaderboard.map((row: any) => (
                <li key={`${row.rank}-${row.display_name}`} className="detail-row">
                  <span className="detail-key">
                    #{row.rank} {row.display_name} {row.is_current_user ? "(You)" : ""}
                  </span>
                  <span className="detail-val">{row.total_xp} XP</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}

export function AssistantPage() {
  const [messages, setMessages] = useState<Array<{ role: "user" | "assistant"; text: string; meta?: string }>>([
    {
      role: "assistant",
      text: "Ask me to explain a concept, generate practice questions, explain quiz mistakes, or recommend your next learning activity.",
    },
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);

  const send = async (text: string) => {
    const cleaned = text.trim();
    if (!cleaned) return;
    setMessages((prev) => [...prev, { role: "user", text: cleaned }]);
    setInput("");
    setBusy(true);
    try {
      const res = await sendAssistantMessage({ message: cleaned });
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: res.reply,
          meta: res.notice || `Provider: ${res.provider}`,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: err instanceof ApiError ? err.message : "Assistant is temporarily unavailable.",
        },
      ]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="page-header">
        <div>
          <div className="eyebrow">AI Mentor</div>
          <h1 className="page-title">AI Learning Assistant</h1>
          <p className="page-subtitle">Contextual guidance grounded in your courses, missing skills, and quiz attempts.</p>
        </div>
      </div>
      <LmsNavBar />

      <div className="section-card">
        <div className="tag-list" style={{ marginBottom: 14 }}>
          {[
            "What should I learn next?",
            "Give me practice questions for my active path",
            "Explain my recent quiz mistakes",
          ].map((prompt) => (
            <button
              key={prompt}
              type="button"
              className="tag-suggestion-btn"
              onClick={() => void send(prompt)}
            >
              {prompt}
            </button>
          ))}
        </div>

        <div style={{ display: "grid", gap: 12, minHeight: 240, maxHeight: 420, overflowY: "auto", padding: 4 }}>
          {messages.map((msg, i) => (
            <div
              key={i}
              className="parsed-block"
              style={{
                backgroundColor: msg.role === "user" ? "#12233b" : "#fcfbf9",
                color: msg.role === "user" ? "#f7f5f0" : "#1b2430",
                marginLeft: msg.role === "user" ? "auto" : 0,
                maxWidth: "85%",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 4, fontSize: 11.5, opacity: 0.8 }}>
                {msg.role === "assistant" && <Bot size={13} />}
                <span>{msg.role === "user" ? "You" : "NEUROPATH Assistant"}</span>
              </div>
              <div style={{ whiteSpace: "pre-line", fontSize: 13.5, lineHeight: 1.55 }}>{msg.text}</div>
              {msg.meta && <div className="field-hint" style={{ marginTop: 6 }}>{msg.meta}</div>}
            </div>
          ))}
        </div>

        <form
          className="tag-input-row"
          style={{ marginTop: 16 }}
          onSubmit={(e) => {
            e.preventDefault();
            void send(input);
          }}
        >
          <input
            className="field-input"
            placeholder="Ask a question about your lessons, skills, or roadmap…"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={busy}
          />
          <button type="submit" className="btn btn-primary" disabled={busy || !input.trim()}>
            <Send size={15} />
            <span>{busy ? "Thinking…" : "Send"}</span>
          </button>
        </form>
      </div>
    </DashboardLayout>
  );
}
