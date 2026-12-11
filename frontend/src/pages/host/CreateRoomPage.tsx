import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Zap,
  ShieldAlert,
  Flag,
  Castle,
  Factory,
  KeyRound,
  Tent,
  Rocket,
  HeartPulse,
  Users,
} from "lucide-react";
import { HostLayout } from "../../layouts/HostLayout";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Input } from "../../components/ui/Input";
import { api, ApiError } from "../../services/api";
import { ArchetypeId, HostRoomView, Quiz } from "../../types";

const ARCHETYPE_OPTIONS: {
  id: ArchetypeId;
  name: string;
  desc: string;
  icon: React.ComponentType<{ className?: string }>;
}[] = [
  {
    id: "luck_speed",
    name: "Luck & Speed — Treasure Rush",
    desc: "3 hidden chests, rarities, multipliers, lucky streaks, protect/steal gold, and jackpots.",
    icon: Zap,
  },
  {
    id: "sabotage",
    name: "Sabotage — Battle Arena",
    desc: "Attack/defense cards, shields, counterattacks, alliances, and production disruption.",
    icon: ShieldAlert,
  },
  {
    id: "race",
    name: "Race — Speed Circuit",
    desc: "Multiple tracks, pit-stop nitro boosts, shortcuts, leagues, and 2x final-lap multiplier.",
    icon: Flag,
  },
  {
    id: "strategy_defense",
    name: "Strategy / Defense — Tower Guardians",
    desc: "Pulse, Frost, Laser & Cannon towers, Boss waves, Overcharge, and Base Repair.",
    icon: Castle,
  },
  {
    id: "economy_idle",
    name: "Economy / Idle — Empire Builder",
    desc: "Café/Factory/Tech themes, branch expansion, investments, and economic achievements.",
    icon: Factory,
  },
  {
    id: "mystery_escape",
    name: "Mystery Escape",
    desc: "Gather clues, crack secret codes, and unlock all 4 locked rooms.",
    icon: KeyRound,
  },
  {
    id: "survival_challenge",
    name: "Survival Challenge",
    desc: "Manage health, food, shelter, and survive dynamic weather rounds.",
    icon: Tent,
  },
  {
    id: "space_expedition",
    name: "Space Expedition",
    desc: "Collect fuel & research points to warp across planets and scan discoveries.",
    icon: Rocket,
  },
  {
    id: "last_player_standing",
    name: "Last Player Standing",
    desc: "3 lives, elimination protection, comeback tokens, and sudden-death survival.",
    icon: HeartPulse,
  },
  {
    id: "team_quest",
    name: "Team Quest",
    desc: "Squad up in Crimson/Cobalt/Emerald teams and complete cooperative missions.",
    icon: Users,
  },
];

export function CreateRoomPage() {
  const navigate = useNavigate();
  const [quizzes, setQuizzes] = useState<Quiz[]>([]);
  const [quizId, setQuizId] = useState("");
  const [archetype, setArchetype] = useState<ArchetypeId>("luck_speed");
  const [maxPlayers, setMaxPlayers] = useState(50);
  const [timerOverride, setTimerOverride] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.get<Quiz[]>("/quizzes").then((list) => {
      const eligible = list.filter((q) => q.question_count > 0 && q.status !== "archived");
      setQuizzes(eligible);
      if (eligible.length > 0) setQuizId(eligible[0].id);
    });
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (!quizId) {
      setError("Please select a quiz with at least one question.");
      return;
    }
    setLoading(true);
    try {
      const room = await api.post<HostRoomView>("/rooms", {
        quiz_id: quizId,
        archetype,
        max_players: maxPlayers,
        question_timer_override: timerOverride ? Number(timerOverride) : null,
      });
      navigate(`/host/rooms/${room.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create room.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <HostLayout>
      <div className="mx-auto max-w-4xl">
        <h1 className="text-2xl font-extrabold text-slate-900">Launch a Live Game Room</h1>
        <p className="mt-1 text-sm text-slate-600">
          Select a quiz, choose one of the five playable archetypes, and generate a 6-digit PIN.
        </p>

        <form onSubmit={handleCreate} className="mt-6 space-y-6">
          <Card>
            <label className="block text-sm font-semibold text-slate-800 mb-2">
              1. Select Quiz
            </label>
            {quizzes.length === 0 ? (
              <p className="text-sm text-amber-700">
                No eligible quizzes found. Create a quiz and add at least one question in Quiz Studio first.
              </p>
            ) : (
              <select
                value={quizId}
                onChange={(e) => setQuizId(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm font-medium text-slate-900"
              >
                {quizzes.map((q) => (
                  <option key={q.id} value={q.id}>
                    {q.title} ({q.question_count} questions — {q.status})
                  </option>
                ))}
              </select>
            )}
          </Card>

          <Card>
            <label className="block text-sm font-semibold text-slate-800 mb-3">
              2. Select Game Archetype (All 10 Playable)
            </label>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {ARCHETYPE_OPTIONS.map((mode) => {
                const Icon = mode.icon;
                const selected = archetype === mode.id;
                return (
                  <button
                    key={mode.id}
                    type="button"
                    onClick={() => setArchetype(mode.id)}
                    className={`flex flex-col items-start gap-2 rounded-xl border p-4 text-left transition-all ${
                      selected
                        ? "border-indigo-600 bg-indigo-50/70 ring-2 ring-indigo-600/20"
                        : "border-slate-200 bg-white hover:border-slate-300"
                    }`}
                  >
                    <div className="flex items-center gap-2">
                      <Icon
                        className={`h-4 w-4 ${selected ? "text-indigo-600" : "text-slate-600"}`}
                      />
                      <span className="font-bold text-sm text-slate-900">{mode.name}</span>
                    </div>
                    <p className="text-xs text-slate-600 leading-relaxed">{mode.desc}</p>
                  </button>
                );
              })}
            </div>
          </Card>

          <Card>
            <label className="block text-sm font-semibold text-slate-800 mb-3">
              3. Room Configuration
            </label>
            <div className="grid gap-4 sm:grid-cols-2">
              <Input
                label="Max Players (2 - 200)"
                type="number"
                min={2}
                max={200}
                value={maxPlayers}
                onChange={(e) => setMaxPlayers(Number(e.target.value))}
              />
              <Input
                label="Question Timer Override (seconds, optional)"
                type="number"
                min={5}
                max={300}
                placeholder="Use quiz question defaults"
                value={timerOverride}
                onChange={(e) => setTimerOverride(e.target.value)}
              />
            </div>
          </Card>

          {error && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">
              {error}
            </div>
          )}

          <div className="flex justify-end">
            <Button type="submit" size="lg" disabled={loading || quizzes.length === 0}>
              {loading ? "Creating Room..." : "Generate 6-Digit PIN & Open Lobby"}
            </Button>
          </div>
        </form>
      </div>
    </HostLayout>
  );
}
