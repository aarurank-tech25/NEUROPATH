import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  Check,
  CheckCircle2,
  Save,
  Send,
} from "lucide-react";
import {
  fetchAssessment,
  saveAssessmentStep,
  submitAssessment,
} from "../api/profile";
import { ApiError } from "../api/client";
import { DashboardLayout } from "../components/DashboardLayout";
import { TagInput } from "../components/TagInput";
import type { AssessmentAnswers, AssessmentResponse } from "../types/profile";

const STEPS = [
  { num: 1, title: "Academic Background", key: "background" as const },
  { num: 2, title: "Technical Foundation", key: "technical_profile" as const },
  { num: 3, title: "Strengths & Interests", key: "strengths_interests" as const },
  { num: 4, title: "Career Preferences", key: "career_preferences" as const },
  { num: 5, title: "Goals & Submit", key: "goals_readiness" as const },
];

const TECHNICAL_AREAS = [
  "Backend Development",
  "Frontend Development",
  "Full-Stack Engineering",
  "Data Science & Analytics",
  "Machine Learning / AI",
  "Cloud & DevOps",
  "Mobile Development",
  "Cybersecurity",
];

const WORK_STRENGTHS = [
  "Analytical Reasoning",
  "Systems Thinking",
  "Communication",
  "Product Intuition",
  "Attention to Detail",
  "Leadership",
  "Rapid Prototyping",
  "Research & Synthesis",
];

const DOMAIN_OPTIONS = [
  "Software Engineering",
  "Artificial Intelligence / ML",
  "Data Engineering",
  "Product Management",
  "Cloud & Infrastructure",
  "Cybersecurity",
  "FinTech",
  "HealthTech",
];

