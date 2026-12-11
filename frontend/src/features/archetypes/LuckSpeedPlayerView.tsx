import { useState } from "react";
import { Coins, Gem, Sparkles, Swords } from "lucide-react";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Badge } from "../../components/ui/Badge";

interface Props {
  state: Record<string, any>;
  opponents: { participant_id: string; display_name: string }[];
  onAction: (action: string, payload?: Record<string, any>) => Promise<void>;
}

export function LuckSpeedPlayerView({ state, opponents, onAction }: Props) {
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

  const pendingChests = state.pending_chests ?? 0;
  const reveal = state.last_chest_reveal as
    | {
        chosen_slot: number;
        reward_name: string;
        gold_awarded: number;
        steal_charge_awarded: boolean;
        all_slots: { name: string; gold: number; steal_charge: boolean }[];
      }
    | null
    | undefined;

  return (
    <Card className="space-y-4 bg-amber-50/50 border-amber-200">
      <div className="flex items-center justify-between">
        <span className="text-xs font-bold uppercase tracking-wider text-amber-800">
          Luck &amp; Speed Vault
        </span>
        <div className="flex items-center gap-1.5 font-mono text-lg font-black text-amber-700">
          <Coins className="h-5 w-5" />
          {state.gold ?? 0} Gold
        </div>
      </div>

      {/* 3 Hidden Treasures Picker */}
      {pendingChests > 0 && (
        <div className="rounded-xl border border-amber-300 bg-white p-4 space-y-3">
          <div className="flex items-center justify-between">
            <p className="text-xs font-extrabold uppercase tracking-wider text-amber-800 flex items-center gap-1.5">
              <Sparkles className="h-4 w-4 text-amber-500" />
              Choose 1 of 3 Hidden Treasures ({pendingChests} left)
            </p>
          </div>
          <div className="grid grid-cols-3 gap-2.5">
            {[0, 1, 2].map((slot) => (
              <button
                key={slot}
                disabled={busy}
                onClick={() => run("open_chest", { slot })}
                className="flex flex-col items-center justify-center gap-1.5 rounded-xl border-2 border-amber-400 bg-gradient-to-b from-amber-100 to-amber-200 py-4 px-2 text-amber-950 font-bold shadow-sm hover:from-amber-200 hover:to-amber-300 active:scale-95 transition-all disabled:opacity-50"
              >
                <Gem className="h-7 w-7 text-amber-700" />
                <span className="text-xs">Treasure {slot + 1}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Last 3-Chest Reveal */}
      {reveal && (
        <div className="rounded-lg border border-amber-200 bg-white p-3 space-y-2">
          <div className="flex items-center justify-between text-xs">
            <span className="font-bold text-slate-800">
              You opened: <span className="text-amber-700">{reveal.reward_name}</span> (+
              {reveal.gold_awarded} Gold)
            </span>
            {reveal.steal_charge_awarded && <Badge tone="rose">+1 Steal Charge</Badge>}
          </div>
          <div className="grid grid-cols-3 gap-1.5 text-[11px]">
            {reveal.all_slots.map((item, idx) => (
              <div
                key={idx}
                className={`rounded p-1.5 text-center border ${
                  idx === reveal.chosen_slot
                    ? "border-amber-500 bg-amber-50 font-bold text-amber-900"
                    : "border-slate-200 bg-slate-50 text-slate-500"
                }`}
              >
                <p className="truncate">{item.name}</p>
                <p>+{item.gold}g</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Steal, Protect & Risk-Reward */}
      <div className="rounded-lg bg-white p-3 border border-amber-200 space-y-2.5">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
          <span className="font-semibold text-slate-600">
            Lucky Streak: <strong className="text-amber-700">{state.lucky_streak ?? 0}</strong>
          </span>
          {(state.protected_rounds ?? 0) > 0 && (
            <Badge tone="emerald">Protected ({state.protected_rounds}r)</Badge>
          )}
          <span className="font-semibold text-slate-600">
            Steal Charges: <strong>{state.steal_charges ?? 0}</strong>
          </span>
        </div>
        <div className="grid grid-cols-2 gap-2">
          <Button
            size="sm"
            variant="secondary"
            disabled={busy || (state.gold ?? 0) < 50}
            onClick={() => run("protect_gold")}
          >
            Protect Gold (50g)
          </Button>
          <Button
            size="sm"
            variant="secondary"
            disabled={busy || (state.gold ?? 0) < 100}
            onClick={() => run("risk_gamble")}
          >
            50/50 Gamble (100g)
          </Button>
        </div>
        {opponents.length > 0 && (
          <select
            value={targetId}
            onChange={(e) => setTargetId(e.target.value)}
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-xs"
          >
            <option value="">Select target opponent...</option>
            {opponents.map((o) => (
              <option key={o.participant_id} value={o.participant_id}>
                {o.display_name}
              </option>
            ))}
          </select>
        )}
        <Button
          size="sm"
          variant="danger"
          className="w-full"
          disabled={busy || (state.steal_charges ?? 0) <= 0 || !targetId}
          onClick={() => run("steal_gold", { target_participant_id: targetId })}
        >
          <Swords className="h-3.5 w-3.5" />
          Steal Gold
        </Button>
      </div>
    </Card>
  );
}
