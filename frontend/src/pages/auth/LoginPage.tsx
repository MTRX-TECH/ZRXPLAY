import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { PublicLayout } from "../../layouts/PublicLayout";
import { Card } from "../../components/ui/Card";
import { Input } from "../../components/ui/Input";
import { Button } from "../../components/ui/Button";
import { ApiError } from "../../services/api";
import { useAuth } from "../../state/AuthContext";

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const user = await login(email, password);
      navigate(user.role === "super_admin" ? "/admin" : "/host");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Sign in failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <PublicLayout>
      <div className="mx-auto max-w-md px-4 py-16">
        <Card className="p-6 sm:p-8">
          <h1 className="text-2xl font-extrabold text-slate-900">Host Sign In</h1>
          <p className="mt-1 text-sm text-slate-600">
            Access your Quiz Studio and live game controls.
          </p>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <Input
              label="Email"
              type="email"
              placeholder="host@school.edu"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
            <Input
              label="Password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
            {error && (
              <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">
                {error}
              </div>
            )}
            <Button type="submit" size="lg" className="w-full" disabled={loading}>
              {loading ? "Signing in..." : "Sign In"}
            </Button>
          </form>

          <div className="mt-5 flex items-center justify-between text-xs text-slate-600">
            <Link to="/reset-password" className="text-indigo-600 hover:underline">
              Forgot password?
            </Link>
            <Link to="/register" className="text-indigo-600 hover:underline">
              Create Host account
            </Link>
          </div>
        </Card>
      </div>
    </PublicLayout>
  );
}
