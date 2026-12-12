import { useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { CheckCircle2, Clock, Sparkles, WifiOff } from "lucide-react";
import { BrandLogo } from "../../components/BrandLogo";
import { Card } from "../../components/ui/Card";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { AvatarRenderer } from "../../components/avatar/AvatarRenderer";
import { AvatarStudioModal } from "../../features/avatar-studio/AvatarStudioModal";
import { api, ApiError, getGuestToken } from "../../services/api";
import { connectRoomWebSocket } from "../../services/ws";
import { useScreenGuard } from "../../hooks/useScreenGuard";
import { AvatarConfig, GuestRoomState } from "../../types";
import { LuckSpeedPlayerView } from "../../features/archetypes/LuckSpeedPlayerView";
import { SabotagePlayerView } from "../../features/archetypes/SabotagePlayerView";
import { RacePlayerView } from "../../features/archetypes/RacePlayerView";
import { StrategyDefensePlayerView } from "../../features/archetypes/StrategyDefensePlayerView";
import { EconomyIdlePlayerView } from "../../features/archetypes/EconomyIdlePlayerView";
import { MysteryEscapePlayerView } from "../../features/archetypes/MysteryEscapePlayerView";
import { SurvivalChallengePlayerView } from "../../features/archetypes/SurvivalChallengePlayerView";
import { SpaceExpeditionPlayerView } from "../../features/archetypes/SpaceExpeditionPlayerView";
import { LastPlayerStandingPlayerView } from "../../features/archetypes/LastPlayerStandingPlayerView";
import { TeamQuestPlayerView } from "../../features/archetypes/TeamQuestPlayerView";

const CODE_COLORS: Record<string, string> = {
  A: "bg-indigo-600 hover:bg-indigo-700 text-white",
  B: "bg-emerald-600 hover:bg-emerald-700 text-white",
  C: "bg-amber-500 hover:bg-amber-600 text-slate-950",
  D: "bg-rose-600 hover:bg-rose-700 text-white",
  E: "bg-cyan-600 hover:bg-cyan-700 text-white",
  F: "bg-violet-600 hover:bg-violet-700 text-white",
};

export function PlayerGamePage() {
  const { roomId } = useParams<{ roomId: string }>();
  const location = useLocation();
  const initialState = (location.state as { initialState?: GuestRoomState } | null)?.initialState;

  const [state, setState] = useState<GuestRoomState | null>(initialState || null);
  const [opponents, setOpponents] = useState<{ participant_id: string; display_name: string }[]>([]);
  const [wsConnected, setWsConnected] = useState(false);
  const [secondsLeft, setSecondsLeft] = useState<number | null>(null);
  const [submittedCode, setSubmittedCode] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string>("");
  const [error, setError] = useState("");
  const [studioOpen, setStudioOpen] = useState(false);
  const [unlockedIds, setUnlockedIds] = useState<string[]>([]);
  const { obscured } = useScreenGuard(true);

  const handleSaveAvatar = async (cfg: AvatarConfig) => {
    const res = await api.put<{ configuration: AvatarConfig }>(
      "/avatars/configuration",
      { configuration: cfg, confirmed: true },
      true
    );
    setState((prev) => (prev ? { ...prev, avatar: res.configuration } : prev));
  };

  const fetchState = async () => {
    try {
      const s = await api.get<GuestRoomState>("/guest/room-state", true);
      setState(s);
      api
        .get<{ asset_id: string }[]>("/avatars/unlocks", true)
        .then((u) => setUnlockedIds(u.map((x) => x.asset_id)))
        .catch(() => {});
      if (!s.already_submitted) setSubmittedCode(null);
      if (s.archetype === "luck_speed" || s.archetype === "sabotage") {
        const opp = await api.get<{ participant_id: string; display_name: string }[]>(
          "/guest/opponents",
          true
        );
        setOpponents(opp);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to load game session.");
    }
  };

  useEffect(() => {
    fetchState();
  }, [roomId]);

  useEffect(() => {
    if (!roomId) return;
    const disconnect = connectRoomWebSocket(
      roomId,
      { guestToken: getGuestToken() },
      (event, data) => {
        if (event === "game.completed") {
          fetchState();
          return;
        }
        setState((prev) => {
          if (!prev) return prev;
          if (event === "game.started" || event === "game.resumed") {
            return { ...prev, room_status: "ACTIVE" };
          }
          if (event === "game.paused") {
            return { ...prev, room_status: "PAUSED" };
          }
          if (event === "question.player_view" && data) {
            setSubmittedCode(null);
            setFeedback("");
            return {
              ...prev,
              room_status: "ACTIVE",
              current_question: data,
              already_submitted: false,
            };
          }
          if ((event === "avatar:updated" || event === "player:avatar:confirmed") && data?.avatar) {
            return { ...prev, avatar: data.avatar };
          }
          return prev;
        });
      },
      setWsConnected
    );
    return disconnect;
  }, [roomId]);

  useEffect(() => {
    if (!state?.current_question?.deadline_at || state.room_status !== "ACTIVE") {
      setSecondsLeft(null);
      return;
    }
    const tick = () => {
      const rem = Math.max(
        0,
        Math.ceil((new Date(state.current_question!.deadline_at).getTime() - Date.now()) / 1000)
      );
      setSecondsLeft(rem);
    };
    tick();
    const id = window.setInterval(tick, 500);
    return () => clearInterval(id);
  }, [state?.current_question?.deadline_at, state?.room_status]);

  const handleAnswer = async (code: string) => {
    setError("");
    setFeedback("");
    try {
      const res = await api.post<{
        accepted: boolean;
        submitted_option_code: string;
        is_correct: boolean;
        points_awarded: number;
        personal_state: Record<string, any>;
      }>(
        "/guest/answer",
        {
          option_code: code,
          idempotency_key: `${state?.participant_id}:${state?.current_question?.round_id}`,
        },
        true
      );
      setSubmittedCode(code);
      setFeedback(
        res.is_correct
          ? `Option ${code} accepted! +${res.points_awarded} pts`
          : `Option ${code} recorded.`
      );
      setState((prev) =>
        prev
          ? {
              ...prev,
              already_submitted: true,
              personal_state: res.personal_state,
            }
          : prev
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to submit answer.");
    }
  };

  const handleArchetypeAction = async (action: string, payload: Record<string, any> = {}) => {
    setError("");
    try {
      const res = await api.post<{ personal_state: Record<string, any> }>(
        "/guest/action",
        { action, payload },
        true
      );
      setState((prev) => (prev ? { ...prev, personal_state: res.personal_state } : prev));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Action failed.");
    }
  };

  if (error && !state) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center bg-slate-50 p-4">
        <Card className="max-w-sm w-full text-center space-y-4">
          <p className="font-bold text-rose-600">{error}</p>
          <Link to="/join">
            <Button className="w-full">Back to Join Page</Button>
          </Link>
        </Card>
      </div>
    );
  }

  if (!state) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 text-sm text-slate-500">
        Connecting to ZRXPLAY...
      </div>
    );
  }

  return (
    <div
      data-nosnippet
      className={`min-h-screen bg-slate-100 flex flex-col zrx-no-select transition-all ${
        obscured ? "blur-md" : ""
      }`}
    >
      <header className="bg-white border-b border-slate-200 px-4 py-3">
        <div className="mx-auto flex max-w-lg items-center justify-between">
          <BrandLogo />
          <div className="flex items-center gap-2">
            {!wsConnected && (
              <Badge tone="amber">
                <WifiOff className="h-3 w-3 mr-1" /> Reconnecting
              </Badge>
            )}
            <button
              type="button"
              onClick={() => setStudioOpen(true)}
              className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 hover:bg-slate-100"
              title="Customize Avatar"
            >
              <AvatarRenderer config={state.avatar} size={28} alt={state.display_name} />
              <span className="text-xs font-bold text-indigo-700">{state.display_name}</span>
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-lg flex-1 p-4 space-y-4">
        {error && (
          <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700">
            {error}
          </div>
        )}

        {state.room_status === "WAITING" && (
          <Card className="py-10 text-center space-y-4">
            <div className="flex justify-center">
              <AvatarRenderer config={state.avatar} size={96} alt={state.display_name} />
            </div>
            <div>
              <Badge tone="indigo">{state.archetype.replace(/_/g, " ")}</Badge>
              <h1 className="mt-2 text-2xl font-extrabold text-slate-900">
                You&apos;re in the Lobby!
              </h1>
              <p className="mt-1 text-sm text-slate-600">
                Watch the Host&apos;s screen. The game will begin shortly.
              </p>
            </div>
            <div>
              <Button size="sm" variant="secondary" onClick={() => setStudioOpen(true)}>
                <Sparkles className="h-3.5 w-3.5" />
                Customize Avatar
              </Button>
            </div>
          </Card>
        )}

        {state.room_status === "PAUSED" && (
          <Card className="py-10 text-center space-y-2">
            <h2 className="text-xl font-bold text-slate-900">Game Paused by Host</h2>
            <p className="text-sm text-slate-600">Please wait for the Host to resume.</p>
          </Card>
        )}

        {state.room_status === "ACTIVE" && state.current_question && (
          <Card className="p-5 space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                Question {state.current_question.question_number} of{" "}
                {state.current_question.total_questions}
              </span>
              {secondsLeft !== null && (
                <span className="inline-flex items-center gap-1 rounded-md bg-slate-900 px-2.5 py-1 font-mono text-sm font-bold text-white">
                  <Clock className="h-3.5 w-3.5" />
                  {secondsLeft}s
                </span>
              )}
            </div>

            {state.already_submitted || submittedCode ? (
              <div className="rounded-xl border border-emerald-200 bg-emerald-50 py-10 text-center space-y-2">
                <CheckCircle2 className="mx-auto h-10 w-10 text-emerald-600" />
                <p className="text-lg font-extrabold text-emerald-900">
                  {feedback || "Answer Submitted"}
                </p>
                <p className="text-xs text-emerald-700">
                  Wait for the Host to advance to the next question.
                </p>
              </div>
            ) : (
              <>
                <p className="text-center text-xs font-semibold text-slate-500">
                  Select the matching option code from the Host&apos;s screen:
                </p>
                <div className="grid grid-cols-2 gap-3">
                  {state.current_question.available_option_codes.map((code) => (
                    <button
                      key={code}
                      onClick={() => handleAnswer(code)}
                      className={`flex h-24 items-center justify-center rounded-2xl text-4xl font-black shadow-md active:scale-95 transition-transform ${
                        CODE_COLORS[code] || "bg-slate-800 text-white"
                      }`}
                    >
                      {code}
                    </button>
                  ))}
                </div>
              </>
            )}
          </Card>
        )}

        {/* Personal Archetype Gameplay Interface (Never shows other players' scores or leaderboard) */}
        {state.room_status !== "WAITING" && state.room_status !== "COMPLETED" && (
          <div className="space-y-3">
            <div className="flex items-center gap-2.5 px-1">
              <AvatarRenderer config={state.avatar} size={36} alt={state.display_name} />
              <span className="text-xs font-bold uppercase tracking-wider text-slate-600">
                {state.display_name} — {state.archetype.replace(/_/g, " ")}
              </span>
            </div>
            {state.archetype === "luck_speed" && (
              <LuckSpeedPlayerView
                state={state.personal_state}
                opponents={opponents}
                onAction={handleArchetypeAction}
              />
            )}
            {state.archetype === "sabotage" && (
              <SabotagePlayerView
                state={state.personal_state}
                opponents={opponents}
                onAction={handleArchetypeAction}
              />
            )}
            {state.archetype === "race" && (
              <RacePlayerView state={state.personal_state} onAction={handleArchetypeAction} />
            )}
            {state.archetype === "strategy_defense" && (
              <StrategyDefensePlayerView
                state={state.personal_state}
                onAction={handleArchetypeAction}
              />
            )}
            {state.archetype === "economy_idle" && (
              <EconomyIdlePlayerView
                state={state.personal_state}
                onAction={handleArchetypeAction}
              />
            )}
            {state.archetype === "mystery_escape" && (
              <MysteryEscapePlayerView
                state={state.personal_state}
                onAction={handleArchetypeAction}
              />
            )}
            {state.archetype === "survival_challenge" && (
              <SurvivalChallengePlayerView
                state={state.personal_state}
                onAction={handleArchetypeAction}
              />
            )}
            {state.archetype === "space_expedition" && (
              <SpaceExpeditionPlayerView
                state={state.personal_state}
                onAction={handleArchetypeAction}
              />
            )}
            {state.archetype === "last_player_standing" && (
              <LastPlayerStandingPlayerView
                state={state.personal_state}
                onAction={handleArchetypeAction}
              />
            )}
            {state.archetype === "team_quest" && (
              <TeamQuestPlayerView
                state={state.personal_state}
                onAction={handleArchetypeAction}
              />
            )}
          </div>
        )}

        {state.room_status === "COMPLETED" && (
          <Card className="p-8 text-center space-y-4">
            <h1 className="text-2xl font-extrabold text-slate-900">Match Complete!</h1>
            <p className="text-sm text-slate-600">
              Here is your personal summary for this ZRXPLAY session:
            </p>
            {state.personal_summary && (
              <div className="grid grid-cols-2 gap-3 text-left">
                <div className="rounded-lg bg-slate-50 p-3 border border-slate-200">
                  <p className="text-xs text-slate-500">Educational Score</p>
                  <p className="text-xl font-extrabold text-slate-900">
                    {state.personal_summary.educational_score}
                  </p>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 border border-slate-200">
                  <p className="text-xs text-slate-500">Mode Score</p>
                  <p className="text-xl font-extrabold text-indigo-700">
                    {state.personal_summary.game_score}
                  </p>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 border border-slate-200">
                  <p className="text-xs text-slate-500">Correct Answers</p>
                  <p className="text-xl font-extrabold text-emerald-700">
                    {state.personal_summary.correct_count} / {state.personal_summary.total_questions}
                  </p>
                </div>
                <div className="rounded-lg bg-indigo-50 p-3 border border-indigo-200">
                  <p className="text-xs text-indigo-700">Final Score</p>
                  <p className="text-xl font-extrabold text-indigo-900">
                    {state.personal_summary.final_score}
                  </p>
                </div>
              </div>
            )}
            <Link to="/join">
              <Button className="w-full mt-2">Join Another Room</Button>
            </Link>
          </Card>
        )}
      </main>
      {studioOpen && (
        <AvatarStudioModal
          initialConfig={state.avatar}
          unlockedIds={unlockedIds}
          onSave={handleSaveAvatar}
          onClose={() => setStudioOpen(false)}
        />
      )}
    </div>
  );
}
