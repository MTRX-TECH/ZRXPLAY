import secrets
from typing import Any

from app.game_engine.core.base_archetype import ArchetypeActionError, BaseArchetypeEngine

TRACKS = ["Neon Circuit", "Alpine Sprint", "Cyber Oval"]


class RaceEngine(BaseArchetypeEngine):
    archetype_id = "race"
    display_name = "Race — Speed Circuit"
    scoring_formula_doc = (
        "final_score = educational_score + (distance * 2) + (500 if finished else 0). "
        "Supports multiple tracks, pit-stop nitro boosts, random shortcuts/obstacles, racing leagues, "
        "and a 2x final-lap multiplier."
    )

    def initialize_player_state(self, config: dict[str, Any]) -> dict[str, Any]:
        return {
            "distance": 0,
            "track_length": int(config.get("track_length", 1000)),
            "track_name": str(config.get("track_name", TRACKS[0])),
            "league": "Rookie",
            "nitro_charges": 1,
            "finished": False,
            "finish_round": None,
            "last_move": 0,
            "last_event": "Ready on the grid",
        }

    def _compute_league(self, distance: int, track_length: int) -> str:
        ratio = distance / max(1, track_length)
        if ratio >= 0.75:
            return "Apex League (Final Lap 2x)"
        if ratio >= 0.4:
            return "Pro League"
        return "Rookie"

    def on_question_answered(
        self,
        state: dict[str, Any],
        *,
        is_correct: bool,
        base_points: int,
        speed_bonus: int,
        round_index: int,
        config: dict[str, Any],
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        new_state = dict(state)
        track_length = int(config.get("track_length", new_state.get("track_length", 1000)))
        new_state["track_length"] = track_length
        rewards: list[dict[str, Any]] = []

        if not is_correct:
            new_state["last_move"] = 0
            new_state["last_event"] = "Missed turn — stayed in pit"
            return new_state, rewards

        base_step = int(config.get("base_step", 150))
        speed_step = speed_bonus // 10
        move = base_step + speed_step

        # Final lap 2x multiplier
        if new_state.get("distance", 0) >= track_length * 0.75:
            move *= 2
            event_note = "Final Lap 2x Speed!"
        else:
            roll = secrets.randbelow(5)
            if roll == 0:
                move += 60
                event_note = "Took a Shortcut (+60m)!"
            elif roll == 1:
                move = max(60, move - 30)
                event_note = "Dodged Track Obstacle (-30m)"
            else:
                event_note = "Clean Lap"

        # Pit-stop bonus every 3rd question grants a Nitro charge
        if (round_index + 1) % 3 == 0:
            new_state["nitro_charges"] = new_state.get("nitro_charges", 0) + 1
            event_note += " + Pit-Stop Nitro!"

        new_distance = min(track_length, new_state.get("distance", 0) + move)
        new_state["distance"] = new_distance
        new_state["last_move"] = move
        new_state["last_event"] = event_note
        new_state["league"] = self._compute_league(new_distance, track_length)

        if new_distance >= track_length and not new_state.get("finished"):
            new_state["finished"] = True
            new_state["finish_round"] = round_index

        rewards.append(
            {
                "reward_type": "race_distance",
                "amount": move,
                "balance_after": new_distance,
                "metadata": {"round": round_index, "finished": new_state["finished"]},
            }
        )
        return new_state, rewards

    def handle_player_action(
        self,
        state: dict[str, Any],
        *,
        action: str,
        payload: dict[str, Any],
        context: dict[str, Any],
    ) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
        if action == "use_nitro":
            if state.get("nitro_charges", 0) <= 0:
                raise ArchetypeActionError("No nitro boosts available")
            if state.get("finished"):
                raise ArchetypeActionError("You already crossed the finish line!")
            new_state = dict(state)
            track_length = int(new_state.get("track_length", 1000))
            boost = 180
            new_dist = min(track_length, new_state.get("distance", 0) + boost)
            new_state["nitro_charges"] -= 1
            new_state["distance"] = new_dist
            new_state["last_move"] = boost
            new_state["last_event"] = "Nitro Boost Activated (+180m)!"
            new_state["league"] = self._compute_league(new_dist, track_length)
            if new_dist >= track_length:
                new_state["finished"] = True
            return new_state, {"boost": boost, "distance": new_dist}, []

        if action == "select_track":
            track = str(payload.get("track_name", TRACKS[0]))
            if track not in TRACKS:
                raise ArchetypeActionError("Unknown race track")
            new_state = dict(state)
            new_state["track_name"] = track
            return new_state, {"track_name": track}, []

        raise ArchetypeActionError(f"Unsupported action '{action}' for Race")

    def compute_game_score(
        self, state: dict[str, Any], *, educational_score: int, config: dict[str, Any]
    ) -> int:
        finish_bonus = 500 if state.get("finished") else 0
        return int(state.get("distance", 0)) * 2 + finish_bonus
