import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { PublicLayout } from "../../layouts/PublicLayout";
import { Card } from "../../components/ui/Card";
import { Input } from "../../components/ui/Input";
import { Button } from "../../components/ui/Button";
import { ApiError } from "../../services/api";
import { useAuth } from "../../state/AuthContext";

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [displayName, setDisplayName] = useState("");
  const [organization, setOrganization] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await register(email, password, displayName, organization || undefined);
      navigate("/host");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Registration failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <PublicLayout>
      <div className="mx-auto max-w-md px-4 py-14">
        <Card className="p-6 sm:p-8">
          <h1 className="text-2xl font-extrabold text-slate-900">Create Host Account</h1>
          <p className="mt-1 text-sm text-slate-600">
            Build quizzes and host live multiplayer matches on ZRXPLAY.
          </p>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <Input
              label="Full Name / Display Name"
              placeholder="Prof. Alex Rivera"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              required
            />
            <Input
              label="School or Organization (Optional)"
              placeholder="MTRX Academy"
              value={organization}
              onChange={(e) => setOrganization(e.target.value)}
            />
            <Input
              label="Email"
              type="email"
              placeholder="alex@academy.edu"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
            <Input
              label="Password (min 8 chars)"
              type="password"
              minLength={8}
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
              {loading ? "Creating account..." : "Create Host Account"}
            </Button>
          </form>

          <p className="mt-5 text-center text-xs text-slate-600">
            Already have a Host account?{" "}
            <Link to="/login" className="text-indigo-600 hover:underline font-medium">
              Sign in
            </Link>
          </p>
        </Card>
      </div>
    </PublicLayout>
  );
}
