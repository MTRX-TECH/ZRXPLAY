import { useState } from "react";
import { Flag, Flame } from "lucide-react";
import { Card } from "../../components/ui/Card";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";

interface Props {
  state: Record<string, any>;
  onAction: (action: string, payload?: Record<string, any>) => Promise<void>;
}

export function RacePlayerView({ state, onAction }: Props) {
  const [busy, setBusy] = useState(false);
  const distance = state.distance ?? 0;
  const trackLength = state.track_length ?? 1000;
  const pct = Math.min(100, Math.round((distance / Math.max(1, trackLength)) * 100));

  const useNitro = async () => {
    setBusy(true);
    try {
      await onAction("use_nitro");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card className="space-y-3 bg-indigo-50/40 border-indigo-200">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs font-bold uppercase tracking-wider text-indigo-800 flex items-center gap-1.5">
          <Flag className="h-4 w-4" />
          {state.track_name ?? "Neon Circuit"} • {state.league ?? "Rookie"}
        </span>
        {state.finished ? (
          <Badge tone="emerald">Finished!</Badge>
        ) : (
          <span className="font-mono text-sm font-bold text-indigo-700">
            {distance}m / {trackLength}m ({pct}%)
          </span>
        )}
      </div>

      <div className="h-5 w-full overflow-hidden rounded-full bg-slate-200">
        <div
          className="h-full rounded-full bg-indigo-600 transition-all duration-500"
          style={{ width: `${pct}%` }}
        />
      </div>

      <div className="flex items-center justify-between gap-2">
        <p className="text-xs text-slate-600">
          {state.last_event ?? "Ready"} (+{state.last_move ?? 0}m)
        </p>
        <Button
          size="sm"
          variant="primary"
          disabled={busy || (state.nitro_charges ?? 0) <= 0 || state.finished}
          onClick={useNitro}
        >
          <Flame className="h-3.5 w-3.5" />
          Nitro ({state.nitro_charges ?? 0})
        </Button>
      </div>
    </Card>
  );
}
