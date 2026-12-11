import { useState } from "react";
import { Shield, Zap, Flame, RefreshCw } from "lucide-react";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Badge } from "../../components/ui/Badge";

interface Props {
  state: Record<string, any>;
  opponents: { participant_id: string; display_name: string }[];
  onAction: (action: string, payload?: Record<string, any>) => Promise<void>;
}

export function SabotagePlayerView({ state, opponents, onAction }: Props) {
  const [targetId, setTargetId] = useState("");
  const [busy, setBusy] = useState(false);

  const run = async (action: string, payload: Record<string, any> = {}) => {
    setBusy(true);
    try {
      await onAction(action, payload);
    } finally {
      setBusy(false);
    }
  };

  const energy = state.energy ?? 0;

  return (
    <Card className="space-y-4 bg-rose-50/40 border-rose-200">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs font-bold uppercase tracking-wider text-rose-800">
          Sabotage Command
        </span>
        <div className="flex items-center gap-2">
          {(state.shield_rounds ?? 0) > 0 && (
            <Badge tone="emerald">Shielded ({state.shield_rounds}r)</Badge>
          )}
          {(state.slowdown_rounds ?? 0) > 0 && <Badge tone="amber">Slowed</Badge>}
          <span className="inline-flex items-center gap-1 font-mono text-sm font-black text-indigo-700">
            <Zap className="h-4 w-4" /> {energy} Energy
          </span>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-2">
        <Button
          size="sm"
          variant="success"
          disabled={busy || energy < 30}
          onClick={() => run("activate_shield")}
        >
          <Shield className="h-3.5 w-3.5" />
          Shield (30)
        </Button>
        <Button
          size="sm"
          variant="secondary"
          disabled={busy || energy < 35}
          onClick={() => run("activate_counter")}
        >
          Counter (35)
        </Button>
        <Button
          size="sm"
          variant="secondary"
          disabled={busy || energy < 20}
          onClick={() => run("recover")}
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Recover (20)
        </Button>
      </div>

      <div className="flex items-center justify-between gap-2 text-xs">
        <span className="font-semibold text-slate-600">
          Alliance: <strong>{state.alliance ?? "Unaligned"}</strong>
        </span>
        <div className="flex gap-1">
          {["Vanguard", "Phantom", "Apex"].map((sq) => (
            <button
              key={sq}
              disabled={busy}
              onClick={() => run("join_alliance", { alliance: sq })}
              className={`rounded px-2 py-1 border font-semibold ${
                state.alliance === sq
                  ? "bg-indigo-600 text-white border-indigo-600"
                  : "bg-white text-slate-700 border-slate-300"
              }`}
            >
              {sq}
            </button>
          ))}
        </div>
      </div>

      {opponents.length > 0 && (
        <div className="space-y-2 border-t border-rose-200/70 pt-3">
          <select
            value={targetId}
            onChange={(e) => setTargetId(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium"
          >
            <option value="">Select opponent for tactical action...</option>
            {opponents.map((o) => (
              <option key={o.participant_id} value={o.participant_id}>
                {o.display_name}
              </option>
            ))}
          </select>
          <div className="grid grid-cols-3 gap-2">
            <Button
              size="sm"
              variant="danger"
              disabled={busy || !targetId || energy < 40}
              onClick={() => run("drain_resources", { target_participant_id: targetId })}
            >
              Drain (40)
            </Button>
            <Button
              size="sm"
              variant="danger"
              disabled={busy || !targetId || energy < 35}
              onClick={() => run("slowdown_production", { target_participant_id: targetId })}
            >
              Slow (35)
            </Button>
            <Button
              size="sm"
              variant="danger"
              disabled={busy || !targetId || energy < 70}
              onClick={() => run("shield_bypass", { target_participant_id: targetId })}
            >
              <Flame className="h-3 w-3" />
              Bypass (70)
            </Button>
          </div>
        </div>
      )}
    </Card>
  );
}
