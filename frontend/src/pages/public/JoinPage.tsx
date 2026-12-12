import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Sparkles } from "lucide-react";
import { PublicLayout } from "../../layouts/PublicLayout";
import { Card } from "../../components/ui/Card";
import { Input } from "../../components/ui/Input";
import { Button } from "../../components/ui/Button";
import { AvatarRenderer, DEFAULT_AVATAR_CONFIG } from "../../components/avatar/AvatarRenderer";
import { AvatarStudioModal } from "../../features/avatar-studio/AvatarStudioModal";
import { api, ApiError, setGuestToken } from "../../services/api";
import { AvatarConfig, GuestRoomState } from "../../types";

export function JoinPage() {
  const navigate = useNavigate();
  const [pinCode, setPinCode] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [avatarConfig, setAvatarConfig] = useState<AvatarConfig>(DEFAULT_AVATAR_CONFIG);
  const [studioOpen, setStudioOpen] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (!/^\d{6}$/.test(pinCode.trim())) {
      setError("Please enter a valid 6-digit room PIN.");
      return;
    }
    if (displayName.trim().length < 2) {
      setError("Display name must be at least 2 characters.");
      return;
    }

    setLoading(true);
    try {
      const res = await api.post<GuestRoomState>("/guest/join", {
        pin_code: pinCode.trim(),
        display_name: displayName.trim(),
        avatar_configuration: avatarConfig,
      });
      if (res.guest_token) {
        setGuestToken(res.guest_token);
      }
      navigate(`/play/${res.room_id}`, { state: { initialState: res } });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to join room.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <PublicLayout>
      <div className="mx-auto flex max-w-md flex-col justify-center px-4 py-16">
        <Card className="p-6 sm:p-8">
          <div className="text-center mb-6">
            <h1 className="text-2xl font-extrabold text-slate-900">Join a ZRXPLAY Room</h1>
            <p className="mt-1 text-sm text-slate-600">
              No account needed. Enter the 6-digit PIN from your Host&apos;s screen.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <Input
              label="6-Digit Game PIN"
              placeholder="123456"
              maxLength={6}
              inputMode="numeric"
              value={pinCode}
              onChange={(e) => setPinCode(e.target.value.replace(/\D/g, ""))}
              className="text-center text-xl sm:text-2xl font-bold tracking-[0.25em] sm:tracking-[0.35em]"
              required
            />
            <Input
              label="Display Name"
              placeholder="Enter your nickname"
              maxLength={32}
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              required
            />

            <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 p-3">
              <div className="flex items-center gap-3">
                <AvatarRenderer config={avatarConfig} size={48} alt="Selected Avatar" />
                <div>
                  <p className="text-xs font-bold text-slate-900">Your Avatar</p>
                  <p className="text-[11px] text-slate-500">Customize or skip with starter</p>
                </div>
              </div>
              <Button
                type="button"
                size="sm"
                variant="secondary"
                onClick={() => setStudioOpen(true)}
              >
                <Sparkles className="h-3.5 w-3.5" />
                Customize
              </Button>
            </div>

            {error && (
              <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm font-medium text-rose-700">
                {error}
              </div>
            )}

            <Button type="submit" size="lg" className="w-full" disabled={loading}>
              {loading ? "Joining..." : "Join Room"}
            </Button>
          </form>
        </Card>
      </div>
      {studioOpen && (
        <AvatarStudioModal
          initialConfig={avatarConfig}
          onSave={(cfg) => setAvatarConfig(cfg)}
          onClose={() => setStudioOpen(false)}
        />
      )}
    </PublicLayout>
  );
}
