import { Trophy } from "lucide-react";
import { LeaderboardEntry } from "../../types";
import { AvatarRenderer } from "../avatar/AvatarRenderer";

interface Props {
  entries: LeaderboardEntry[];
  showPodium?: boolean;
  highlightParticipantId?: string;
}

export function LeaderboardPodium({
  entries,
  showPodium = true,
  highlightParticipantId,
}: Props) {
  const top3 = entries.slice(0, 3);
  const rest = showPodium ? entries.slice(3) : entries;

  const podiumOrder = [top3[1], top3[0], top3[2]].filter(Boolean);

  return (
    <div className="space-y-4">
      {showPodium && top3.length > 0 && (
        <div className="grid grid-cols-3 items-end gap-2 rounded-xl bg-slate-900 p-4 text-white">
          {podiumOrder.map((entry) => {
            const isFirst = entry.rank === 1;
            return (
              <div
                key={entry.participant_id}
                className={`flex flex-col items-center text-center transition-all duration-300 ${
                  isFirst ? "pb-2" : "opacity-95"
                }`}
              >
                <AvatarRenderer
                  config={entry.avatar}
                  size={isFirst ? 64 : 48}
                  animationState={isFirst ? "victory" : "idle"}
                  alt={entry.display_name}
                />
                <span className="mt-1.5 text-xs font-extrabold truncate max-w-full">
                  {entry.display_name}
                </span>
                <span className="font-mono text-xs font-bold text-amber-400">
                  {entry.final_score}
                </span>
                <div
                  className={`mt-1.5 w-full rounded-t-lg py-1.5 text-xs font-black ${
                    isFirst
                      ? "bg-amber-400 text-slate-950 h-12 flex items-center justify-center"
                      : entry.rank === 2
                      ? "bg-slate-400 text-slate-950 h-9 flex items-center justify-center"
                      : "bg-amber-700 text-white h-7 flex items-center justify-center"
                  }`}
                >
                  #{entry.rank}
                </div>
              </div>
            );
          })}
        </div>
      )}

      <div className="space-y-2">
        {rest.map((entry) => {
          const isMe = highlightParticipantId === entry.participant_id;
          return (
            <div
              key={entry.participant_id}
              className={`flex items-center justify-between rounded-lg border px-3 py-2 transition-all ${
                isMe
                  ? "border-indigo-500 bg-indigo-50"
                  : "border-slate-100 bg-slate-50"
              }`}
            >
              <div className="flex items-center gap-2.5 min-w-0">
                <span className="w-5 text-xs font-black text-slate-500">#{entry.rank}</span>
                <AvatarRenderer config={entry.avatar} size={32} alt={entry.display_name} />
                <div className="min-w-0">
                  <p className="text-sm font-bold text-slate-900 truncate">{entry.display_name}</p>
                  <p className="text-[11px] text-slate-500">
                    Edu: {entry.educational_score} | Mode: {entry.game_score}
                  </p>
                </div>
              </div>
              <span className="font-mono text-sm font-extrabold text-indigo-700">
                {entry.final_score}
              </span>
            </div>
          );
        })}
        {entries.length === 0 && (
          <p className="text-sm text-slate-500 flex items-center gap-2">
            <Trophy className="h-4 w-4 text-slate-400" />
            No players yet.
          </p>
        )}
      </div>
    </div>
  );
}
