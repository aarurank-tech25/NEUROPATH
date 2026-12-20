import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  Bot,
  Briefcase,
  Building2,
  Calendar,
  CheckCircle2,
  ClipboardList,
  Code2,
  FileSearch,
  MessageSquare,
  Plus,
  Send,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { fetchResumes } from "../api/resumes";
import {
  answerMockQuestion,
  createApplication,
  deleteApplication,
  fetchApplications,
  fetchAtsHistory,
  fetchCompanies,
  fetchJobs,
  fetchMockInterviews,
  fetchPlacementDashboard,
  fetchScheduledInterviews,
  fetchTechAssessments,
  runAtsAnalysis,
  scheduleInterview,
  sendPlacementCoach,
  startMockInterview,
  submitTechAssessment,
  updateApplication,
} from "../api/placement";
import { ApiError } from "../api/client";
import { DashboardLayout } from "../components/DashboardLayout";

/* eslint-disable @typescript-eslint/no-explicit-any */

type TabKey =
  | "readiness"
  | "jobs"
  | "ats"
  | "interviews"
  | "assessments"
  | "companies"
  | "applications"
  | "schedule"
  | "coach";

const APP_STAGES = [
  "interested",
  "applied",
  "assessment",
  "interview",
  "shortlisted",
  "selected",
  "rejected",
  "withdrawn",
];

