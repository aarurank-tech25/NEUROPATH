import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  Award,
  BookOpen,
  CheckCircle2,
  ExternalLink,
  Flame,
  PlayCircle,
  Search,
  Sparkles,
  Trophy,
} from "lucide-react";
import {
  completeLesson,
  enrollCourse,
  fetchCourseDetail,
  fetchCourses,
  fetchEnrollments,
  fetchLearningDashboard,
} from "../api/learning";
import { ApiError } from "../api/client";
import { DashboardLayout } from "../components/DashboardLayout";
import { LmsNavBar } from "../components/LmsNavBar";

/* eslint-disable @typescript-eslint/no-explicit-any */

export function LearningDashboardPage() {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchLearningDashboard()
      .then(setData)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load LMS dashboard."));
  }, []);

  const m = data?.metrics;
  const snap = data?.readiness_snapshot;
  const roadmap = data?.active_roadmap;

  return (
    <DashboardLayout>
      <div className="page-header">
        <div>
          <div className="eyebrow">Learning Management System</div>
          <h1 className="page-title">Learning Dashboard</h1>
          <p className="page-subtitle">
            Turn your Phase 4 career recommendations into tracked courses, quizzes, projects, and verified progress.
          </p>
        </div>
        <Link to="/learning/courses" className="btn btn-primary">
          <BookOpen size={15} />
          <span>Browse Courses</span>
        </Link>
      </div>

      <LmsNavBar />

      {error && (
        <div className="alert alert-error" style={{ marginTop: 18 }}>
          <AlertCircle size={16} />
          <span>{error}</span>
        </div>
      )}

      {!data ? (
        <div className="section-card" style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <div className="spinner" />
          <span>Loading live learning metrics…</span>
        </div>
      ) : (
        <>
          <section className="metrics-grid">
            <div className="metric-card">
              <div className="metric-header">
                <span>Total XP</span>
                <Trophy size={15} className="metric-icon" />
              </div>
              <div className="metric-value">{m.total_xp}</div>
              <div className="metric-caption">{m.achievements_unlocked} badge(s) unlocked</div>
            </div>
            <div className="metric-card">
              <div className="metric-header">
                <span>Learning Streak</span>
                <Flame size={15} className="metric-icon" />
              </div>
              <div className="metric-value">{m.streak_days}d</div>
              <div className="metric-caption">Consecutive active days</div>
            </div>
            <div className="metric-card">
              <div className="metric-header">
                <span>Courses Enrolled</span>
                <BookOpen size={15} className="metric-icon" />
              </div>
              <div className="metric-value">{m.enrolled_courses}</div>
              <div className="metric-caption">{m.completed_courses} completed · {m.completed_lessons} lessons</div>
            </div>
            <div className="metric-card">
              <div className="metric-header">
                <span>Quizzes &amp; Projects</span>
                <Award size={15} className="metric-icon" />
              </div>
              <div className="metric-value">{m.passed_quizzes + m.submitted_projects}</div>
              <div className="metric-caption">{m.passed_quizzes} quizzes · {m.submitted_projects} projects</div>
            </div>
          </section>

          <section className="content-grid">
            <div className="panel">
              <div className="panel-header">
                <h2 className="panel-title">Career Readiness Snapshot</h2>
                {snap && <span className="badge badge-teal">{snap.current_readiness}</span>}
              </div>
              {snap ? (
                <div style={{ marginTop: 14 }}>
                  <div className="breakdown-meta">
                    <span><strong>{snap.career_title}</strong></span>
                    <strong>
                      {snap.current_score.toFixed(1)}%{" "}
                      {snap.delta !== 0 && (
                        <span style={{ color: snap.delta > 0 ? "#246354" : "#962b2b" }}>
                          ({snap.delta > 0 ? `+${snap.delta}` : snap.delta})
                        </span>
                      )}
                    </strong>
                  </div>
                  <div className="bar-track" style={{ marginTop: 8 }}>
                    <div className="bar-fill-teal" style={{ width: `${snap.current_score}%` }} />
                  </div>
                  <div className="field-hint" style={{ marginTop: 10 }}>
                    Phase 4 baseline: {snap.baseline_score.toFixed(1)}% ({snap.baseline_readiness})
                  </div>
                  {snap.missing_skills.length > 0 && (
                    <div className="tag-list" style={{ marginTop: 12 }}>
                      {snap.missing_skills.map((s: string) => (
                        <span key={s} className="skill-chip-missing">{s}</span>
                      ))}
                    </div>
                  )}
                </div>
              ) : (
                <div className="empty-state" style={{ marginTop: 14 }}>
                  Generate recommendations in Phase 4 to track career readiness here.
                </div>
              )}
            </div>

            <div className="panel">
              <div className="panel-header">
                <h2 className="panel-title">Active Roadmap</h2>
                <Link to="/learning/roadmaps" className="btn btn-ghost" style={{ padding: "4px 10px", fontSize: 12.5 }}>
                  <span>Open</span>
                  <ArrowRight size={13} />
                </Link>
              </div>
              {roadmap ? (
                <div style={{ marginTop: 14 }}>
                  <div style={{ fontWeight: 600, color: "#12233b" }}>{roadmap.title}</div>
                  <p className="field-hint" style={{ marginTop: 4 }}>{roadmap.summary}</p>
                  <div className="progress-meta" style={{ marginTop: 12 }}>
                    <span>Milestone completion</span>
                    <strong>{roadmap.progress_percent.toFixed(0)}%</strong>
                  </div>
                  <div className="progress-track">
                    <div className="progress-fill" style={{ width: `${roadmap.progress_percent}%` }} />
                  </div>
                </div>
              ) : (
                <div className="empty-state" style={{ marginTop: 14 }}>
                  No active roadmap yet.{" "}
                  <Link to="/learning/roadmaps" style={{ color: "#2a7478", fontWeight: 600 }}>
                    Generate one from your Phase 4 target career.
                  </Link>
                </div>
              )}
            </div>
          </section>

          <div className="panel" style={{ marginTop: 20 }}>
            <div className="panel-header">
              <h2 className="panel-title">Recent Learning Activity</h2>
              <Link to="/learning/my-learning" className="btn btn-ghost" style={{ padding: "4px 10px", fontSize: 12.5 }}>
                <span>View all</span>
                <ArrowRight size={13} />
              </Link>
            </div>
            {data.recent_enrollments.length > 0 ? (
              <div className="module-list">
                {data.recent_enrollments.map((enr: any) => (
                  <div key={enr.id} className="module-row">
                    <div>
                      <div className="module-name">{enr.course_title}</div>
                      <div className="module-meta">
                        {enr.category} · {enr.difficulty} · {Math.round(enr.progress_percent)}% complete
                      </div>
                    </div>
                    <Link
                      to={`/learning/courses/${enr.course_id}`}
                      className="btn btn-secondary"
                      style={{ padding: "7px 12px" }}
                    >
                      <PlayCircle size={14} />
                      <span>Continue</span>
                    </Link>
                  </div>
                ))}
              </div>
            ) : (
              <div className="empty-state" style={{ marginTop: 14 }}>
                No enrollments yet. Open the Course Catalog to start learning.
              </div>
            )}
          </div>
        </>
      )}
    </DashboardLayout>
  );
}

