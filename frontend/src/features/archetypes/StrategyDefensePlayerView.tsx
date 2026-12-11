import { useState } from "react";
import { Castle, ArrowUpCircle } from "lucide-react";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Badge } from "../../components/ui/Badge";

interface Props {
  state: Record<string, any>;
  onAction: (action: string, payload?: Record<string, any>) => Promise<void>;
}

export function StrategyDefensePlayerView({ state, onAction }: Props) {
  const [busy, setBusy] = useState(false);

  const run = async (action: string, payload: Record<string, any> = {}) => {
    setBusy(true);
    try {
      await onAction(action, payload);
    } finally {
      setBusy(false);
    }
  };

  const resources = state.resources ?? 0;
  const towers: { slot: number; type: string; level: number; damage: number }[] =
    state.towers ?? [];

  return (
    <Card className="space-y-4 bg-slate-50 border-slate-200">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs font-bold uppercase tracking-wider text-slate-700 flex items-center gap-1.5">
          <Castle className="h-4 w-4 text-indigo-600" />
          Defense Grid (Wave {state.wave ?? 0})
        </span>
        <div className="flex items-center gap-2 text-xs font-bold">
          <Badge tone={state.base_hp > 40 ? "emerald" : "rose"}>HP: {state.base_hp ?? 100}</Badge>
          <Badge tone="indigo">Credits: {resources}</Badge>
        </div>
      </div>

      {state.game_over ? (
        <p className="text-sm font-bold text-rose-600">Base fallen! Keep answering for quiz points.</p>
      ) : (
        <>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            <Button
              size="sm"
              variant="secondary"
              disabled={busy || resources < 60 || towers.length >= 6}
              onClick={() => run("build_tower", { tower_type: "pulse" })}
            >
              Pulse (60)
            </Button>
            <Button
              size="sm"
              variant="secondary"
              disabled={busy || resources < 80 || towers.length >= 6}
              onClick={() => run("build_tower", { tower_type: "frost" })}
            >
              Frost (80)
            </Button>
            <Button
              size="sm"
              variant="secondary"
              disabled={busy || resources < 90 || towers.length >= 6}
              onClick={() => run("build_tower", { tower_type: "laser" })}
            >
              Laser (90)
            </Button>
            <Button
              size="sm"
              variant="secondary"
              disabled={busy || resources < 120 || towers.length >= 6}
              onClick={() => run("build_tower", { tower_type: "cannon" })}
            >
              Cannon (120)
            </Button>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <Button
              size="sm"
              variant="primary"
              disabled={busy || resources < 60 || state.overcharge_active}
              onClick={() => run("overcharge")}
            >
              {state.overcharge_active ? "Overcharged (2x)" : "Overcharge (60)"}
            </Button>
            <Button
              size="sm"
              variant="success"
              disabled={busy || resources < 50 || (state.base_hp ?? 100) >= 100}
              onClick={() => run("repair_base")}
            >
              Repair Base +25 (50)
            </Button>
          </div>

          {towers.length > 0 && (
            <div className="grid grid-cols-2 gap-2">
              {towers.map((t) => {
                const upCost = 50 * t.level;
                return (
                  <div
                    key={t.slot}
                    className="flex items-center justify-between rounded-lg border border-slate-200 bg-white px-2.5 py-2 text-xs"
                  >
                    <div>
                      <p className="font-bold capitalize">
                        {t.type} Lv.{t.level}
                      </p>
                      <p className="text-slate-500">DMG {t.damage}</p>
                    </div>
                    <Button
                      size="sm"
                      variant="ghost"
                      disabled={busy || resources < upCost}
                      onClick={() => run("upgrade_tower", { slot: t.slot })}
                    >
                      <ArrowUpCircle className="h-3.5 w-3.5" />
                      {upCost}
                    </Button>
                  </div>
                );
              })}
            </div>
          )}
        </>
      )}
    </Card>
  );
}