export function AssessmentPage() {
  const [assessment, setAssessment] = useState<AssessmentResponse | null>(null);
  const [activeStep, setActiveStep] = useState<number>(1);
  const [isLoading, setIsLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [syncEmptyProfile, setSyncEmptyProfile] = useState(true);

  // Step 1: Academic Background
  const [educationStage, setEducationStage] = useState("");
  const [degree, setDegree] = useState("");
  const [department, setDepartment] = useState("");
  const [graduationYear, setGraduationYear] = useState("");
  const [cgpaBand, setCgpaBand] = useState("");
  const [coursework, setCoursework] = useState<string[]>([]);

  // Step 2: Technical Foundation
  const [primaryAreas, setPrimaryAreas] = useState<string[]>([]);
  const [strongestTools, setStrongestTools] = useState<string[]>([]);
  const [codingComfort, setCodingComfort] = useState<number>(3);
  const [projectCount, setProjectCount] = useState("");
  const [handsOnSummary, setHandsOnSummary] = useState("");

  // Step 3: Strengths & Interests
  const [workStrengths, setWorkStrengths] = useState<string[]>([]);
  const [problemSolvingStyle, setProblemSolvingStyle] = useState("");
  const [collaborationMode, setCollaborationMode] = useState("");
  const [interests, setInterests] = useState<string[]>([]);

  // Step 4: Career Preferences
  const [preferredDomains, setPreferredDomains] = useState<string[]>([]);
  const [targetRoles, setTargetRoles] = useState<string[]>([]);
  const [workArrangement, setWorkArrangement] = useState("");
  const [companyPreference, setCompanyPreference] = useState("");
  const [locationPreference, setLocationPreference] = useState("");

  // Step 5: Goals & Readiness
  const [oneYearGoal, setOneYearGoal] = useState("");
  const [longTermVision, setLongTermVision] = useState("");
  const [weeklyHours, setWeeklyHours] = useState("");
  const [targetTimeline, setTargetTimeline] = useState("");
  const [biggestChallenge, setBiggestChallenge] = useState("");

  const hydrate = useCallback((res: AssessmentResponse) => {
    setAssessment(res);
    setActiveStep(res.current_step || 1);
    const a: AssessmentAnswers = res.answers ?? {};

    setEducationStage(a.background?.education_stage ?? "");
    setDegree(a.background?.degree ?? "");
    setDepartment(a.background?.department ?? "");
    setGraduationYear(a.background?.graduation_year ?? "");
    setCgpaBand(a.background?.cgpa_band ?? "");
    setCoursework(a.background?.notable_coursework ?? []);

    setPrimaryAreas(a.technical_profile?.primary_areas ?? []);
    setStrongestTools(a.technical_profile?.strongest_tools ?? []);
    setCodingComfort(a.technical_profile?.coding_comfort ?? 3);
    setProjectCount(a.technical_profile?.project_count ?? "");
    setHandsOnSummary(a.technical_profile?.hands_on_summary ?? "");

    setWorkStrengths(a.strengths_interests?.work_strengths ?? []);
    setProblemSolvingStyle(a.strengths_interests?.problem_solving_style ?? "");
    setCollaborationMode(a.strengths_interests?.collaboration_mode ?? "");
    setInterests(a.strengths_interests?.interests ?? []);

    setPreferredDomains(a.career_preferences?.preferred_domains ?? []);
    setTargetRoles(a.career_preferences?.target_roles ?? []);
    setWorkArrangement(a.career_preferences?.work_arrangement ?? "");
    setCompanyPreference(a.career_preferences?.company_preference ?? "");
    setLocationPreference(a.career_preferences?.location_preference ?? "");

    setOneYearGoal(a.goals_readiness?.one_year_goal ?? "");
    setLongTermVision(a.goals_readiness?.long_term_vision ?? "");
    setWeeklyHours(a.goals_readiness?.weekly_learning_hours ?? "");
    setTargetTimeline(a.goals_readiness?.target_timeline ?? "");
    setBiggestChallenge(a.goals_readiness?.biggest_challenge ?? "");
  }, []);

  useEffect(() => {
    const load = async () => {
      setIsLoading(true);
      setError(null);
      try {
        const res = await fetchAssessment();
        hydrate(res);
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Could not load your career assessment.");
      } finally {
        setIsLoading(false);
      }
    };
    void load();
  }, [hydrate]);

  const toggleMulti = (
    list: string[],
    setter: (next: string[]) => void,
    item: string,
  ) => {
    setter(
      list.includes(item) ? list.filter((x) => x !== item) : [...list, item],
    );
  };

  const buildStepPayload = (step: number): Record<string, unknown> => {
    switch (step) {
      case 1:
        return {
          education_stage: educationStage,
          degree,
          department,
          graduation_year: graduationYear,
          cgpa_band: cgpaBand,
          notable_coursework: coursework,
        };
      case 2:
        return {
          primary_areas: primaryAreas,
          strongest_tools: strongestTools,
          coding_comfort: codingComfort,
          project_count: projectCount,
          hands_on_summary: handsOnSummary,
        };
      case 3:
        return {
          work_strengths: workStrengths,
          problem_solving_style: problemSolvingStyle,
          collaboration_mode: collaborationMode,
          interests,
        };
      case 4:
        return {
          preferred_domains: preferredDomains,
          target_roles: targetRoles,
          work_arrangement: workArrangement,
          company_preference: companyPreference,
          location_preference: locationPreference,
        };
      case 5:
        return {
          one_year_goal: oneYearGoal,
          long_term_vision: longTermVision,
          weekly_learning_hours: weeklyHours,
          target_timeline: targetTimeline,
          biggest_challenge: biggestChallenge,
        };
      default:
        return {};
    }
  };

  const validateStep = (step: number): string | null => {
    if (step === 1) {
      if (!educationStage) return "Please select your current education stage.";
      if (!degree.trim()) return "Please enter your degree.";
      if (!department.trim()) return "Please enter your department or major.";
    }
    if (step === 2) {
      if (primaryAreas.length === 0) return "Select at least one primary technical area.";
      if (!projectCount) return "Select how many technical projects you have built.";
    }
    if (step === 3) {
      if (workStrengths.length === 0) return "Select at least one key strength.";
      if (!problemSolvingStyle) return "Select your preferred problem-solving style.";
    }
    if (step === 4) {
      if (preferredDomains.length === 0) return "Select at least one preferred career domain.";
      if (!workArrangement) return "Select your preferred work arrangement.";
    }
    if (step === 5) {
      if (!oneYearGoal.trim()) return "Please share your 1-year career goal.";
      if (!weeklyHours) return "Select how many hours per week you can dedicate to growth.";
    }
    return null;
  };

  const handleSaveStep = async (options: {
    markCompleted: boolean;
    advance: boolean;
  }) => {
    setError(null);
    setNotice(null);

    if (options.markCompleted) {
      const validationError = validateStep(activeStep);
      if (validationError) {
        setError(validationError);
        return false;
      }
    }

    const nextStep =
      options.advance && activeStep < 5 ? activeStep + 1 : activeStep;

    setSaving(true);
    try {
      const updated = await saveAssessmentStep({
        step_number: activeStep,
        data: buildStepPayload(activeStep),
        mark_completed: options.markCompleted,
        next_step: nextStep,
      });
      setAssessment(updated);
      setActiveStep(nextStep);
      setNotice(
        options.markCompleted
          ? `Step ${activeStep} saved to PostgreSQL.`
          : `Draft for Step ${activeStep} saved.`,
      );
      window.setTimeout(() => setNotice(null), 4000);
      return true;
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save this step.");
      return false;
    } finally {
      setSaving(false);
    }
  };

  const handleSubmit = async () => {
    setError(null);
    setNotice(null);
    const savedStep5 = await handleSaveStep({
      markCompleted: true,
      advance: false,
    });
    if (!savedStep5) return;

    setSubmitting(true);
    try {
      const submitted = await submitAssessment({
        sync_empty_profile_fields: syncEmptyProfile,
      });
      setAssessment(submitted);
      setNotice("Career assessment submitted and persisted in PostgreSQL.");
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Could not submit assessment. Please verify all 5 steps are saved.",
      );
    } finally {
      setSubmitting(false);
    }
  };

  const completedSteps = assessment?.completed_steps ?? [];
  const progressPercent = assessment?.progress_percent ?? 0;

  return (
    <DashboardLayout databaseConnected={!error || assessment !== null}>
      <div className="page-header">
        <div>
          <div className="eyebrow">Career Assessment</div>
          <h1 className="page-title">Career Discovery &amp; Readiness</h1>
          <p className="page-subtitle">
            Five concise steps saved directly to PostgreSQL as you progress. You can resume or update your answers anytime.
          </p>
        </div>
        <Link to="/profile" className="btn btn-secondary">
          <ArrowLeft size={14} />
          <span>Back to Profile</span>
        </Link>
      </div>

      {isLoading ? (
        <div className="section-card" style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <div className="spinner" />
          <span>Loading your saved assessment…</span>
        </div>
      ) : (
        <>
          <div className="completion-card">
            <div className="progress-meta">
              <span>
                Assessment progress{" "}
                {assessment?.status === "completed" && (
                  <span className="badge badge-teal" style={{ marginLeft: 8 }}>
                    <CheckCircle2 size={12} />
                    Completed
                  </span>
                )}
              </span>
              <strong>
                {completedSteps.length}/5 steps · {progressPercent}%
              </strong>
            </div>
            <div className="progress-track">
              <div
                className="progress-fill"
                style={{ width: `${progressPercent}%` }}
              />
            </div>
            {assessment?.submitted_at && (
              <div className="field-hint" style={{ marginTop: 8 }}>
                Last submitted:{" "}
                {new Date(assessment.submitted_at).toLocaleString()}
              </div>
            )}
          </div>

          <div className="stepper-grid" role="tablist" aria-label="Assessment steps">
            {STEPS.map((step) => {
              const isDone = completedSteps.includes(step.num);
              const isActive = activeStep === step.num;
              return (
                <button
                  key={step.num}
                  type="button"
                  role="tab"
                  aria-selected={isActive}
                  className={`step-card ${isActive ? "active" : ""} ${isDone ? "completed" : ""}`}
                  onClick={() => {
                    setError(null);
                    setActiveStep(step.num);
                  }}
                >
                  <span className="step-num">
                    {isDone ? <Check size={12} /> : `0${step.num}`}
                    <span>Step {step.num}</span>
                  </span>
                  <span className="step-label">{step.title}</span>
                </button>
              );
            })}
          </div>

          {error && (
            <div className="alert alert-error" role="alert" style={{ marginTop: 18 }}>
              <AlertCircle size={16} style={{ flexShrink: 0, marginTop: 1 }} />
              <span>{error}</span>
            </div>
          )}

          {notice && (
            <div className="alert alert-success" role="status" style={{ marginTop: 18 }}>
              <CheckCircle2 size={16} style={{ flexShrink: 0, marginTop: 1 }} />
              <span>{notice}</span>
            </div>
          )}

          <div className="section-card">
            {activeStep === 1 && (
              <>
                <div className="section-header">
                  <div>
                    <h2 className="section-title">1. Academic Background</h2>
                    <p className="section-desc">
                      Establish your current academic context and core coursework.
                    </p>
                  </div>
                </div>

                <div className="form-grid">
                  <div className="field">
                    <label className="field-label" htmlFor="a-stage">Education stage *</label>
                    <select
                      id="a-stage"
                      className="field-select"
                      value={educationStage}
                      onChange={(e) => setEducationStage(e.target.value)}
                    >
                      <option value="">Select stage</option>
                      <option value="First / Second Year Undergraduate">First / Second Year Undergraduate</option>
                      <option value="Third / Final Year Undergraduate">Third / Final Year Undergraduate</option>
                      <option value="Postgraduate Student">Postgraduate Student</option>
                      <option value="Recent Graduate">Recent Graduate</option>
                      <option value="Working Professional">Working Professional</option>
                    </select>
                  </div>
                  <div className="field">
                    <label className="field-label" htmlFor="a-degree">Degree *</label>
                    <input
                      id="a-degree"
                      className="field-input"
                      placeholder="B.Tech / B.Sc / M.Tech / MCA"
                      value={degree}
                      onChange={(e) => setDegree(e.target.value)}
                    />
                  </div>
                  <div className="field">
                    <label className="field-label" htmlFor="a-dept">Department / Major *</label>
                    <input
                      id="a-dept"
                      className="field-input"
                      placeholder="Computer Science & Engineering"
                      value={department}
                      onChange={(e) => setDepartment(e.target.value)}
                    />
                  </div>
                  <div className="field">
                    <label className="field-label" htmlFor="a-grad">Graduation year</label>
                    <input
                      id="a-grad"
                      className="field-input"
                      placeholder="2027"
                      value={graduationYear}
                      onChange={(e) => setGraduationYear(e.target.value)}
                    />
                  </div>
                  <div className="field">
                    <label className="field-label" htmlFor="a-cgpa">CGPA range</label>
                    <select
                      id="a-cgpa"
                      className="field-select"
                      value={cgpaBand}
                      onChange={(e) => setCgpaBand(e.target.value)}
                    >
                      <option value="">Select range (optional)</option>
                      <option value="9.0 - 10.0">9.0 – 10.0</option>
                      <option value="8.0 - 8.99">8.0 – 8.99</option>
                      <option value="7.0 - 7.99">7.0 – 7.99</option>
                      <option value="6.0 - 6.99">6.0 – 6.99</option>
                      <option value="Below 6.0">Below 6.0</option>
                    </select>
                  </div>
                  <div className="form-grid-full">
                    <TagInput
                      id="a-coursework"
                      label="Notable coursework"
                      values={coursework}
                      onChange={setCoursework}
                      placeholder="e.g. Data Structures, DBMS, Operating Systems"
                      suggestions={[
                        "Data Structures",
                        "DBMS",
                        "Operating Systems",
                        "Computer Networks",
                        "Machine Learning",
                        "Statistics",
                      ]}
                    />
                  </div>
                </div>
              </>
            )}

            {activeStep === 2 && (
              <>
                <div className="section-header">
                  <div>
                    <h2 className="section-title">2. Technical Foundation</h2>
                    <p className="section-desc">
                      Identify your strongest technical focus areas and hands-on building experience.
                    </p>
                  </div>
                </div>

                <div className="form-grid">
                  <div className="field form-grid-full">
                    <span className="field-label">Primary technical areas * (select all that apply)</span>
                    <div className="option-grid">
                      {TECHNICAL_AREAS.map((area) => (
                        <button
                          key={area}
                          type="button"
                          className={`option-card ${primaryAreas.includes(area) ? "selected" : ""}`}
                          onClick={() => toggleMulti(primaryAreas, setPrimaryAreas, area)}
                        >
                          <span>{area}</span>
                          {primaryAreas.includes(area) && <Check size={15} />}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="form-grid-full">
                    <TagInput
                      id="a-tools"
                      label="Strongest languages, frameworks, or tools"
                      values={strongestTools}
                      onChange={setStrongestTools}
                      placeholder="e.g. Python, TypeScript, PostgreSQL, Docker"
                      suggestions={["Python", "TypeScript", "React", "FastAPI", "SQL", "Git", "Docker"]}
                    />
                  </div>

                  <div className="field form-grid-full">
                    <span className="field-label">Self-assessed coding / technical comfort</span>
                    <div className="proficiency-picker">
                      {[1, 2, 3, 4, 5].map((lvl) => (
                        <button
                          key={lvl}
                          type="button"
                          className={`prof-btn ${codingComfort === lvl ? "selected" : ""}`}
                          onClick={() => setCodingComfort(lvl)}
                        >
                          {lvl} / 5
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="field">
                    <label className="field-label" htmlFor="a-projects">Projects completed *</label>
                    <select
                      id="a-projects"
                      className="field-select"
                      value={projectCount}
                      onChange={(e) => setProjectCount(e.target.value)}
                    >
                      <option value="">Select count</option>
                      <option value="0 (just starting)">0 (just starting)</option>
                      <option value="1 - 2 projects">1 – 2 projects</option>
                      <option value="3 - 5 projects">3 – 5 projects</option>
                      <option value="6+ projects">6+ projects</option>
                    </select>
                  </div>

                  <div className="field form-grid-full">
                    <label className="field-label" htmlFor="a-handson">Brief summary of hands-on experience</label>
                    <textarea
                      id="a-handson"
                      className="field-textarea"
                      placeholder="Mention hackathons, open-source work, lab projects, or internships."
                      value={handsOnSummary}
                      onChange={(e) => setHandsOnSummary(e.target.value)}
                    />
                  </div>
                </div>
              </>
            )}

            {activeStep === 3 && (
              <>
                <div className="section-header">
                  <div>
                    <h2 className="section-title">3. Strengths &amp; Interests</h2>
                    <p className="section-desc">
                      Reflect on how you work best and which topics hold your long-term curiosity.
                    </p>
                  </div>
                </div>

                <div className="form-grid">
                  <div className="field form-grid-full">
                    <span className="field-label">Core strengths *</span>
                    <div className="option-grid">
                      {WORK_STRENGTHS.map((item) => (
                        <button
                          key={item}
                          type="button"
                          className={`option-card ${workStrengths.includes(item) ? "selected" : ""}`}
                          onClick={() => toggleMulti(workStrengths, setWorkStrengths, item)}
                        >
                          <span>{item}</span>
                          {workStrengths.includes(item) && <Check size={15} />}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="field">
                    <label className="field-label" htmlFor="a-solving">Problem-solving style *</label>
                    <select
                      id="a-solving"
                      className="field-select"
                      value={problemSolvingStyle}
                      onChange={(e) => setProblemSolvingStyle(e.target.value)}
                    >
                      <option value="">Select style</option>
                      <option value="Structured & methodical">Structured &amp; methodical</option>
                      <option value="Experimental & iterative">Experimental &amp; iterative</option>
                      <option value="Research-first & theoretical">Research-first &amp; theoretical</option>
                      <option value="User-centered & design-led">User-centered &amp; design-led</option>
                    </select>
                  </div>

                  <div className="field">
                    <label className="field-label" htmlFor="a-collab">Preferred collaboration mode</label>
                    <select
                      id="a-collab"
                      className="field-select"
                      value={collaborationMode}
                      onChange={(e) => setCollaborationMode(e.target.value)}
                    >
                      <option value="">Select mode</option>
                      <option value="Small cross-functional team">Small cross-functional team</option>
                      <option value="Independent deep work">Independent deep work</option>
                      <option value="Pair / mentored collaboration">Pair / mentored collaboration</option>
                      <option value="Leading & coordinating teams">Leading &amp; coordinating teams</option>
                    </select>
                  </div>

                  <div className="form-grid-full">
                    <TagInput
                      id="a-interests"
                      label="Intellectual & industry interests"
                      values={interests}
                      onChange={setInterests}
                      placeholder="e.g. Applied AI, Climate Tech, Developer Tools"
                      suggestions={["Applied AI", "Developer Tools", "FinTech", "Climate Tech", "HealthTech", "Education"]}
                    />
                  </div>
                </div>
              </>
            )}

            {activeStep === 4 && (
              <>
                <div className="section-header">
                  <div>
                    <h2 className="section-title">4. Career Preferences</h2>
                    <p className="section-desc">
                      Specify the domains, roles, and environments aligned with your career target.
                    </p>
                  </div>
                </div>

                <div className="form-grid">
                  <div className="field form-grid-full">
                    <span className="field-label">Preferred domains *</span>
                    <div className="option-grid">
                      {DOMAIN_OPTIONS.map((domain) => (
                        <button
                          key={domain}
                          type="button"
                          className={`option-card ${preferredDomains.includes(domain) ? "selected" : ""}`}
                          onClick={() => toggleMulti(preferredDomains, setPreferredDomains, domain)}
                        >
                          <span>{domain}</span>
                          {preferredDomains.includes(domain) && <Check size={15} />}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="form-grid-full">
                    <TagInput
                      id="a-roles"
                      label="Target role titles"
                      values={targetRoles}
                      onChange={setTargetRoles}
                      placeholder="e.g. Backend Engineer, Data Scientist"
                      suggestions={[
                        "Software Engineer",
                        "Backend Engineer",
                        "Frontend Engineer",
                        "ML Engineer",
                        "Data Analyst",
                        "Product Manager",
                      ]}
                    />
                  </div>

                  <div className="field">
                    <label className="field-label" htmlFor="a-work">Preferred work arrangement *</label>
                    <select
                      id="a-work"
                      className="field-select"
                      value={workArrangement}
                      onChange={(e) => setWorkArrangement(e.target.value)}
                    >
                      <option value="">Select arrangement</option>
                      <option value="Hybrid">Hybrid</option>
                      <option value="Remote">Remote</option>
                      <option value="On-site">On-site</option>
                      <option value="Flexible">Flexible</option>
                    </select>
                  </div>

                  <div className="field">
                    <label className="field-label" htmlFor="a-company">Company environment</label>
                    <select
                      id="a-company"
                      className="field-select"
                      value={companyPreference}
                      onChange={(e) => setCompanyPreference(e.target.value)}
                    >
                      <option value="">Select preference</option>
                      <option value="Early-stage startup">Early-stage startup</option>
                      <option value="Growth-stage product company">Growth-stage product company</option>
                      <option value="Established enterprise">Established enterprise</option>
                      <option value="Research lab / academia">Research lab / academia</option>
                      <option value="Open to any">Open to any</option>
                    </select>
                  </div>

                  <div className="field form-grid-full">
                    <label className="field-label" htmlFor="a-loc">Preferred cities / regions (optional)</label>
                    <input
                      id="a-loc"
                      className="field-input"
                      placeholder="e.g. Bengaluru, Hyderabad, Remote global"
                      value={locationPreference}
                      onChange={(e) => setLocationPreference(e.target.value)}
                    />
                  </div>
                </div>
              </>
            )}

            {activeStep === 5 && (
              <>
                <div className="section-header">
                  <div>
                    <h2 className="section-title">5. Goals, Readiness &amp; Final Review</h2>
                    <p className="section-desc">
                      Define your timeline and review your saved responses before submitting.
                    </p>
                  </div>
                </div>

                <div className="form-grid">
                  <div className="field form-grid-full">
                    <label className="field-label" htmlFor="a-1yr">1-year career goal *</label>
                    <textarea
                      id="a-1yr"
                      className="field-textarea"
                      placeholder="e.g. Secure a backend engineering internship and build two production-grade API services."
                      value={oneYearGoal}
                      onChange={(e) => setOneYearGoal(e.target.value)}
                    />
                  </div>

                  <div className="field form-grid-full">
                    <label className="field-label" htmlFor="a-long">3–5 year vision (optional)</label>
                    <textarea
                      id="a-long"
                      className="field-textarea"
                      placeholder="Where would you like to grow over the next few years?"
                      value={longTermVision}
                      onChange={(e) => setLongTermVision(e.target.value)}
                    />
                  </div>

                  <div className="field">
                    <label className="field-label" htmlFor="a-hours">Weekly learning commitment *</label>
                    <select
                      id="a-hours"
                      className="field-select"
                      value={weeklyHours}
                      onChange={(e) => setWeeklyHours(e.target.value)}
                    >
                      <option value="">Select hours / week</option>
                      <option value="2 - 4 hours">2 – 4 hours</option>
                      <option value="5 - 8 hours">5 – 8 hours</option>
                      <option value="9 - 14 hours">9 – 14 hours</option>
                      <option value="15+ hours">15+ hours</option>
                    </select>
                  </div>

                  <div className="field">
                    <label className="field-label" htmlFor="a-timeline">Target transition timeline</label>
                    <select
                      id="a-timeline"
                      className="field-select"
                      value={targetTimeline}
                      onChange={(e) => setTargetTimeline(e.target.value)}
                    >
                      <option value="">Select timeline</option>
                      <option value="Within 3 months">Within 3 months</option>
                      <option value="3 - 6 months">3 – 6 months</option>
                      <option value="6 - 12 months">6 – 12 months</option>
                      <option value="12+ months">12+ months</option>
                    </select>
                  </div>

                  <div className="field form-grid-full">
                    <label className="field-label" htmlFor="a-challenge">Biggest current blocker or question (optional)</label>
                    <input
                      id="a-challenge"
                      className="field-input"
                      placeholder="e.g. Choosing between backend engineering and data science"
                      value={biggestChallenge}
                      onChange={(e) => setBiggestChallenge(e.target.value)}
                    />
                  </div>
                </div>

                <div className="review-grid">
                  <div className="review-box">
                    <div className="review-box-title">Step 1 · Academic</div>
                    <div className="review-line"><strong>Stage:</strong> {educationStage || "Not entered"}</div>
                    <div className="review-line"><strong>Degree:</strong> {degree || "Not entered"}</div>
                    <div className="review-line"><strong>Department:</strong> {department || "Not entered"}</div>
                  </div>
                  <div className="review-box">
                    <div className="review-box-title">Step 2 · Technical</div>
                    <div className="review-line"><strong>Areas:</strong> {primaryAreas.join(", ") || "None selected"}</div>
                    <div className="review-line"><strong>Comfort:</strong> {codingComfort}/5</div>
                    <div className="review-line"><strong>Projects:</strong> {projectCount || "Not entered"}</div>
                  </div>
                  <div className="review-box">
                    <div className="review-box-title">Step 3 · Strengths</div>
                    <div className="review-line"><strong>Strengths:</strong> {workStrengths.join(", ") || "None selected"}</div>
                    <div className="review-line"><strong>Style:</strong> {problemSolvingStyle || "Not entered"}</div>
                  </div>
                  <div className="review-box">
                    <div className="review-box-title">Step 4 · Preferences</div>
                    <div className="review-line"><strong>Domains:</strong> {preferredDomains.join(", ") || "None selected"}</div>
                    <div className="review-line"><strong>Arrangement:</strong> {workArrangement || "Not entered"}</div>
                  </div>
                </div>

                <div style={{ marginTop: 18 }}>
                  <label className="checkbox-row">
                    <input
                      type="checkbox"
                      checked={syncEmptyProfile}
                      onChange={(e) => setSyncEmptyProfile(e.target.checked)}
                    />
                    <span>Fill only empty profile fields (domains, work style, target role, goals, interests) without overwriting existing data.</span>
                  </label>
                </div>
              </>
            )}

            <div className="form-actions">
              <div className="form-actions-group">
                {activeStep > 1 && (
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => {
                      setError(null);
                      setActiveStep((prev) => prev - 1);
                    }}
                  >
                    <ArrowLeft size={15} />
                    <span>Previous</span>
                  </button>
                )}
                <button
                  type="button"
                  className="btn btn-ghost"
                  disabled={saving || submitting}
                  onClick={() => void handleSaveStep({ markCompleted: false, advance: false })}
                >
                  <Save size={15} />
                  <span>{saving ? "Saving…" : "Save Draft"}</span>
                </button>
              </div>

              <div className="form-actions-group">
                {activeStep < 5 ? (
                  <button
                    type="button"
                    className="btn btn-primary"
                    disabled={saving}
                    onClick={() => void handleSaveStep({ markCompleted: true, advance: true })}
                  >
                    <span>{saving ? "Saving…" : "Save & Continue"}</span>
                    <ArrowRight size={15} />
                  </button>
                ) : (
                  <button
                    type="button"
                    className="btn btn-teal"
                    disabled={saving || submitting}
                    onClick={() => void handleSubmit()}
                  >
                    <Send size={15} />
                    <span>
                      {submitting
                        ? "Submitting…"
                        : assessment?.status === "completed"
                          ? "Update Assessment"
                          : "Submit Assessment"}
                    </span>
                  </button>
                )}
              </div>
            </div>
          </div>
        </>
      )}
    </DashboardLayout>
  );
}