export function CourseCatalogPage() {
  const navigate = useNavigate();
  const [data, setData] = useState<any>(null);
  const [q, setQ] = useState("");
  const [category, setCategory] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    const res = await fetchCourses({ q, category, difficulty });
    setData(res);
  }, [q, category, difficulty]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleEnroll = async (courseId: string) => {
    setNotice(null);
    try {
      await enrollCourse(courseId);
      setNotice("Enrolled successfully.");
      await load();
    } catch (err) {
      setNotice(err instanceof ApiError ? err.message : "Enrollment failed.");
    }
  };

  return (
    <DashboardLayout>
      <div className="page-header">
        <div>
          <div className="eyebrow">LMS Catalog</div>
          <h1 className="page-title">Course Catalog</h1>
          <p className="page-subtitle">Structured NEUROPATH courses with code examples, exercises, and skill verification.</p>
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
          <div style={{ position: "relative", flex: "1 1 220px" }}>
            <input
              className="field-input"
              placeholder="Search courses…"
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
          </div>
          <select className="field-select" style={{ width: 200 }} value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">All categories</option>
            {(data?.categories ?? []).map((c: string) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
          <select className="field-select" style={{ width: 170 }} value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
            <option value="">All levels</option>
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
          </select>
          <button type="button" className="btn btn-secondary" onClick={() => void load()}>
            <Search size={14} />
            <span>Filter</span>
          </button>
        </div>
      </div>

      <div className="compare-grid" style={{ marginTop: 20 }}>
        {(data?.items ?? []).map((course: any) => (
          <article key={course.id} className="rec-card">
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
              <span className="badge badge-navy">{course.category}</span>
              <span className="badge badge-teal">{course.difficulty}</span>
              <span className="badge">{course.estimated_hours}h · {course.lesson_count} lesson(s)</span>
            </div>
            <h3 className="section-title" style={{ marginTop: 10 }}>{course.title}</h3>
            <p className="section-desc">{course.description}</p>
            <div className="tag-list" style={{ marginTop: 12 }}>
              {(course.skill_tags ?? []).map((t: string) => (
                <span key={t} className="tag-chip">{t}</span>
              ))}
            </div>
            <div className="form-actions" style={{ marginTop: 16 }}>
              <button
                type="button"
                className="btn btn-ghost"
                onClick={() => navigate(`/learning/courses/${course.id}`)}
              >
                <span>View Details</span>
                <ArrowRight size={14} />
              </button>
              {course.is_enrolled ? (
                <button
                  type="button"
                  className="btn btn-teal"
                  onClick={() => navigate(`/learning/courses/${course.id}`)}
                >
                  <span>Continue ({Math.round(course.progress_percent)}%)</span>
                </button>
              ) : (
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => void handleEnroll(course.id)}
                >
                  <span>Enroll</span>
                </button>
              )}
            </div>
          </article>
        ))}
      </div>
    </DashboardLayout>
  );
}

