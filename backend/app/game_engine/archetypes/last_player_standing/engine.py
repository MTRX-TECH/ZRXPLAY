from typing import Any

from app.game_engine.core.base_archetype import ArchetypeActionError, BaseArchetypeEngine


class LastPlayerStandingEngine(BaseArchetypeEngine):
    archetype_id = "last_player_standing"
    display_name = "Last Player Standing"
    scoring_formula_doc = (
        "final_score = educational_score + (lives * 250) + (streak * 60) + (300 if not eliminated else 0). "
        "Wrong answers cost a life; earn comeback tokens for protection shields or revival."
    )

    def initialize_player_state(self, config: dict[str, Any]) -> dict[str, Any]:
        return {
            "lives": int(config.get("starting_lives", 3)),
            "eliminated": False,
            "protection_shield": False,
            "comeback_tokens": 0,
            "streak": 0,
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
            new_state["streak"] = new_state.get("streak", 0) + 1
            new_state["comeback_tokens"] = new_state.get("comeback_tokens", 0) + 1
            rewards.append(
                {
                    "reward_type": "comeback_token",
                    "amount": 1,
                    "balance_after": new_state["comeback_tokens"],
                    "metadata": {"round": round_index},
                }
            )
            return new_state, rewards

        # Wrong answer
        new_state["streak"] = 0
        if new_state.get("eliminated", False):
            return new_state, rewards

        if new_state.get("protection_shield", False):
            new_state["protection_shield"] = False
            return new_state, rewards

        lives = max(0, new_state.get("lives", 3) - 1)
        new_state["lives"] = lives
        if lives == 0:
            new_state["eliminated"] = True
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

        if action == "activate_protection":
            if new_state.get("eliminated", False):
                raise ArchetypeActionError("Use Comeback Revive first")
            if new_state.get("comeback_tokens", 0) < 1:
                raise ArchetypeActionError("Need 1 Comeback Token for Protection Shield")
            new_state["comeback_tokens"] -= 1
            new_state["protection_shield"] = True
            return new_state, {"protection_shield": True}, []

        if action == "comeback_revive":
            if not new_state.get("eliminated", False):
                raise ArchetypeActionError("You are not eliminated")
            if new_state.get("comeback_tokens", 0) < 2:
                raise ArchetypeActionError("Need 2 Comeback Tokens to revive")
            new_state["comeback_tokens"] -= 2
            new_state["eliminated"] = False
            new_state["lives"] = 1
            return new_state, {"revived": True, "lives": 1}, []

        raise ArchetypeActionError(f"Unsupported action '{action}' for Last Player Standing")

    def compute_game_score(
        self, state: dict[str, Any], *, educational_score: int, config: dict[str, Any]
    ) -> int:
        survivor_bonus = 300 if not state.get("eliminated", False) else 0
        return int(state.get("lives", 0)) * 250 + int(state.get("streak", 0)) * 60 + survivor_bonus
