import { useState } from "react";
import { Users, CheckCircle } from "lucide-react";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Badge } from "../../components/ui/Badge";

interface Props {
  state: Record<string, any>;
  onAction: (action: string, payload?: Record<string, any>) => Promise<void>;
}

export function TeamQuestPlayerView({ state, onAction }: Props) {
  const [busy, setBusy] = useState(false);

  const run = async (action: string, payload: Record<string, any> = {}) => {
    setBusy(true);
    try {
      await onAction(action, payload);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card className="space-y-3 bg-indigo-50/40 border-indigo-200">
      <div className="flex items-center justify-between">
        <span className="text-xs font-bold uppercase tracking-wider text-indigo-800 flex items-center gap-1.5">
          <Users className="h-4 w-4" />
          Team {state.team ?? "Crimson"}
        </span>
        <Badge tone="emerald">Missions: {state.missions_completed ?? 0}</Badge>
      </div>

      <div className="flex gap-1.5">
        {["Crimson", "Cobalt", "Emerald"].map((team) => (
          <button
            key={team}
            disabled={busy}
            onClick={() => run("join_team", { team })}
            className={`flex-1 rounded py-1 text-xs font-semibold border ${
              state.team === team
                ? "bg-indigo-600 text-white border-indigo-600"
                : "bg-white text-slate-700 border-slate-300"
            }`}
          >
            {team}
          </button>
        ))}
      </div>

      <div className="flex items-center justify-between text-xs font-semibold text-slate-700">
        <span>Quest Progress: {state.coop_progress ?? 0}%</span>
        <span>Resources: {state.team_resources ?? 0}</span>
      </div>

      <Button
        size="sm"
        className="w-full"
        disabled={busy || (state.coop_progress ?? 0) < 60}
        onClick={() => run("complete_mission")}
      >
        <CheckCircle className="h-3.5 w-3.5" />
        Complete Co-op Mission (60% Progress)
      </Button>
    </Card>
  );
}