export function MyLearningPage() {
  const [items, setItems] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchEnrollments()
      .then(setItems)
      .finally(() => setLoading(false));
  }, []);

  return (
    <DashboardLayout>
      <div className="page-header">
        <div>
          <div className="eyebrow">Enrollments</div>
          <h1 className="page-title">My Learning</h1>
          <p className="page-subtitle">Resume enrolled courses from your last completed lesson.</p>
        </div>
        <Link to="/learning/courses" className="btn btn-secondary">Browse Catalog</Link>
      </div>
      <LmsNavBar />

      {loading ? (
        <div className="section-card" style={{ display: "flex", gap: 12, alignItems: "center" }}>
          <div className="spinner" />
          <span>Loading enrollments…</span>
        </div>
      ) : items.length === 0 ? (
        <div className="section-card">
          <div className="empty-state">
            You are not enrolled in any courses yet. Visit the Course Catalog to begin.
          </div>
        </div>
      ) : (
        <div style={{ marginTop: 20, display: "grid", gap: 14 }}>
          {items.map((enr) => (
            <div key={enr.id} className="rec-card">
              <div className="rec-card-top">
                <div>
                  <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                    <span className="badge badge-navy">{enr.category}</span>
                    <span className="badge badge-teal">{enr.status}</span>
                  </div>
                  <h3 className="section-title" style={{ marginTop: 8 }}>{enr.course_title}</h3>
                  <div className="field-hint" style={{ marginTop: 4 }}>
                    {enr.difficulty} · {enr.lesson_count} lesson(s) · ~{enr.estimated_hours}h
                  </div>
                </div>
                <Link to={`/learning/courses/${enr.course_id}`} className="btn btn-primary">
                  <PlayCircle size={15} />
                  <span>{enr.status === "completed" ? "Review" : "Resume"}</span>
                </Link>
              </div>
              <div className="progress-meta" style={{ marginTop: 14 }}>
                <span>Progress</span>
                <strong>{Math.round(enr.progress_percent)}%</strong>
              </div>
              <div className="progress-track">
                <div className="progress-fill" style={{ width: `${enr.progress_percent}%` }} />
              </div>
            </div>
          ))}
        </div>
      )}
    </DashboardLayout>
  );
}

