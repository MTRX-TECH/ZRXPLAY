import { useState } from "react";
import { Factory } from "lucide-react";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Badge } from "../../components/ui/Badge";

interface Props {
  state: Record<string, any>;
  onAction: (action: string, payload?: Record<string, any>) => Promise<void>;
}

const UPGRADES = [
  { key: "espresso_unit", label: "Espresso Unit", baseCost: 80, desc: "+25/round" },
  { key: "roaster", label: "Roaster", baseCost: 150, desc: "+55/round" },
  { key: "automation", label: "Automation", baseCost: 250, desc: "+100/round" },
];

export function EconomyIdlePlayerView({ state, onAction }: Props) {
  const [busy, setBusy] = useState(false);

  const run = async (action: string, payload: Record<string, any> = {}) => {
    setBusy(true);
    try {
      await onAction(action, payload);
    } finally {
      setBusy(false);
    }
  };

  const coins = state.coins ?? 0;
  const upgrades = state.upgrades ?? {};
  const branchCost = 300 * (state.branches ?? 1);

  return (
    <Card className="space-y-4 bg-emerald-50/40 border-emerald-200">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs font-bold uppercase tracking-wider text-emerald-800 flex items-center gap-1.5">
          <Factory className="h-4 w-4" />
          Empire Builder ({state.theme ?? "cafe"} • {state.branches ?? 1}x)
        </span>
        <div className="flex items-center gap-2">
          <Badge tone="emerald">
            {coins} / {state.capacity_cap ?? 2500} Coins
          </Badge>
          <Badge tone="indigo">+{state.production_per_round ?? 30}/round</Badge>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-2">
        <Button
          size="sm"
          variant="secondary"
          disabled={busy || coins < branchCost}
          onClick={() => run("expand_branch")}
        >
          Expand Branch ({branchCost})
        </Button>
        <Button
          size="sm"
          variant="secondary"
          disabled={busy || coins < 100}
          onClick={() => run("invest")}
        >
          Market Invest (100)
        </Button>
      </div>

      <div className="grid gap-2">
        {UPGRADES.map((u) => {
          const level = upgrades[u.key] ?? 0;
          const cost = Math.floor(u.baseCost * Math.pow(1.4, level));
          return (
            <div
              key={u.key}
              className="flex items-center justify-between rounded-lg border border-emerald-200 bg-white px-3 py-2 text-xs"
            >
              <div>
                <p className="font-bold text-slate-900">
                  {u.label} (Lv.{level})
                </p>
                <p className="text-slate-500">{u.desc}</p>
              </div>
              <Button
                size="sm"
                disabled={busy || coins < cost}
                onClick={() => run("buy_upgrade", { upgrade_key: u.key })}
              >
                Buy ({cost})
              </Button>
            </div>
          );
        })}
      </div>

      {Array.isArray(state.achievements) && state.achievements.length > 0 && (
        <div className="flex flex-wrap gap-1.5 pt-1">
          {state.achievements.map((a: string) => (
            <Badge key={a} tone="amber">
              {a}
            </Badge>
          ))}
        </div>
      )}
    </Card>
  );
}
