import secrets
from typing import Any

from app.game_engine.core.base_archetype import ArchetypeActionError, BaseArchetypeEngine

UPGRADE_CATALOG = {
    "espresso_unit": {"base_cost": 80, "prod_gain": 25, "cap_gain": 0},
    "roaster": {"base_cost": 150, "prod_gain": 55, "cap_gain": 200},
    "automation": {"base_cost": 250, "prod_gain": 100, "cap_gain": 500},
}
THEMES = ("cafe", "factory", "tech_hub")


class EconomyIdleEngine(BaseArchetypeEngine):
    archetype_id = "economy_idle"
    display_name = "Economy / Idle — Empire Builder"
    scoring_formula_doc = (
        "final_score = educational_score + total_produced + (coins // 2) + (len(achievements) * 150). "
        "Supports business themes, production upgrades, branch expansions, investments, and achievements."
    )

    def initialize_player_state(self, config: dict[str, Any]) -> dict[str, Any]:
        return {
            "theme": str(config.get("theme", "cafe")),
            "coins": int(config.get("starting_coins", 100)),
            "capacity_cap": int(config.get("capacity_cap", 2500)),
            "production_per_round": 30,
            "branches": 1,
            "total_produced": 0,
            "upgrades": {"espresso_unit": 0, "roaster": 0, "automation": 0},
            "achievements": [],
        }

    def _check_achievements(self, state: dict[str, Any]) -> list[str]:
        ach = list(state.get("achievements", []))
        if state.get("coins", 0) >= 500 and "500 Club" not in ach:
            ach.append("500 Club")
        if sum(state.get("upgrades", {}).values()) >= 3 and "Industrialist" not in ach:
            ach.append("Industrialist")
        if state.get("branches", 1) >= 2 and "Empire Expansion" not in ach:
            ach.append("Empire Expansion")
        return ach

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
            cap = int(new_state.get("capacity_cap", 2500))
            gain = 120 + (speed_bonus // 15)
            new_coins = min(cap, new_state.get("coins", 0) + gain)
            actual_gain = new_coins - new_state.get("coins", 0)
            new_state["coins"] = new_coins
            new_state["achievements"] = self._check_achievements(new_state)
            rewards.append(
                {
                    "reward_type": "economy_capital",
                    "amount": actual_gain,
                    "balance_after": new_coins,
                    "metadata": {"round": round_index},
                }
            )
        return new_state, rewards

    def on_round_end(
        self, state: dict[str, Any], *, round_index: int, config: dict[str, Any]
    ) -> dict[str, Any]:
        new_state = dict(state)
        cap = int(new_state.get("capacity_cap", 2500))
        prod = int(new_state.get("production_per_round", 30)) * int(new_state.get("branches", 1))
        prev_coins = int(new_state.get("coins", 0))
        new_coins = min(cap, prev_coins + prod)
        produced = new_coins - prev_coins
        new_state["coins"] = new_coins
        new_state["total_produced"] = int(new_state.get("total_produced", 0)) + produced
        new_state["achievements"] = self._check_achievements(new_state)
        return new_state

    def handle_player_action(
        self,
        state: dict[str, Any],
        *,
        action: str,
        payload: dict[str, Any],
        context: dict[str, Any],
    ) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
        new_state = dict(state)

        if action == "select_theme":
            theme = str(payload.get("theme", "cafe"))
            if theme not in THEMES:
                raise ArchetypeActionError("Invalid business theme")
            new_state["theme"] = theme
            return new_state, {"theme": theme}, []

        if action == "expand_branch":
            cost = 300 * int(new_state.get("branches", 1))
            if new_state.get("coins", 0) < cost:
                raise ArchetypeActionError(f"Insufficient coins for Branch Expansion (requires {cost})")
            new_state["coins"] -= cost
            new_state["branches"] = int(new_state.get("branches", 1)) + 1
            new_state["capacity_cap"] = int(new_state.get("capacity_cap", 2500)) + 1000
            new_state["achievements"] = self._check_achievements(new_state)
            return new_state, {"branches": new_state["branches"]}, []

        if action == "invest":
            stake = 100
            if new_state.get("coins", 0) < stake:
                raise ArchetypeActionError("Need at least 100 coins to invest")
            # Market return between 60 and 220 coins
            returned = 60 + secrets.randbelow(161)
            cap = int(new_state.get("capacity_cap", 2500))
            new_state["coins"] = min(cap, new_state["coins"] - stake + returned)
            new_state["achievements"] = self._check_achievements(new_state)
            return new_state, {"invested": stake, "returned": returned}, []

        if action == "buy_upgrade":
            upgrade_key = str(payload.get("upgrade_key", ""))
            if upgrade_key not in UPGRADE_CATALOG:
                raise ArchetypeActionError("Unknown upgrade key")
            spec = UPGRADE_CATALOG[upgrade_key]
            upgrades = dict(state.get("upgrades", {}))
            level = int(upgrades.get(upgrade_key, 0))
            cost = int(spec["base_cost"] * (1.4**level))
            if state.get("coins", 0) < cost:
                raise ArchetypeActionError(f"Insufficient coins (requires {cost})")
            new_state["coins"] -= cost
            upgrades[upgrade_key] = level + 1
            new_state["upgrades"] = upgrades
            new_state["production_per_round"] = (
                int(new_state.get("production_per_round", 30)) + spec["prod_gain"]
            )
            new_state["capacity_cap"] = int(new_state.get("capacity_cap", 2500)) + spec["cap_gain"]
            new_state["achievements"] = self._check_achievements(new_state)
            return (
                new_state,
                {
                    "upgrade_key": upgrade_key,
                    "new_level": level + 1,
                    "cost_paid": cost,
                    "production_per_round": new_state["production_per_round"],
                },
                [],
            )

        raise ArchetypeActionError(f"Unsupported action '{action}' for Economy / Idle")

    def compute_game_score(
        self, state: dict[str, Any], *, educational_score: int, config: dict[str, Any]
    ) -> int:
        return (
            int(state.get("total_produced", 0))
            + (int(state.get("coins", 0)) // 2)
            + len(state.get("achievements", [])) * 150
        )
