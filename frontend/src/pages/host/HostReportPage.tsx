import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { HostLayout } from "../../layouts/HostLayout";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { LeaderboardPodium } from "../../components/leaderboard/LeaderboardPodium";
import { api } from "../../services/api";
import { LeaderboardEntry } from "../../types";

interface HostReport {
  room_id: string;
  quiz_title: string;
  archetype: string;
  status: string;
  leaderboard: LeaderboardEntry[];
  question_breakdown: {
    question_number: number;
    question_text: string;
    correct_option_code: string;
    total_responses: number;
    correct_responses: number;
    accuracy_pct: number;
  }[];
}

export function HostReportPage() {
  const { roomId } = useParams<{ roomId: string }>();
  const [report, setReport] = useState<HostReport | null>(null);

  useEffect(() => {
    if (roomId) {
      api.get<HostReport>(`/rooms/${roomId}/host-report`).then(setReport);
    }
  }, [roomId]);

  if (!report) {
    return (
      <HostLayout>
        <p className="text-sm text-slate-500">Loading match report...</p>
      </HostLayout>
    );
  }

  return (
    <HostLayout>
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-extrabold text-slate-900">{report.quiz_title}</h1>
            <p className="text-sm text-slate-600">
              Final Host Report • Mode: {report.archetype} • Status: {report.status}
            </p>
          </div>
          <Link to="/host">
            <Button variant="secondary">Back to Dashboard</Button>
          </Link>
        </div>

        <Card>
          <h2 className="mb-4 text-lg font-bold text-slate-900">Final Standings &amp; Top-3 Podium</h2>
          <LeaderboardPodium entries={report.leaderboard} showPodium={true} />
        </Card>

        <Card>
          <h2 className="mb-4 text-lg font-bold text-slate-900">Question Accuracy Breakdown</h2>
          <div className="space-y-3">
            {report.question_breakdown.map((q) => (
              <div
                key={q.question_number}
                className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 p-3"
              >
                <div>
                  <p className="text-sm font-bold text-slate-900">
                    Q{q.question_number}: {q.question_text}
                  </p>
                  <p className="text-xs text-slate-500">
                    Correct Option: {q.correct_option_code} • {q.correct_responses} /{" "}
                    {q.total_responses} correct
                  </p>
                </div>
                <span className="font-mono text-sm font-bold text-emerald-700">
                  {q.accuracy_pct}%
                </span>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </HostLayout>
  );
}
