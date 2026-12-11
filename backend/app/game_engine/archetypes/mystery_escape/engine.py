import secrets
from typing import Any

from app.game_engine.core.base_archetype import ArchetypeActionError, BaseArchetypeEngine

ROOMS = ["Archive Vault", "Cipher Chamber", "Laser Corridor", "Exit Gate"]


class MysteryEscapeEngine(BaseArchetypeEngine):
    archetype_id = "mystery_escape"
    display_name = "Mystery Escape"
    scoring_formula_doc = (
        "final_score = educational_score + (rooms_unlocked * 250) + (clues * 40) + (500 if escaped else 0). "
        "Correct answers gather clues to crack secret codes and unlock all 4 rooms."
    )

    def initialize_player_state(self, config: dict[str, Any]) -> dict[str, Any]:
        return {
            "current_room": 1,
            "current_room_name": ROOMS[0],
            "rooms_unlocked": 0,
            "clues": 0,
            "secret_codes_found": [],
            "escaped": False,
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
        if is_correct and not new_state.get("escaped", False):
            clue_gain = 2 if speed_bonus >= 250 else 1
            new_state["clues"] = new_state.get("clues", 0) + clue_gain
            rewards.append(
                {
                    "reward_type": "escape_clues",
                    "amount": clue_gain,
                    "balance_after": new_state["clues"],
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
        if action != "unlock_door":
            raise ArchetypeActionError(f"Unsupported action '{action}' for Mystery Escape")
        if state.get("escaped", False):
            raise ArchetypeActionError("You have already escaped!")
        if state.get("clues", 0) < 2:
            raise ArchetypeActionError("Need at least 2 clues to crack the door code")

        new_state = dict(state)
        new_state["secret_codes_found"] = list(state.get("secret_codes_found", []))
        new_state["clues"] -= 2
        unlocked = new_state.get("rooms_unlocked", 0) + 1
        new_state["rooms_unlocked"] = unlocked
        code = f"ZRX-{100 + secrets.randbelow(900)}"
        new_state["secret_codes_found"].append(code)

        if unlocked >= len(ROOMS):
            new_state["escaped"] = True
            new_state["current_room_name"] = "Escaped!"
        else:
            new_state["current_room"] = unlocked + 1
            new_state["current_room_name"] = ROOMS[unlocked]

        return new_state, {"unlocked": unlocked, "code": code, "escaped": new_state["escaped"]}, []

    def compute_game_score(
        self, state: dict[str, Any], *, educational_score: int, config: dict[str, Any]
    ) -> int:
        escape_bonus = 500 if state.get("escaped") else 0
        return (
            int(state.get("rooms_unlocked", 0)) * 250
            + int(state.get("clues", 0)) * 40
            + escape_bonus
        )
