import { useState } from "react";
import { KeyRound, Unlock } from "lucide-react";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Badge } from "../../components/ui/Badge";

interface Props {
  state: Record<string, any>;
  onAction: (action: string, payload?: Record<string, any>) => Promise<void>;
}

export function MysteryEscapePlayerView({ state, onAction }: Props) {
  const [busy, setBusy] = useState(false);

  const unlockDoor = async () => {
    setBusy(true);
    try {
      await onAction("unlock_door");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card className="space-y-3 bg-violet-50/40 border-violet-200">
      <div className="flex items-center justify-between">
        <span className="text-xs font-bold uppercase tracking-wider text-violet-800 flex items-center gap-1.5">
          <KeyRound className="h-4 w-4" />
          Mystery Escape
        </span>
        <Badge tone={state.escaped ? "emerald" : "indigo"}>
          {state.escaped ? "Escaped!" : `Room ${state.current_room ?? 1}: ${state.current_room_name ?? "Vault"}`}
        </Badge>
      </div>

      <div className="flex items-center justify-between text-xs font-semibold text-slate-700">
        <span>Clues Collected: {state.clues ?? 0}</span>
        <span>Rooms Unlocked: {state.rooms_unlocked ?? 0} / 4</span>
      </div>

      <Button
        size="sm"
        className="w-full"
        disabled={busy || state.escaped || (state.clues ?? 0) < 2}
        onClick={unlockDoor}
      >
        <Unlock className="h-3.5 w-3.5" />
        Crack Secret Code &amp; Unlock (2 Clues)
      </Button>
    </Card>
  );
}
