import { useState } from "react";
import { Rocket } from "lucide-react";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Badge } from "../../components/ui/Badge";

interface Props {
  state: Record<string, any>;
  onAction: (action: string, payload?: Record<string, any>) => Promise<void>;
}

export function SpaceExpeditionPlayerView({ state, onAction }: Props) {
  const [busy, setBusy] = useState(false);

  const run = async (action: string) => {
    setBusy(true);
    try {
      await onAction(action);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card className="space-y-3 bg-sky-50/40 border-sky-200">
      <div className="flex items-center justify-between">
        <span className="text-xs font-bold uppercase tracking-wider text-sky-900 flex items-center gap-1.5">
          <Rocket className="h-4 w-4" />
          {state.current_planet ?? "Orbital Dock"}
        </span>
        <Badge tone="indigo">Fuel: {state.fuel ?? 0}</Badge>
      </div>

      <div className="flex items-center justify-between text-xs font-semibold text-slate-700">
        <span>Planets Explored: {state.planets_explored ?? 0}</span>
        <span>Research: {state.research_points ?? 0} pts</span>
      </div>

      <div className="grid grid-cols-2 gap-2">
        <Button
          size="sm"
          disabled={busy || (state.fuel ?? 0) < 50}
          onClick={() => run("warp_jump")}
        >
          Warp Jump (50 Fuel)
        </Button>
        <Button
          size="sm"
          variant="secondary"
          disabled={busy || (state.fuel ?? 0) < 20}
          onClick={() => run("scan_planet")}
        >
          Scan Planet (20 Fuel)
        </Button>
      </div>
    </Card>
  );
}
