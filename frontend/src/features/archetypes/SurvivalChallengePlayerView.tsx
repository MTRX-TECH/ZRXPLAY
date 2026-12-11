import { useState } from "react";
import { Tent } from "lucide-react";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Badge } from "../../components/ui/Badge";

interface Props {
  state: Record<string, any>;
  onAction: (action: string, payload?: Record<string, any>) => Promise<void>;
}

export function SurvivalChallengePlayerView({ state, onAction }: Props) {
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
    <Card className="space-y-3 bg-teal-50/40 border-teal-200">
      <div className="flex items-center justify-between">
        <span className="text-xs font-bold uppercase tracking-wider text-teal-800 flex items-center gap-1.5">
          <Tent className="h-4 w-4" />
          Survival Day {state.days_survived ?? 0} ({state.weather ?? "Clear"})
        </span>
        <Badge tone={state.health > 40 ? "emerald" : "rose"}>HP {state.health ?? 100}</Badge>
      </div>

      <div className="grid grid-cols-3 gap-2 text-center text-xs">
        <div className="rounded bg-white p-2 border border-teal-100">
          <p className="text-slate-500">Food</p>
          <p className="font-bold">{state.food ?? 0}</p>
        </div>
        <div className="rounded bg-white p-2 border border-teal-100">
          <p className="text-slate-500">Materials</p>
          <p className="font-bold">{state.materials ?? 0}</p>
        </div>
        <div className="rounded bg-white p-2 border border-teal-100">
          <p className="text-slate-500">Shelter</p>
          <p className="font-bold">Lv.{state.shelter ?? 1}</p>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-2">
        <Button
          size="sm"
          variant="success"
          disabled={busy || !state.alive || (state.food ?? 0) < 20}
          onClick={() => run("eat_food")}
        >
          Eat Food (20)
        </Button>
        <Button
          size="sm"
          variant="secondary"
          disabled={busy || !state.alive || (state.materials ?? 0) < 30}
          onClick={() => run("upgrade_shelter")}
        >
          Upgrade Shelter (30)
        </Button>
      </div>
    </Card>
  );
}
