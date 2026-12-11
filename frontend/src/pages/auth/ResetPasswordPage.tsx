import React, { useState } from "react";
import { Link } from "react-router-dom";
import { PublicLayout } from "../../layouts/PublicLayout";
import { Card } from "../../components/ui/Card";
import { Input } from "../../components/ui/Input";
import { Button } from "../../components/ui/Button";
import { api, ApiError } from "../../services/api";

export function ResetPasswordPage() {
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [step, setStep] = useState<"request" | "confirm" | "done">("request");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      const res = await api.post<{ message: string; reset_token?: string }>(
        "/auth/forgot-password",
        { email }
      );
      setMessage(res.message);
      if (res.reset_token) setToken(res.reset_token);
      setStep("confirm");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Request failed.");
    }
  };

  const handleConfirm = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await api.post("/auth/reset-password", { token, new_password: newPassword });
      setStep("done");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Reset failed.");
    }
  };

  return (
    <PublicLayout>
      <div className="mx-auto max-w-md px-4 py-16">
        <Card className="p-6 sm:p-8">
          <h1 className="text-2xl font-extrabold text-slate-900">Reset Password</h1>
          {step === "request" && (
            <form onSubmit={handleRequest} className="mt-5 space-y-4">
              <Input
                label="Account Email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
              {error && <p className="text-sm text-rose-600">{error}</p>}
              <Button type="submit" className="w-full">
                Request Reset Token
              </Button>
            </form>
          )}
          {step === "confirm" && (
            <form onSubmit={handleConfirm} className="mt-5 space-y-4">
              {message && <p className="text-xs text-slate-600">{message}</p>}
              <Input
                label="Reset Token"
                value={token}
                onChange={(e) => setToken(e.target.value)}
                required
              />
              <Input
                label="New Password"
                type="password"
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                required
              />
              {error && <p className="text-sm text-rose-600">{error}</p>}
              <Button type="submit" className="w-full">
                Update Password
              </Button>
            </form>
          )}
          {step === "done" && (
            <div className="mt-5 space-y-4">
              <p className="text-sm text-emerald-700 font-medium">
                Your password has been updated.
              </p>
              <Link to="/login">
                <Button className="w-full">Return to Sign In</Button>
              </Link>
            </div>
          )}
        </Card>
      </div>
    </PublicLayout>
  );
}
