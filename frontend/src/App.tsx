import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import {
  ProtectedRoute,
  PublicOnlyRoute,
} from "./components/ProtectedRoute";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";
import { RegisterPage } from "./pages/RegisterPage";
import { DashboardPage } from "./pages/DashboardPage";
import { ProfilePage } from "./pages/ProfilePage";
import { AssessmentPage } from "./pages/AssessmentPage";
import { ResumesPage } from "./pages/ResumesPage";
import { RecommendationsPage } from "./pages/RecommendationsPage";
import {
  CourseCatalogPage,
  CoursePlayerPage,
  LearningDashboardPage,
  MyLearningPage,
} from "./pages/LearningPage";
import {
  AchievementsPage,
  AssistantPage,
  LearningAnalyticsPage,
  PlannerPage,
  ProjectsPage,
  QuizzesPage,
  RoadmapsPage,
} from "./pages/LearningToolsPage";
import { PlacementPage } from "./pages/PlacementPage";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<LandingPage />} />

          <Route element={<PublicOnlyRoute />}>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
          </Route>

          <Route element={<ProtectedRoute />}>
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="/assessment" element={<AssessmentPage />} />
            <Route path="/resumes" element={<ResumesPage />} />
            <Route path="/recommendations" element={<RecommendationsPage />} />

            {/* Phase 5: Complete LMS Routes */}
            <Route path="/learning" element={<LearningDashboardPage />} />
            <Route path="/learning/courses" element={<CourseCatalogPage />} />
            <Route path="/learning/courses/:courseId" element={<CoursePlayerPage />} />
            <Route path="/learning/my-learning" element={<MyLearningPage />} />
            <Route path="/learning/roadmaps" element={<RoadmapsPage />} />
            <Route path="/learning/quizzes" element={<QuizzesPage />} />
            <Route path="/learning/projects" element={<ProjectsPage />} />
            <Route path="/learning/planner" element={<PlannerPage />} />
            <Route path="/learning/analytics" element={<LearningAnalyticsPage />} />
            <Route path="/learning/achievements" element={<AchievementsPage />} />
            <Route path="/learning/assistant" element={<AssistantPage />} />

            {/* Phase 6: Placement Ecosystem */}
            <Route path="/placement" element={<PlacementPage />} />
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
