from typing import Any

from app.game_engine.core.base_archetype import ArchetypeActionError, BaseArchetypeEngine

PLANETS = ["Orbital Dock", "Lunar Outpost", "Mars Ridge", "Europa Ocean", "Titan Station", "Kepler Prime"]


class SpaceExpeditionEngine(BaseArchetypeEngine):
    archetype_id = "space_expedition"
    display_name = "Space Expedition"
    scoring_formula_doc = (
        "final_score = educational_score + (planets_explored * 200) + (research_points * 2). "
        "Earn fuel and research points to warp across planets and scan discoveries."
    )

    def initialize_player_state(self, config: dict[str, Any]) -> dict[str, Any]:
        return {
            "fuel": 60,
            "research_points": 0,
            "planets_explored": 0,
            "current_planet": PLANETS[0],
            "missions_completed": 0,
        }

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
        rewards: list[dict[str, Any]] = []
        if is_correct:
            new_state["fuel"] = new_state.get("fuel", 0) + 35
            new_state["research_points"] = new_state.get("research_points", 0) + 40
            rewards.append(
                {
                    "reward_type": "space_fuel",
                    "amount": 35,
                    "balance_after": new_state["fuel"],
                    "metadata": {"round": round_index},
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
        new_state = dict(state)

        if action == "warp_jump":
            if new_state.get("fuel", 0) < 50:
                raise ArchetypeActionError("Insufficient fuel for Warp Jump (requires 50)")
            new_state["fuel"] -= 50
            explored = new_state.get("planets_explored", 0) + 1
            new_state["planets_explored"] = explored
            planet_idx = min(explored, len(PLANETS) - 1)
            new_state["current_planet"] = PLANETS[planet_idx]
            new_state["missions_completed"] = new_state.get("missions_completed", 0) + 1
            return new_state, {"planet": new_state["current_planet"]}, []

        if action == "scan_planet":
            if new_state.get("fuel", 0) < 20:
                raise ArchetypeActionError("Insufficient fuel for Planetary Scan (requires 20)")
            new_state["fuel"] -= 20
            new_state["research_points"] = new_state.get("research_points", 0) + 75
            return new_state, {"research_points": new_state["research_points"]}, []

        raise ArchetypeActionError(f"Unsupported action '{action}' for Space Expedition")

    def compute_game_score(
        self, state: dict[str, Any], *, educational_score: int, config: dict[str, Any]
    ) -> int:
        return int(state.get("planets_explored", 0)) * 200 + int(state.get("research_points", 0)) * 2
