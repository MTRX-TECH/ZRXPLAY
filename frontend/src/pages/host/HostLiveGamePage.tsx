import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Play, Pause, SkipForward, Square, UserX, Eye, EyeOff, Users, Trophy } from "lucide-react";
import { HostLayout } from "../../layouts/HostLayout";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Badge } from "../../components/ui/Badge";
import { AvatarRenderer } from "../../components/avatar/AvatarRenderer";
import { LeaderboardPodium } from "../../components/leaderboard/LeaderboardPodium";
import { api, getAccessToken } from "../../services/api";
import { connectRoomWebSocket } from "../../services/ws";
import { useScreenGuard } from "../../hooks/useScreenGuard";
import { HostRoomView } from "../../types";

export function HostLiveGamePage() {
  const { roomId } = useParams<{ roomId: string }>();
  const [room, setRoom] = useState<HostRoomView | null>(null);
  const [showCorrect, setShowCorrect] = useState(false);
  const [secondsLeft, setSecondsLeft] = useState<number | null>(null);
  const [wsConnected, setWsConnected] = useState(false);
  const [displayedLeaderboard, setDisplayedLeaderboard] = useState<HostRoomView["leaderboard"]>(
    []
  );
  const revealedRoundRef = useRef<string | null>(null);
  useScreenGuard(true);

  const fetchRoom = async () => {
    if (!roomId) return;
    const data = await api.get<HostRoomView>(`/rooms/${roomId}`);
    setRoom(data);
  };

  useEffect(() => {
    fetchRoom();
  }, [roomId]);

  useEffect(() => {
    if (!roomId) return;
    const disconnect = connectRoomWebSocket(
      roomId,
      { token: getAccessToken() },
      (event, data) => {
        setRoom((prev) => {
          if (!prev) return prev;
          if (event === "room.player_joined" && data?.participant_id) {
            if (prev.participants.some((p) => p.id === data.participant_id)) return prev;
            const nextParticipants = [
              ...prev.participants,
              {
                id: data.participant_id,
                display_name: data.display_name,
                is_connected: true,
                joined_at: new Date().toISOString(),
                avatar: data.avatar,
              },
            ];
            return {
              ...prev,
              participants: nextParticipants,
              participant_count: nextParticipants.length,
            };
          }
          if (event === "room.player_left" && data?.participant_id) {
            const nextParticipants = prev.participants.filter((p) => p.id !== data.participant_id);
            return {
              ...prev,
              participants: nextParticipants,
              participant_count: nextParticipants.length,
            };
          }
          if (event === "question.host_view" && data) {
            return {
              ...prev,
              status: "ACTIVE",
              current_question_index: data.question_index ?? prev.current_question_index,
              current_question: data,
              question_stats: {
                submitted_count: 0,
                total_players: prev.participant_count,
                correct_count: 0,
                incorrect_count: 0,
                option_counts: {},
              },
            };
          }
          if (event === "answer.player_submitted" && data) {
            const stats = prev.question_stats || {
              submitted_count: 0,
              total_players: prev.participant_count,
              correct_count: 0,
              incorrect_count: 0,
              option_counts: {},
            };
            const code = data.submitted_option_code as string | undefined;
            const nextCounts = { ...stats.option_counts };
            if (code) nextCounts[code] = (nextCounts[code] || 0) + 1;
            return {
              ...prev,
              question_stats: {
                ...stats,
                submitted_count: stats.submitted_count + 1,
                correct_count: stats.correct_count + (data.is_correct ? 1 : 0),
                incorrect_count: stats.incorrect_count + (data.is_correct ? 0 : 1),
                option_counts: nextCounts,
              },
            };
          }
          if (event === "leaderboard.updated" && Array.isArray(data?.leaderboard)) {
            const avatarById = new Map(
              prev.leaderboard.map((e) => [e.participant_id, e.avatar])
            );
            prev.participants.forEach((p) => {
              if (p.avatar && !avatarById.has(p.id)) avatarById.set(p.id, p.avatar);
            });
            const merged = data.leaderboard.map((e: any) => ({
              ...e,
              avatar: e.avatar || avatarById.get(e.participant_id),
            }));
            return { ...prev, leaderboard: merged };
          }
          if (event === "avatar:updated" && data?.participant_id) {
            return {
              ...prev,
              participants: prev.participants.map((p) =>
                p.id === data.participant_id ? { ...p, avatar: data.avatar } : p
              ),
              leaderboard: prev.leaderboard.map((e) =>
                e.participant_id === data.participant_id ? { ...e, avatar: data.avatar } : e
              ),
            };
          }
          if (event === "game.paused") return { ...prev, status: "PAUSED" };
          if (event === "game.resumed" || event === "game.started") {
            return { ...prev, status: "ACTIVE" };
          }
          if (event === "game.completed") {
            return {
              ...prev,
              status: "COMPLETED",
              leaderboard: Array.isArray(data?.leaderboard) ? data.leaderboard : prev.leaderboard,
            };
          }
          return prev;
        });
      },
      setWsConnected
    );
    return disconnect;
  }, [roomId]);

  useEffect(() => {
    // Hide correct answer whenever a new question round starts
    setShowCorrect(false);
    revealedRoundRef.current = null;
  }, [room?.current_question?.round_id]);

  useEffect(() => {
    if (!room) return;
    if (
      room.status !== "ACTIVE" ||
      showCorrect ||
      secondsLeft === 0 ||
      displayedLeaderboard.length === 0
    ) {
      setDisplayedLeaderboard(room.leaderboard);
    }
  }, [room, showCorrect, secondsLeft]);

  useEffect(() => {
    if (!room?.current_question?.deadline_at || room.status !== "ACTIVE") {
      setSecondsLeft(null);
      return;
    }
    const roundId = room.current_question.round_id;
    const updateTimer = () => {
      const diff = Math.max(
        0,
        Math.ceil((new Date(room.current_question!.deadline_at).getTime() - Date.now()) / 1000)
      );
      setSecondsLeft(diff);
      if (diff === 0 && revealedRoundRef.current !== roundId) {
        revealedRoundRef.current = roundId;
        setShowCorrect(true);
        fetchRoom();
      }
    };
    updateTimer();
    const id = window.setInterval(updateTimer, 500);
    return () => clearInterval(id);
  }, [room?.current_question?.deadline_at, room?.current_question?.round_id, room?.status]);

  if (!room) {
    return (
      <HostLayout>
        <p className="text-sm text-slate-500">Loading Host room...</p>
      </HostLayout>
    );
  }

  const runControl = async (action: "start" | "pause" | "resume" | "advance" | "end") => {
    const updated = await api.post<HostRoomView>(`/rooms/${room.id}/${action}`);
    setRoom(updated);
  };

  const removePlayer = async (participantId: string) => {
    await api.post(`/rooms/${room.id}/remove-player`, { participant_id: participantId });
    fetchRoom();
  };

  return (
    <HostLayout>
      <div data-nosnippet className="space-y-6 zrx-no-select">
        {/* Top Control Bar */}
        <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl bg-slate-900 p-5 text-white shadow-sm">
          <div>
            <div className="flex items-center gap-3">
              <span className="text-xs font-bold uppercase tracking-widest text-indigo-300">
                {room.archetype.replace("_", " ")}
              </span>
              <Badge tone={wsConnected ? "emerald" : "amber"}>
                {wsConnected ? "Live Sync" : "Reconnecting"}
              </Badge>
              <Badge tone="indigo">{room.status}</Badge>
            </div>
            <h1 className="mt-1 text-xl font-extrabold">{room.quiz_title}</h1>
          </div>

          <div className="flex items-center gap-6">
            <div className="text-center">
              <p className="text-[11px] uppercase tracking-wider text-slate-400">Room PIN</p>
              <p className="font-mono text-3xl font-black tracking-widest text-amber-400">
                {room.pin_code}
              </p>
            </div>
            <div className="text-center">
              <p className="text-[11px] uppercase tracking-wider text-slate-400">Players</p>
              <p className="text-2xl font-extrabold">{room.participant_count}</p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {room.status === "WAITING" && (
              <Button
                variant="success"
                onClick={() => runControl("start")}
                disabled={room.participant_count === 0}
              >
                <Play className="h-4 w-4" />
                Start Game
              </Button>
            )}
            {room.status === "ACTIVE" && (
              <>
                <Button variant="secondary" onClick={() => runControl("pause")}>
                  <Pause className="h-4 w-4" />
                  Pause
                </Button>
                <Button onClick={() => runControl("advance")}>
                  <SkipForward className="h-4 w-4" />
                  Next Question
                </Button>
                <Button variant="danger" onClick={() => runControl("end")}>
                  <Square className="h-4 w-4" />
                  End Game
                </Button>
              </>
            )}
            {room.status === "PAUSED" && (
              <>
                <Button variant="success" onClick={() => runControl("resume")}>
                  <Play className="h-4 w-4" />
                  Resume
                </Button>
                <Button variant="danger" onClick={() => runControl("end")}>
                  <Square className="h-4 w-4" />
                  End Game
                </Button>
              </>
            )}
            {room.status === "COMPLETED" && (
              <Link to={`/host/rooms/${room.id}/report`}>
                <Button>View Full Report</Button>
              </Link>
            )}
          </div>
        </div>

        <div className="grid gap-6 lg:grid-cols-3">
          {/* Main Question / Lobby Panel */}
          <div className="lg:col-span-2 space-y-6">
            {room.status === "WAITING" && (
              <Card className="p-6">
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
                    <Users className="h-5 w-5 text-indigo-600" />
                    Waiting Room ({room.participant_count} joined)
                  </h2>
                  <span className="text-xs text-slate-500">
                    Share PIN <strong className="font-mono">{room.pin_code}</strong> with players
                  </span>
                </div>
                {room.participants.length === 0 ? (
                  <p className="py-8 text-center text-sm text-slate-500">
                    Waiting for players to join...
                  </p>
                ) : (
                  <div className="flex flex-wrap gap-2">
                    {room.participants.map((p) => (
                      <div
                        key={p.id}
                        className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-sm font-medium"
                      >
                        <AvatarRenderer config={p.avatar} size={28} alt={p.display_name} />
                        <span>{p.display_name}</span>
                        <button
                          onClick={() => removePlayer(p.id)}
                          title="Remove player"
                          className="text-slate-400 hover:text-rose-600"
                        >
                          <UserX className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </Card>
            )}

            {room.current_question && (room.status === "ACTIVE" || room.status === "PAUSED") && (
              <Card className="p-6 space-y-5">
                <div className="flex items-center justify-between">
                  <Badge tone="indigo">
                    Question {room.current_question.question_number} of{" "}
                    {room.current_question.total_questions}
                  </Badge>
                  <div className="flex items-center gap-3">
                    <button
                      onClick={() => setShowCorrect((s) => !s)}
                      className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-slate-900"
                    >
                      {showCorrect ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                      {showCorrect ? "Hide Answer Key" : "Show Answer Key"}
                    </button>
                    {secondsLeft !== null && (
                      <span className="rounded-lg bg-slate-900 px-3 py-1 font-mono text-lg font-bold text-white">
                        {secondsLeft}s
                      </span>
                    )}
                  </div>
                </div>

                <h2 className="text-2xl font-bold text-slate-900 leading-snug">
                  {room.current_question.question_text}
                </h2>

                <div className="grid gap-3 sm:grid-cols-2">
                  {room.current_question.options.map((opt) => {
                    const isCorrect =
                      showCorrect && opt.code === room.current_question?.correct_option_code;
                    const count = room.question_stats?.option_counts[opt.code] || 0;
                    return (
                      <div
                        key={opt.code}
                        className={`flex items-center justify-between rounded-xl border p-4 ${
                          isCorrect
                            ? "border-emerald-500 bg-emerald-50"
                            : "border-slate-200 bg-slate-50"
                        }`}
                      >
                        <div className="flex items-center gap-3">
                          <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-slate-900 text-sm font-black text-white">
                            {opt.code}
                          </span>
                          <span className="font-semibold text-slate-900">{opt.text}</span>
                        </div>
                        <span className="text-xs font-bold text-slate-500">{count}</span>
                      </div>
                    );
                  })}
                </div>

                {room.question_stats && (
                  <div className="flex items-center justify-between border-t border-slate-100 pt-3 text-xs font-medium text-slate-600">
                    <span>
                      Submitted: {room.question_stats.submitted_count} /{" "}
                      {room.question_stats.total_players}
                    </span>
                    <span className="text-emerald-700">
                      Correct: {room.question_stats.correct_count} | Incorrect:{" "}
                      {room.question_stats.incorrect_count}
                    </span>
                  </div>
                )}
              </Card>
            )}

            {room.status === "COMPLETED" && (
              <Card className="p-8 text-center">
                <h2 className="text-2xl font-extrabold text-slate-900">Match Completed</h2>
                <p className="mt-2 text-sm text-slate-600">
                  Final results have been persisted. Review the Host Leaderboard or open the full report.
                </p>
              </Card>
            )}
          </div>

          {/* Host-Only Live Leaderboard */}
          <Card className="p-5">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
                <Trophy className="h-4 w-4 text-amber-500" />
                Host Leaderboard (Host-Only)
              </h2>
              {room.status === "ACTIVE" && !showCorrect && (
                <Badge tone="amber">Updates at 0s</Badge>
              )}
            </div>
            <LeaderboardPodium
              entries={displayedLeaderboard}
              showPodium={room.status === "COMPLETED" || displayedLeaderboard.length >= 3}
            />
          </Card>
        </div>
      </div>
    </HostLayout>
  );
}