export function PlacementPage() {
  const [tab, setTab] = useState<TabKey>("readiness");
  const [notice, setNotice] = useState<{ type: "success" | "error"; text: string } | null>(null);

  const [dash, setDash] = useState<any>(null);
  const [jobs, setJobs] = useState<any[]>([]);
  const [jobQ, setJobQ] = useState("");
  const [jobLoc, setJobLoc] = useState("");
  const [jobType, setJobType] = useState("");

  const [companies, setCompanies] = useState<any[]>([]);
  const [resumes, setResumes] = useState<any[]>([]);
  const [atsHistory, setAtsHistory] = useState<any[]>([]);
  const [atsResumeId, setAtsResumeId] = useState("");
  const [atsTitle, setAtsTitle] = useState("");
  const [atsJd, setAtsJd] = useState("");
  const [atsResult, setAtsResult] = useState<any>(null);

  const [applications, setApplications] = useState<any[]>([]);
  const [appCompany, setAppCompany] = useState("");
  const [appRole, setAppRole] = useState("");

  const [schedules, setSchedules] = useState<any[]>([]);
  const [schedCompany, setSchedCompany] = useState("");
  const [schedRole, setSchedRole] = useState("");
  const [schedRound, setSchedRound] = useState("Technical Round 1");
  const [schedDate, setSchedDate] = useState("2026-12-28T10:00");

  const [mockSessions, setMockSessions] = useState<any[]>([]);
  const [activeMock, setActiveMock] = useState<any>(null);
  const [mockMode, setMockMode] = useState("technical");
  const [mockRole, setMockRole] = useState("Backend Engineer");
  const [mockAnswers, setMockAnswers] = useState<Record<string, string>>({});

  const [assessments, setAssessments] = useState<any[]>([]);
  const [activeTest, setActiveTest] = useState<any>(null);
  const [testAnswers, setTestAnswers] = useState<Record<string, string>>({});
  const [testResult, setTestResult] = useState<any>(null);

  const [coachMsgs, setCoachMsgs] = useState<Array<{ role: "user" | "assistant"; text: string }>>([
    {
      role: "assistant",
      text: "Ask me about placement readiness, suitable roles, interview preparation, or next steps.",
    },
  ]);
  const [coachInput, setCoachInput] = useState("");

  const flash = (type: "success" | "error", text: string) => {
    setNotice({ type, text });
    if (type === "success") window.setTimeout(() => setNotice(null), 4000);
  };

  const loadCore = useCallback(async () => {
    try {
      const [d, j, c, r, ats, apps, sched, mocks, tests] = await Promise.all([
        fetchPlacementDashboard(),
        fetchJobs({ q: jobQ, location: jobLoc, listing_type: jobType }),
        fetchCompanies(),
        fetchResumes(),
        fetchAtsHistory(),
        fetchApplications(),
        fetchScheduledInterviews(),
        fetchMockInterviews(),
        fetchTechAssessments(),
      ]);
      setDash(d);
      setJobs(j);
      setCompanies(c);
      setResumes(r);
      if (r.length > 0 && !atsResumeId) setAtsResumeId(r[0].id);
      setAtsHistory(ats);
      setApplications(apps);
      setSchedules(sched);
      setMockSessions(mocks);
      setAssessments(tests);
    } catch (err) {
      flash("error", err instanceof ApiError ? err.message : "Failed to load placement data. Please refresh.");
    }
  }, [jobQ, jobLoc, jobType, atsResumeId]);

  useEffect(() => {
    void loadCore();
  }, [loadCore]);

  const handleTrackJob = async (job: any) => {
    try {
      await createApplication({
        job_id: job.id,
        company_name: job.company_name,
        role_title: job.title,
        stage: "interested",
      });
      flash("success", `Saved ${job.title} to your Application Tracker.`);
      setApplications(await fetchApplications());
    } catch (err) {
      flash("error", err instanceof ApiError ? err.message : "Could not track job.");
    }
  };

  const handleRunAts = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!atsResumeId || !atsTitle.trim() || atsJd.trim().length < 20) {
      flash("error", "Select a resume, enter a job title, and paste at least 20 characters of JD.");
      return;
    }
    try {
      const res = await runAtsAnalysis({ resume_id: atsResumeId, job_title: atsTitle, job_description: atsJd });
      setAtsResult(res);
      setAtsHistory(await fetchAtsHistory());
      flash("success", "ATS resume-to-JD analysis completed.");
    } catch (err) {
      flash("error", err instanceof ApiError ? err.message : "ATS analysis failed.");
    }
  };

  const handleStartMock = async () => {
    try {
      const s = await startMockInterview({ mode: mockMode, target_role: mockRole, duration_minutes: 20 });
      setActiveMock(s);
      setMockAnswers({});
      setMockSessions(await fetchMockInterviews());
      flash("success", "Mock interview started.");
    } catch (err) {
      flash("error", err instanceof ApiError ? err.message : "Could not start interview.");
    }
  };

  const handleSubmitMockAnswer = async (questionId: string) => {
    if (!activeMock) return;
    const text = (mockAnswers[questionId] ?? "").trim();
    if (text.length < 5) {
      flash("error", "Enter at least 5 characters for your answer.");
      return;
    }
    try {
      await answerMockQuestion(activeMock.id, questionId, text);
      const updatedList = await fetchMockInterviews();
      setMockSessions(updatedList);
      setActiveMock(updatedList.find((x: any) => x.id === activeMock.id) ?? activeMock);
      flash("success", "Answer evaluated.");
    } catch (err) {
      flash("error", err instanceof ApiError ? err.message : "Could not evaluate answer.");
    }
  };

  const handleCoachSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!coachInput.trim()) return;
    const msg = coachInput.trim();
    setCoachMsgs((prev) => [...prev, { role: "user", text: msg }]);
    setCoachInput("");
    try {
      const res = await sendPlacementCoach(msg);
      setCoachMsgs((prev) => [...prev, { role: "assistant", text: res.reply }]);
    } catch (err) {
      setCoachMsgs((prev) => [
        ...prev,
        { role: "assistant", text: err instanceof ApiError ? err.message : "Coach unavailable." },
      ]);
    }
  };

  const tabs: Array<{ key: TabKey; label: string; icon: any }> = [
    { key: "readiness", label: "Readiness", icon: ShieldCheck },
    { key: "jobs", label: "Jobs", icon: Briefcase },
    { key: "ats", label: "ATS Optimizer", icon: FileSearch },
    { key: "interviews", label: "Mock Interview", icon: MessageSquare },
    { key: "assessments", label: "Tech Tests", icon: Code2 },
    { key: "companies", label: "Companies", icon: Building2 },
    { key: "applications", label: "Applications", icon: ClipboardList },
    { key: "schedule", label: "Scheduler", icon: Calendar },
    { key: "coach", label: "AI Coach", icon: Bot },
  ];

  const r = dash?.readiness;

  return (
    <DashboardLayout>
      <div className="page-header">
        <div>
          <div className="eyebrow">Phase 6 · Placement Ecosystem</div>
          <h1 className="page-title">Placement &amp; Career Launch</h1>
          <p className="page-subtitle">
            Job matching, ATS optimization, mock interviews, technical tests, company prep, application tracking, and readiness analytics.
          </p>
        </div>
        {r && (
          <span className="badge badge-teal">
            Readiness: {r.overall_readiness_score}% ({r.readiness_tier})
          </span>
        )}
      </div>

      <div className="tab-bar" role="tablist" aria-label="Placement Ecosystem">
        {tabs.map(({ key, label, icon: Icon }) => (
          <button
            key={key}
            type="button"
            role="tab"
            aria-selected={tab === key}
            className={`tab-btn ${tab === key ? "active" : ""}`}
            onClick={() => setTab(key)}
          >
            <Icon size={14} />
            <span>{label}</span>
          </button>
        ))}
      </div>

      {notice && (
        <div className={`alert ${notice.type === "success" ? "alert-success" : "alert-error"}`} style={{ marginTop: 16 }}>
          {notice.type === "success" ? <CheckCircle2 size={16} /> : <AlertCircle size={16} />}
          <span>{notice.text}</span>
        </div>
      )}

      {tab === "readiness" && r && (
        <div style={{ marginTop: 20, display: "grid", gap: 20 }}>
          <section className="metrics-grid">
            <div className="metric-card">
              <div className="metric-header"><span>Overall Readiness</span></div>
              <div className="metric-value">{r.overall_readiness_score}%</div>
              <div className="metric-caption">{r.readiness_tier}</div>
            </div>
            <div className="metric-card">
              <div className="metric-header"><span>Applications Tracked</span></div>
              <div className="metric-value">{dash.applications_total}</div>
              <div className="metric-caption">Across 8 stages</div>
            </div>
            <div className="metric-card">
              <div className="metric-header"><span>Upcoming Interviews</span></div>
              <div className="metric-value">{dash.upcoming_interviews.length}</div>
              <div className="metric-caption">Scheduled rounds</div>
            </div>
            <div className="metric-card">
              <div className="metric-header"><span>Sample Jobs Indexed</span></div>
              <div className="metric-value">{jobs.length}</div>
              <div className="metric-caption">Demo listings labeled clearly</div>
            </div>
          </section>

          <div className="panel">
            <div className="panel-header">
              <h2 className="panel-title">Placement Readiness Breakdown</h2>
              <span className="badge badge-navy">Explainable Weights</span>
            </div>
            <div className="breakdown-list">
              {Object.values(r.factors).map((f: any) => (
                <div key={f.label} className="breakdown-row">
                  <div className="breakdown-meta">
                    <span>{f.label} ({f.weight}%)</span>
                    <strong>{f.score}%</strong>
                  </div>
                  <div className="bar-track">
                    <div className="bar-fill-teal" style={{ width: `${f.score}%` }} />
                  </div>
                </div>
              ))}
            </div>
            <p className="field-hint" style={{ marginTop: 12 }}>{r.disclaimer}</p>
          </div>
        </div>
      )}

      {tab === "jobs" && (
        <div style={{ marginTop: 20, display: "grid", gap: 16 }}>
          <div className="panel">
            <div className="tag-input-row" style={{ flexWrap: "wrap" }}>
              <input className="field-input" style={{ flex: "1 1 200px" }} placeholder="Search role or company…" value={jobQ} onChange={(e) => setJobQ(e.target.value)} />
              <input className="field-input" style={{ width: 170 }} placeholder="Location…" value={jobLoc} onChange={(e) => setJobLoc(e.target.value)} />
              <select className="field-select" style={{ width: 160 }} value={jobType} onChange={(e) => setJobType(e.target.value)}>
                <option value="">All types</option>
                <option value="internship">Internship</option>
                <option value="full_time">Full-time</option>
              </select>
            </div>
          </div>

          {jobs.map((job) => (
            <article key={job.id} className="rec-card">
              <div className="rec-card-top">
                <div>
                  <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                    <span className="badge badge-navy">{job.listing_type}</span>
                    <span className="badge">{job.location} · {job.work_mode}</span>
                    <span className="badge badge-teal">{job.source_label}</span>
                  </div>
                  <h3 className="section-title" style={{ marginTop: 8 }}>{job.title}</h3>
                  <div className="field-hint">{job.company_name} · {job.experience_level} · Deadline: {job.application_deadline ?? "Open"}</div>
                  <p className="section-desc" style={{ marginTop: 6 }}>{job.description}</p>
                </div>
                <div className="rec-score-pill">
                  <div className="rec-score-big">{job.match.compatibility_score}%</div>
                  <div className="rec-score-sub">Match Score</div>
                  <button type="button" className="btn btn-primary" style={{ marginTop: 10, padding: "7px 12px" }} onClick={() => void handleTrackJob(job)}>
                    Track Job
                  </button>
                </div>
              </div>
              <div className="tag-list" style={{ marginTop: 12 }}>
                {job.match.matching_skills.map((s: string) => <span key={s} className="tag-chip">{s}</span>)}
                {job.match.missing_skills.map((s: string) => <span key={s} className="skill-chip-missing">{s} (missing)</span>)}
              </div>
            </article>
          ))}
        </div>
      )}

      {tab === "ats" && (
        <div className="content-grid" style={{ marginTop: 20 }}>
          <form className="panel" onSubmit={handleRunAts}>
            <div className="panel-header"><h2 className="panel-title">ATS Resume-to-JD Optimizer</h2></div>
            <div style={{ display: "grid", gap: 12, marginTop: 14 }}>
              <select className="field-select" value={atsResumeId} onChange={(e) => setAtsResumeId(e.target.value)} required>
                <option value="">Select analyzed resume…</option>
                {resumes.map((rm) => <option key={rm.id} value={rm.id}>{rm.title}</option>)}
              </select>
              <input className="field-input" placeholder="Target Job Title" value={atsTitle} onChange={(e) => setAtsTitle(e.target.value)} required />
              <textarea className="field-textarea" style={{ minHeight: 140 }} placeholder="Paste the job description here…" value={atsJd} onChange={(e) => setAtsJd(e.target.value)} required />
              <button type="submit" className="btn btn-primary">Analyze Keyword Coverage</button>
            </div>
          </form>

          <div className="panel">
            <div className="panel-header"><h2 className="panel-title">Latest ATS Result</h2></div>
            {atsResult ? (
              <div style={{ marginTop: 14, display: "grid", gap: 12 }}>
                <div className="breakdown-meta">
                  <span><strong>{atsResult.job_title}</strong></span>
                  <strong>{atsResult.compatibility_score}% compatibility ({atsResult.keyword_coverage_percent}% keywords)</strong>
                </div>
                <div>
                  <div className="field-label">Matched Keywords</div>
                  <div className="tag-list" style={{ marginTop: 6 }}>
                    {atsResult.matched_keywords.map((k: string) => <span key={k} className="tag-chip">{k}</span>)}
                  </div>
                </div>
                <div>
                  <div className="field-label">Missing Keywords</div>
                  <div className="tag-list" style={{ marginTop: 6 }}>
                    {atsResult.missing_keywords.map((k: string) => <span key={k} className="skill-chip-missing">{k}</span>)}
                  </div>
                </div>
                {atsResult.suggestions.map((s: any, idx: number) => (
                  <div key={idx} className="rec-item">
                    <span className={`prio-pill prio-${s.priority}`}>{s.priority}</span>
                    <span><strong>{s.area}:</strong> {s.message}</span>
                  </div>
                ))}
              </div>
            ) : (
              <div className="empty-state" style={{ marginTop: 14 }}>
                {atsHistory.length > 0 ? `${atsHistory.length} past ATS analysis record(s) saved. Run a new check on the left.` : "Submit a resume and job description on the left to inspect truthful keyword coverage."}
              </div>
            )}
          </div>
        </div>
      )}

      {tab === "interviews" && (
        <div className="resume-workspace-grid">
          <div className="panel">
            <div className="panel-header"><h2 className="panel-title">Start Mock Interview</h2></div>
            <div style={{ display: "grid", gap: 10, marginTop: 14 }}>
              <select className="field-select" value={mockMode} onChange={(e) => setMockMode(e.target.value)}>
                <option value="technical">Technical Interview</option>
                <option value="hr">HR Interview</option>
                <option value="behavioral">Behavioral Interview</option>
                <option value="company">Company-Specific</option>
                <option value="role">Role-Specific</option>
              </select>
              <input className="field-input" value={mockRole} onChange={(e) => setMockRole(e.target.value)} placeholder="Target role" />
              <button type="button" className="btn btn-primary" onClick={() => void handleStartMock()}>Start Session</button>
            </div>
            <div className="history-list">
              {mockSessions.map((s) => (
                <div key={s.id} className={`history-item ${activeMock?.id === s.id ? "active" : ""}`} onClick={() => setActiveMock(s)}>
                  <div className="history-item-title">{s.target_role} ({s.mode})</div>
                  <div className="history-item-meta">
                    <span>{s.status}</span>
                    {s.overall_score !== null && <span>· {s.overall_score}%</span>}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="section-card" style={{ marginTop: 0 }}>
            {!activeMock ? (
              <div className="empty-state">Start or select a mock interview session from the left.</div>
            ) : (
              <div style={{ display: "grid", gap: 16 }}>
                <div className="section-header" style={{ marginBottom: 0 }}>
                  <div>
                    <h2 className="section-title">{activeMock.target_role} — {activeMock.mode}</h2>
                    <p className="section-desc">Status: {activeMock.status} {activeMock.overall_score !== null ? `· Overall: ${activeMock.overall_score}%` : ""}</p>
                  </div>
                </div>
                {activeMock.questions.map((q: any) => (
                  <div key={q.id} className="parsed-block">
                    <div className="parsed-block-title">Q{q.question_order}. [{q.category}] {q.prompt}</div>
                    {q.follow_up_hint && <div className="field-hint" style={{ marginTop: 4 }}>Hint: {q.follow_up_hint}</div>}
                    <textarea
                      className="field-textarea"
                      style={{ marginTop: 10 }}
                      placeholder="Type your interview answer…"
                      value={mockAnswers[q.id] ?? q.answer_text ?? ""}
                      onChange={(e) => setMockAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))}
                    />
                    <div style={{ marginTop: 8, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <button type="button" className="btn btn-teal" onClick={() => void handleSubmitMockAnswer(q.id)}>
                        Evaluate Answer
                      </button>
                      {q.score !== null && <span className="badge badge-teal">Score: {q.score}%</span>}
                    </div>
                    {q.feedback && (
                      <div className="field-hint" style={{ marginTop: 8 }}>
                        <strong>Feedback:</strong> {q.feedback.suggested_improvement} ({q.feedback.note})
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {tab === "assessments" && (
        <div className="resume-workspace-grid">
          <div className="panel">
            <div className="panel-header"><h2 className="panel-title">Technical Tests</h2></div>
            <div className="history-list">
              {assessments.map((t) => (
                <div key={t.id} className={`history-item ${activeTest?.id === t.id ? "active" : ""}`} onClick={() => { setActiveTest(t); setTestAnswers({}); setTestResult(null); }}>
                  <div className="history-item-title">{t.title}</div>
                  <div className="history-item-meta">
                    <span>{t.category}</span> · <span>{t.difficulty}</span> · <span>{t.duration_minutes}m</span>
                  </div>
                  {t.best_score !== null && <div className="field-hint">Best: {t.best_score}%</div>}
                </div>
              ))}
            </div>
          </div>
          <div className="section-card" style={{ marginTop: 0 }}>
            {!activeTest ? (
              <div className="empty-state">Select a technical assessment from the left.</div>
            ) : testResult ? (
              <div style={{ display: "grid", gap: 12 }}>
                <div className="alert alert-success">
                  <CheckCircle2 size={16} />
                  <span>Auto-graded score: <strong>{testResult.score_percent}%</strong> ({testResult.earned_points}/{testResult.total_points})</span>
                </div>
                {testResult.breakdown.map((b: any) => (
                  <div key={b.id} className="parsed-block">
                    <div className="parsed-block-title">{b.prompt}</div>
                    <div className="parsed-block-desc">{b.explanation}</div>
                  </div>
                ))}
              </div>
            ) : (
              <div style={{ display: "grid", gap: 14 }}>
                <h2 className="section-title">{activeTest.title}</h2>
                {activeTest.questions.map((q: any) => (
                  <div key={q.id} className="parsed-block">
                    <div className="parsed-block-title">{q.prompt}</div>
                    {q.type === "coding_manual" ? (
                      <textarea className="field-textarea" style={{ marginTop: 8 }} placeholder="Write your solution (saved for manual review — not executed on server)." value={testAnswers[q.id] ?? ""} onChange={(e) => setTestAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))} />
                    ) : (
                      <div style={{ display: "grid", gap: 6, marginTop: 8 }}>
                        {q.options.map((opt: string) => (
                          <button key={opt} type="button" className={`option-card ${testAnswers[q.id] === opt ? "selected" : ""}`} onClick={() => setTestAnswers((prev) => ({ ...prev, [q.id]: opt }))}>
                            <span>{opt}</span>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
                <button type="button" className="btn btn-primary" onClick={() => void submitTechAssessment(activeTest.id, testAnswers).then(async (res) => { setTestResult(res); setAssessments(await fetchTechAssessments()); })}>
                  Submit Technical Test
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {tab === "companies" && (
        <div style={{ marginTop: 20, display: "grid", gap: 16 }}>
          {companies.map((c) => (
            <div key={c.id} className="rec-card">
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                <span className="badge badge-navy">{c.industry}</span>
                <span className="badge badge-teal">Source: {c.source_type}</span>
              </div>
              <h3 className="section-title" style={{ marginTop: 8 }}>{c.name}</h3>
              <p className="section-desc">{c.description}</p>
              <div className="review-grid">
                <div className="review-box">
                  <div className="review-box-title">Interview Rounds</div>
                  {c.interview_rounds.map((r: string) => <div key={r} className="review-line">• {r}</div>)}
                </div>
                <div className="review-box">
                  <div className="review-box-title">Technical Topics</div>
                  <div className="tag-list">{c.technical_topics.map((t: string) => <span key={t} className="tag-chip">{t}</span>)}</div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === "applications" && (
        <div style={{ marginTop: 20, display: "grid", gap: 16 }}>
          <form className="panel" onSubmit={async (e) => {
            e.preventDefault();
            if (!appCompany.trim() || !appRole.trim()) return;
            await createApplication({ company_name: appCompany, role_title: appRole, stage: "applied" });
            setAppCompany("");
            setAppRole("");
            setApplications(await fetchApplications());
          }}>
            <div className="tag-input-row" style={{ flexWrap: "wrap" }}>
              <input className="field-input" style={{ flex: "1 1 180px" }} placeholder="Company name" value={appCompany} onChange={(e) => setAppCompany(e.target.value)} required />
              <input className="field-input" style={{ flex: "1 1 180px" }} placeholder="Role title" value={appRole} onChange={(e) => setAppRole(e.target.value)} required />
              <button type="submit" className="btn btn-primary"><Plus size={14} /> Add Application</button>
            </div>
          </form>

          <div className="panel">
            {applications.length === 0 ? (
              <div className="empty-state">No applications tracked yet.</div>
            ) : (
              <div className="module-list">
                {applications.map((a) => (
                  <div key={a.id} className="module-row">
                    <div>
                      <div className="module-name">{a.role_title} — {a.company_name}</div>
                      <div className="module-meta">Applied: {a.applied_date ?? "Not yet"}</div>
                    </div>
                    <div className="skill-controls">
                      <select className="field-select" style={{ width: 145, padding: "6px 8px" }} value={a.stage} onChange={async (e) => { await updateApplication(a.id, { stage: e.target.value }); setApplications(await fetchApplications()); }}>
                        {APP_STAGES.map((st) => <option key={st} value={st}>{st}</option>)}
                      </select>
                      <button type="button" className="icon-btn icon-btn-danger" onClick={async () => { await deleteApplication(a.id); setApplications(await fetchApplications()); }}>
                        <Trash2 size={14} />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {tab === "schedule" && (
        <div style={{ marginTop: 20, display: "grid", gap: 16 }}>
          <form className="panel" onSubmit={async (e) => {
            e.preventDefault();
            await scheduleInterview({ company_name: schedCompany, role_title: schedRole, round_name: schedRound, scheduled_at: new Date(schedDate).toISOString(), duration_minutes: 45 });
            setSchedCompany("");
            setSchedRole("");
            setSchedules(await fetchScheduledInterviews());
          }}>
            <div className="form-grid">
              <input className="field-input" placeholder="Company" value={schedCompany} onChange={(e) => setSchedCompany(e.target.value)} required />
              <input className="field-input" placeholder="Role" value={schedRole} onChange={(e) => setSchedRole(e.target.value)} required />
              <input className="field-input" placeholder="Round name" value={schedRound} onChange={(e) => setSchedRound(e.target.value)} required />
              <input type="datetime-local" className="field-input" value={schedDate} onChange={(e) => setSchedDate(e.target.value)} required />
            </div>
            <button type="submit" className="btn btn-primary" style={{ marginTop: 12 }}>Schedule Interview</button>
          </form>
          <div className="panel">
            {schedules.length === 0 ? (
              <div className="empty-state">No interviews scheduled yet.</div>
            ) : (
              <div className="module-list">
                {schedules.map((iv) => (
                  <div key={iv.id} className="module-row">
                    <div>
                      <div className="module-name">{iv.company_name} — {iv.round_name}</div>
                      <div className="module-meta">{iv.role_title} · {new Date(iv.scheduled_at).toLocaleString()} · {iv.status}</div>
                    </div>
                    <span className="badge badge-teal">{iv.duration_minutes} min</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {tab === "coach" && (
        <div className="section-card">
          <div style={{ display: "grid", gap: 12, minHeight: 200, maxHeight: 380, overflowY: "auto" }}>
            {coachMsgs.map((m, i) => (
              <div key={i} className="parsed-block" style={{ backgroundColor: m.role === "user" ? "#12233b" : "#fcfbf9", color: m.role === "user" ? "#f7f5f0" : "#1b2430", marginLeft: m.role === "user" ? "auto" : 0, maxWidth: "85%" }}>
                <div style={{ fontSize: 13.5, whiteSpace: "pre-line" }}>{m.text}</div>
              </div>
            ))}
          </div>
          <form className="tag-input-row" style={{ marginTop: 14 }} onSubmit={handleCoachSend}>
            <input className="field-input" placeholder="Ask your Placement Coach…" value={coachInput} onChange={(e) => setCoachInput(e.target.value)} />
            <button type="submit" className="btn btn-primary"><Send size={14} /> Send</button>
          </form>
        </div>
      )}
    </DashboardLayout>
  );
}
