import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./state/AuthContext";
import { LandingPage } from "./pages/public/LandingPage";
import { AboutPage } from "./pages/public/AboutPage";
import { JoinPage } from "./pages/public/JoinPage";
import { LoginPage } from "./pages/auth/LoginPage";
import { RegisterPage } from "./pages/auth/RegisterPage";
import { ResetPasswordPage } from "./pages/auth/ResetPasswordPage";
import { HostDashboardPage } from "./pages/host/HostDashboardPage";
import { QuizStudioPage } from "./pages/host/QuizStudioPage";
import { CreateRoomPage } from "./pages/host/CreateRoomPage";
import { HostLiveGamePage } from "./pages/host/HostLiveGamePage";
import { HostReportPage } from "./pages/host/HostReportPage";
import { PlayerGamePage } from "./pages/player/PlayerGamePage";
import { AdminDashboardPage } from "./pages/admin/AdminDashboardPage";

function ProtectedRoute({
  children,
  requireAdmin = false,
}: {
  children: React.ReactNode;
  requireAdmin?: boolean;
}) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-sm text-slate-500">
        Loading ZRXPLAY...
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  if (requireAdmin && user.role !== "super_admin") {
    return <Navigate to="/host" replace />;
  }
  return <>{children}</>;
}

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/about" element={<AboutPage />} />
          <Route path="/join" element={<JoinPage />} />
          <Route path="/play/:roomId" element={<PlayerGamePage />} />

          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />

          <Route
            path="/host"
            element={
              <ProtectedRoute>
                <HostDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/host/studio"
            element={
              <ProtectedRoute>
                <QuizStudioPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/host/rooms/new"
            element={
              <ProtectedRoute>
                <CreateRoomPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/host/rooms/:roomId"
            element={
              <ProtectedRoute>
                <HostLiveGamePage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/host/rooms/:roomId/report"
            element={
              <ProtectedRoute>
                <HostReportPage />
              </ProtectedRoute>
            }
          />

          <Route
            path="/admin"
            element={
              <ProtectedRoute requireAdmin>
                <AdminDashboardPage />
              </ProtectedRoute>
            }
          />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