export function CoursePlayerPage() {
  const { courseId } = useParams<{ courseId: string }>();
  const [course, setCourse] = useState<any>(null);
  const [activeLessonId, setActiveLessonId] = useState<string | null>(null);
  const [notice, setNotice] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    if (!courseId) return;
    const detail = await fetchCourseDetail(courseId);
    setCourse(detail);
    const allLessons = (detail.modules ?? []).flatMap((m: any) => m.lessons ?? []);
    if (allLessons.length > 0 && !activeLessonId) {
      const nextUnfinished = allLessons.find((l: any) => !l.is_completed);
      setActiveLessonId(nextUnfinished?.id ?? allLessons[0].id);
    }
  }, [courseId, activeLessonId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleEnroll = async () => {
    if (!courseId) return;
    setBusy(true);
    try {
      await enrollCourse(courseId);
      setNotice({ type: "success", text: "Enrolled in course." });
      await load();
    } catch (err) {
      setNotice({ type: "error", text: err instanceof ApiError ? err.message : "Could not enroll." });
    } finally {
      setBusy(false);
    }
  };

  const handleComplete = async (lessonId: string) => {
    setBusy(true);
    setNotice(null);
    try {
      const res = await completeLesson(lessonId);
      const extras = [
        res.xp_awarded > 0 ? `+${res.xp_awarded} XP` : null,
        res.new_achievements?.length ? `Badge unlocked: ${res.new_achievements.join(", ")}` : null,
      ].filter(Boolean);
      setNotice({
        type: "success",
        text: `Lesson marked complete.${extras.length ? ` (${extras.join(" · ")})` : ""}`,
      });
      await load();
    } catch (err) {
      setNotice({ type: "error", text: err instanceof ApiError ? err.message : "Could not mark lesson complete." });
    } finally {
      setBusy(false);
    }
  };

  const allLessons: any[] = (course?.modules ?? []).flatMap((m: any) => m.lessons ?? []);
  const activeLesson = allLessons.find((l) => l.id === activeLessonId) ?? allLessons[0];

  return (
    <DashboardLayout>
      <div className="page-header">
        <div>
          <div className="eyebrow">Course Details &amp; Lesson Player</div>
          <h1 className="page-title">{course?.title ?? "Loading course…"}</h1>
          {course && (
            <p className="page-subtitle">
              {course.category} · {course.difficulty} · {course.estimated_hours}h
              {course.enrollment ? ` · ${Math.round(course.enrollment.progress_percent)}% complete` : ""}
            </p>
          )}
        </div>
        <div className="form-actions-group">
          <Link to="/learning/courses" className="btn btn-secondary">
            <ArrowLeft size={14} />
            <span>Catalog</span>
          </Link>
          {course && !course.enrollment && (
            <button type="button" className="btn btn-primary" disabled={busy} onClick={() => void handleEnroll()}>
              Enroll Now
            </button>
          )}
        </div>
      </div>

      <LmsNavBar />

      {notice && (
        <div className={`alert ${notice.type === "success" ? "alert-success" : "alert-error"}`} style={{ marginTop: 16 }}>
          {notice.type === "success" ? <CheckCircle2 size={16} /> : <AlertCircle size={16} />}
          <span>{notice.text}</span>
        </div>
      )}

      {!course ? (
        <div className="section-card" style={{ display: "flex", gap: 12, alignItems: "center" }}>
          <div className="spinner" />
          <span>Loading course modules…</span>
        </div>
      ) : (
        <div className="resume-workspace-grid">
          <div className="panel">
            <div className="panel-header">
              <h2 className="panel-title">Modules &amp; Lessons</h2>
              <span className="badge badge-teal">{allLessons.length}</span>
            </div>
            {(course.modules ?? []).map((mod: any) => (
              <div key={mod.id} style={{ marginTop: 14 }}>
                <div className="eyebrow" style={{ marginBottom: 6 }}>
                  Module {mod.module_order}: {mod.title}
                </div>
                <div className="history-list" style={{ marginTop: 0 }}>
                  {(mod.lessons ?? []).map((l: any) => (
                    <div
                      key={l.id}
                      className={`history-item ${activeLesson?.id === l.id ? "active" : ""}`}
                      onClick={() => setActiveLessonId(l.id)}
                    >
                      <div className="history-item-top">
                        <span className="history-item-title">{l.title}</span>
                        {l.is_completed && <CheckCircle2 size={15} color="#2a7478" />}
                      </div>
                      <div className="history-item-meta">
                        <span>{l.estimated_minutes} min</span>
                        <span>·</span>
                        <span>+{l.xp_reward} XP</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}

            {(course.quizzes ?? []).length > 0 && (
              <div style={{ marginTop: 18, paddingTop: 14, borderTop: "1px solid #efece4" }}>
                <div className="eyebrow" style={{ marginBottom: 8 }}>Linked Assessment</div>
                {course.quizzes.map((q: any) => (
                  <Link key={q.id} to="/learning/quizzes" className="btn btn-secondary btn-block">
                    <Sparkles size={14} />
                    <span>{q.title}</span>
                  </Link>
                ))}
              </div>
            )}
          </div>

          <div className="section-card" style={{ marginTop: 0 }}>
            {activeLesson ? (
              <>
                <div className="section-header">
                  <div>
                    <div className="eyebrow">
                      {activeLesson.skill_name ? `Skill: ${activeLesson.skill_name}` : "Lesson"} · {activeLesson.estimated_minutes} min
                    </div>
                    <h2 className="section-title" style={{ marginTop: 6 }}>{activeLesson.title}</h2>
                  </div>
                  <button
                    type="button"
                    className={activeLesson.is_completed ? "btn btn-secondary" : "btn btn-teal"}
                    disabled={busy}
                    onClick={() => void handleComplete(activeLesson.id)}
                  >
                    <CheckCircle2 size={15} />
                    <span>{activeLesson.is_completed ? "Completed" : `Mark Complete (+${activeLesson.xp_reward} XP)`}</span>
                  </button>
                </div>

                <p style={{ lineHeight: 1.7, color: "#1b2430", whiteSpace: "pre-line" }}>
                  {activeLesson.content_markdown}
                </p>

                {activeLesson.code_example && (
                  <div style={{ marginTop: 18 }}>
                    <div className="field-label" style={{ marginBottom: 6 }}>Code Example</div>
                    <pre className="raw-text-box" style={{ maxHeight: 320, backgroundColor: "#12233b", color: "#f7f5f0" }}>
                      {activeLesson.code_example}
                    </pre>
                  </div>
                )}

                {activeLesson.practical_exercise && (
                  <div className="parsed-block" style={{ marginTop: 18, borderColor: "#bfd7d8", backgroundColor: "#f6fafa" }}>
                    <div className="parsed-block-title">Practical Exercise</div>
                    <div className="parsed-block-desc">{activeLesson.practical_exercise}</div>
                  </div>
                )}

                {(activeLesson.reference_links ?? []).length > 0 && (
                  <div style={{ marginTop: 18 }}>
                    <div className="field-label" style={{ marginBottom: 8 }}>Official Reference Materials</div>
                    <div className="tag-list">
                      {activeLesson.reference_links.map((ref: any) => (
                        <a
                          key={ref.url}
                          href={ref.url}
                          target="_blank"
                          rel="noreferrer"
                          className="badge badge-teal"
                        >
                          <span>{ref.label}</span>
                          <ExternalLink size={12} />
                        </a>
                      ))}
                    </div>
                  </div>
                )}
              </>
            ) : (
              <div className="empty-state">Select a lesson from the left to begin.</div>
            )}
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}
