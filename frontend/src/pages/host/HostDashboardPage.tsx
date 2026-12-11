import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { PlusCircle, BookOpen, Play, BarChart3 } from "lucide-react";
import { HostLayout } from "../../layouts/HostLayout";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Badge } from "../../components/ui/Badge";
import { api } from "../../services/api";
import { Quiz } from "../../types";

interface RoomSummary {
  id: string;
  pin_code: string;
  quiz_title: string;
  archetype: string;
  status: string;
  participant_count: number;
  created_at: string;
}

export function HostDashboardPage() {
  const [quizzes, setQuizzes] = useState<Quiz[]>([]);
  const [rooms, setRooms] = useState<RoomSummary[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.get<Quiz[]>("/quizzes"), api.get<RoomSummary[]>("/rooms")])
      .then(([q, r]) => {
        setQuizzes(q);
        setRooms(r);
      })
      .finally(() => setLoading(false));
  }, []);

  return (
    <HostLayout>
      <div className="flex flex-col gap-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-extrabold text-slate-900">Host Dashboard</h1>
            <p className="text-sm text-slate-600">
              Manage your quizzes, launch live rooms, and inspect match reports.
            </p>
          </div>
          <div className="flex gap-3">
            <Link to="/host/studio">
              <Button variant="secondary">
                <BookOpen className="h-4 w-4" />
                Open Quiz Studio
              </Button>
            </Link>
            <Link to="/host/rooms/new">
              <Button>
                <PlusCircle className="h-4 w-4" />
                Create Game Room
              </Button>
            </Link>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <Card>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Your Quizzes
            </p>
            <p className="mt-2 text-3xl font-extrabold text-slate-900">{quizzes.length}</p>
          </Card>
          <Card>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Published Quizzes
            </p>
            <p className="mt-2 text-3xl font-extrabold text-indigo-600">
              {quizzes.filter((q) => q.status === "published").length}
            </p>
          </Card>
          <Card>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Hosted Rooms
            </p>
            <p className="mt-2 text-3xl font-extrabold text-emerald-600">{rooms.length}</p>
          </Card>
        </div>

        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-lg font-bold text-slate-900">Recent Quizzes</h2>
              <Link to="/host/studio" className="text-xs font-semibold text-indigo-600 hover:underline">
                Manage all
              </Link>
            </div>
            {loading ? (
              <p className="text-sm text-slate-500">Loading...</p>
            ) : quizzes.length === 0 ? (
              <p className="text-sm text-slate-500">
                No quizzes yet. Create your first quiz in the Quiz Studio.
              </p>
            ) : (
              <div className="divide-y divide-slate-100">
                {quizzes.slice(0, 5).map((q) => (
                  <div key={q.id} className="flex items-center justify-between py-3">
                    <div>
                      <p className="font-semibold text-slate-900">{q.title}</p>
                      <p className="text-xs text-slate-500">
                        {q.question_count} questions • {q.subject}
                      </p>
                    </div>
                    <Badge tone={q.status === "published" ? "emerald" : "slate"}>
                      {q.status}
                    </Badge>
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card>
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-lg font-bold text-slate-900">Recent Game Rooms</h2>
              <Link to="/host/rooms/new" className="text-xs font-semibold text-indigo-600 hover:underline">
                New room
              </Link>
            </div>
            {loading ? (
              <p className="text-sm text-slate-500">Loading...</p>
            ) : rooms.length === 0 ? (
              <p className="text-sm text-slate-500">No rooms hosted yet.</p>
            ) : (
              <div className="divide-y divide-slate-100">
                {rooms.slice(0, 6).map((r) => (
                  <div key={r.id} className="flex items-center justify-between py-3">
                    <div>
                      <p className="font-semibold text-slate-900">
                        {r.quiz_title}{" "}
                        <span className="ml-1 font-mono text-xs text-indigo-600">
                          PIN {r.pin_code}
                        </span>
                      </p>
                      <p className="text-xs text-slate-500">
                        {r.archetype} • {r.participant_count} players
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge tone={r.status === "COMPLETED" ? "slate" : "indigo"}>
                        {r.status}
                      </Badge>
                      {r.status === "COMPLETED" ? (
                        <Link to={`/host/rooms/${r.id}/report`}>
                          <Button size="sm" variant="secondary">
                            <BarChart3 className="h-3.5 w-3.5" />
                            Report
                          </Button>
                        </Link>
                      ) : (
                        <Link to={`/host/rooms/${r.id}`}>
                          <Button size="sm">
                            <Play className="h-3.5 w-3.5" />
                            Control
                          </Button>
                        </Link>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      </div>
    </HostLayout>
  );
}
