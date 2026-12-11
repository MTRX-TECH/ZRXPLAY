from typing import Any

from app.game_engine.core.base_archetype import ArchetypeActionError, BaseArchetypeEngine

TEAMS = ("Crimson", "Cobalt", "Emerald")


class TeamQuestEngine(BaseArchetypeEngine):
    archetype_id = "team_quest"
    display_name = "Team Quest"
    scoring_formula_doc = (
        "final_score = educational_score + (missions_completed * 250) + (team_resources * 2). "
        "Join a squad, gather team resources, and complete cooperative quest missions."
    )

    def initialize_player_state(self, config: dict[str, Any]) -> dict[str, Any]:
        return {
            "team": "Crimson",
            "team_resources": 0,
            "coop_progress": 0,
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
            new_state["team_resources"] = new_state.get("team_resources", 0) + 30
            new_state["coop_progress"] = min(100, new_state.get("coop_progress", 0) + 35)
            rewards.append(
                {
                    "reward_type": "team_resources",
                    "amount": 30,
                    "balance_after": new_state["team_resources"],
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

        if action == "join_team":
            team = str(payload.get("team", "Crimson"))
            if team not in TEAMS:
                raise ArchetypeActionError("Invalid team name")
            new_state["team"] = team
            return new_state, {"team": team}, []

        if action == "complete_mission":
            if new_state.get("coop_progress", 0) < 60:
                raise ArchetypeActionError("Need at least 60% Quest Progress to complete mission")
            new_state["coop_progress"] -= 60
            new_state["missions_completed"] = new_state.get("missions_completed", 0) + 1
            new_state["team_resources"] = new_state.get("team_resources", 0) + 50
            return new_state, {"missions_completed": new_state["missions_completed"]}, []

        raise ArchetypeActionError(f"Unsupported action '{action}' for Team Quest")

    def compute_game_score(
        self, state: dict[str, Any], *, educational_score: int, config: dict[str, Any]
    ) -> int:
        return int(state.get("missions_completed", 0)) * 250 + int(state.get("team_resources", 0)) * 2
