import { useState } from "react";
import { HeartPulse, ShieldCheck } from "lucide-react";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Badge } from "../../components/ui/Badge";

interface Props {
  state: Record<string, any>;
  onAction: (action: string, payload?: Record<string, any>) => Promise<void>;
}

export function LastPlayerStandingPlayerView({ state, onAction }: Props) {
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
    <Card className="space-y-3 bg-rose-50/40 border-rose-200">
      <div className="flex items-center justify-between">
        <span className="text-xs font-bold uppercase tracking-wider text-rose-800 flex items-center gap-1.5">
          <HeartPulse className="h-4 w-4" />
          Last Player Standing
        </span>
        <Badge tone={state.eliminated ? "rose" : "emerald"}>
          {state.eliminated ? "Eliminated (Comeback Active)" : `${state.lives ?? 3} Lives`}
        </Badge>
      </div>

      <div className="flex items-center justify-between text-xs font-semibold text-slate-700">
        <span>Comeback Tokens: {state.comeback_tokens ?? 0}</span>
        {state.protection_shield && <Badge tone="indigo">Shield Active</Badge>}
      </div>

      {state.eliminated ? (
        <Button
          size="sm"
          variant="success"
          className="w-full"
          disabled={busy || (state.comeback_tokens ?? 0) < 2}
          onClick={() => run("comeback_revive")}
        >
          Comeback Revive (2 Tokens)
        </Button>
      ) : (
        <Button
          size="sm"
          variant="secondary"
          className="w-full"
          disabled={busy || state.protection_shield || (state.comeback_tokens ?? 0) < 1}
          onClick={() => run("activate_protection")}
        >
          <ShieldCheck className="h-3.5 w-3.5" />
          Activate Protection (1 Token)
        </Button>
      )}
    </Card>
  );
}
