import secrets
from typing import Any

from app.game_engine.core.base_archetype import ArchetypeActionError, BaseArchetypeEngine

WEATHERS = ("Clear", "Storm", "Blizzard", "Heatwave")


class SurvivalChallengeEngine(BaseArchetypeEngine):
    archetype_id = "survival_challenge"
    display_name = "Survival Challenge"
    scoring_formula_doc = (
        "final_score = educational_score + (days_survived * 120) + (health * 4) + (shelter * 80). "
        "Gather food and materials to endure dynamic weather events."
    )

    def initialize_player_state(self, config: dict[str, Any]) -> dict[str, Any]:
        return {
            "health": 100,
            "food": 40,
            "materials": 20,
            "shelter": 1,
            "days_survived": 0,
            "weather": "Clear",
            "alive": True,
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
        if is_correct and new_state.get("alive", True):
            new_state["food"] = new_state.get("food", 0) + 25
            new_state["materials"] = new_state.get("materials", 0) + 20
            rewards.append(
                {
                    "reward_type": "survival_supplies",
                    "amount": 45,
                    "balance_after": new_state["food"],
                    "metadata": {"round": round_index},
                }
            )
        return new_state, rewards

    def on_round_end(
        self, state: dict[str, Any], *, round_index: int, config: dict[str, Any]
    ) -> dict[str, Any]:
        new_state = dict(state)
        if not new_state.get("alive", True):
            return new_state

        weather = WEATHERS[secrets.randbelow(len(WEATHERS))]
        new_state["weather"] = weather
        new_state["food"] = max(0, new_state.get("food", 0) - 10)
        hp_loss = 0 if weather == "Clear" else max(2, 16 - new_state.get("shelter", 1) * 4)
        if new_state["food"] == 0:
            hp_loss += 10
        new_state["health"] = max(0, new_state.get("health", 100) - hp_loss)
        if new_state["health"] == 0:
            new_state["alive"] = False
        else:
            new_state["days_survived"] = new_state.get("days_survived", 0) + 1
        return new_state

    def handle_player_action(
        self,
        state: dict[str, Any],
        *,
        action: str,
        payload: dict[str, Any],
        context: dict[str, Any],
    ) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
        if not state.get("alive", True):
            raise ArchetypeActionError("You have fallen in the wild; keep answering for quiz points")
        new_state = dict(state)

        if action == "eat_food":
            if new_state.get("food", 0) < 20:
                raise ArchetypeActionError("Need 20 food to restore health")
            new_state["food"] -= 20
            new_state["health"] = min(100, new_state.get("health", 100) + 20)
            return new_state, {"health": new_state["health"]}, []

        if action == "upgrade_shelter":
            if new_state.get("materials", 0) < 30:
                raise ArchetypeActionError("Need 30 materials to upgrade shelter")
            new_state["materials"] -= 30
            new_state["shelter"] = new_state.get("shelter", 1) + 1
            return new_state, {"shelter": new_state["shelter"]}, []

        raise ArchetypeActionError(f"Unsupported action '{action}' for Survival Challenge")

    def compute_game_score(
        self, state: dict[str, Any], *, educational_score: int, config: dict[str, Any]
    ) -> int:
        return (
            int(state.get("days_survived", 0)) * 120
            + int(state.get("health", 0)) * 4
            + int(state.get("shelter", 1)) * 80
        )
