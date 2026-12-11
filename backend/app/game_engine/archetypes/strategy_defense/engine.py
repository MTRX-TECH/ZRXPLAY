from typing import Any

from app.game_engine.core.base_archetype import ArchetypeActionError, BaseArchetypeEngine

TOWER_CATALOG = {
    "pulse": {"cost": 60, "damage": 25, "range": 2},
    "frost": {"cost": 80, "damage": 25, "range": 3},
    "laser": {"cost": 90, "damage": 40, "range": 3},
    "cannon": {"cost": 120, "damage": 60, "range": 2},
}


class StrategyDefenseEngine(BaseArchetypeEngine):
    archetype_id = "strategy_defense"
    display_name = "Strategy / Defense — Tower Guardians"
    scoring_formula_doc = (
        "final_score = educational_score + (enemies_defeated * 100) + (bosses_defeated * 250) + "
        "(base_hp * 5) + (len(towers) * 50). Includes Boss waves, Overcharge/Repair abilities, and tower synergy."
    )

    def initialize_player_state(self, config: dict[str, Any]) -> dict[str, Any]:
        return {
            "resources": int(config.get("starting_resources", 120)),
            "base_hp": int(config.get("starting_hp", 100)),
            "wave": 0,
            "enemies_defeated": 0,
            "bosses_defeated": 0,
            "overcharge_active": False,
            "towers": [],
            "game_over": False,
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
        if is_correct and not new_state.get("game_over", False):
            gain = 80 + (speed_bonus // 20)
            new_state["resources"] = new_state.get("resources", 0) + gain
            rewards.append(
                {
                    "reward_type": "defense_resources",
                    "amount": gain,
                    "balance_after": new_state["resources"],
                    "metadata": {"round": round_index},
                }
            )
        return new_state, rewards

    def on_round_end(
        self, state: dict[str, Any], *, round_index: int, config: dict[str, Any]
    ) -> dict[str, Any]:
        new_state = dict(state)
        if new_state.get("game_over", False):
            return new_state

        wave = new_state.get("wave", 0) + 1
        new_state["wave"] = wave
        is_boss = wave % 3 == 0
        enemy_hp = (80 + wave * 35) if is_boss else (40 + wave * 25)

        towers = new_state.get("towers", [])
        unique_types = len({t["type"] for t in towers})
        synergy_bonus = unique_types * 15
        total_dps = sum(int(t["damage"]) * int(t.get("range", 1)) for t in towers) + synergy_bonus
        if new_state.get("overcharge_active"):
            total_dps *= 2
            new_state["overcharge_active"] = False

        if total_dps >= enemy_hp:
            new_state["enemies_defeated"] = new_state.get("enemies_defeated", 0) + 1
            if is_boss:
                new_state["bosses_defeated"] = new_state.get("bosses_defeated", 0) + 1
        else:
            leak_damage = max(10, (enemy_hp - total_dps) // 2)
            new_hp = max(0, new_state.get("base_hp", 100) - leak_damage)
            new_state["base_hp"] = new_hp
            if new_hp == 0:
                new_state["game_over"] = True
        return new_state

    def handle_player_action(
        self,
        state: dict[str, Any],
        *,
        action: str,
        payload: dict[str, Any],
        context: dict[str, Any],
    ) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
        if state.get("game_over", False):
            raise ArchetypeActionError("Defense base has fallen; no further builds allowed")

        new_state = dict(state)
        towers = [dict(t) for t in state.get("towers", [])]

        if action == "build_tower":
            tower_type = str(payload.get("tower_type", "pulse"))
            if tower_type not in TOWER_CATALOG:
                raise ArchetypeActionError("Unknown tower type")
            if len(towers) >= 6:
                raise ArchetypeActionError("Maximum of 6 towers already built")
            spec = TOWER_CATALOG[tower_type]
            if new_state.get("resources", 0) < spec["cost"]:
                raise ArchetypeActionError(f"Insufficient resources (requires {spec['cost']})")
            new_state["resources"] -= spec["cost"]
            tower = {
                "slot": len(towers),
                "type": tower_type,
                "level": 1,
                "damage": spec["damage"],
                "range": spec["range"],
            }
            towers.append(tower)
            new_state["towers"] = towers
            return new_state, {"tower": tower}, []

        if action == "upgrade_tower":
            slot = payload.get("slot")
            if not isinstance(slot, int) or slot < 0 or slot >= len(towers):
                raise ArchetypeActionError("Invalid tower slot")
            tower = towers[slot]
            cost = 50 * int(tower["level"])
            if new_state.get("resources", 0) < cost:
                raise ArchetypeActionError(f"Insufficient resources (requires {cost})")
            new_state["resources"] -= cost
            tower["level"] += 1
            tower["damage"] = int(tower["damage"] * 1.5)
            new_state["towers"] = towers
            return new_state, {"upgraded_tower": tower}, []

        if action == "overcharge":
            cost = 60
            if new_state.get("resources", 0) < cost:
                raise ArchetypeActionError("Insufficient resources for Overcharge (requires 60)")
            new_state["resources"] -= cost
            new_state["overcharge_active"] = True
            return new_state, {"overcharge_active": True}, []

        if action == "repair_base":
            cost = 50
            if new_state.get("resources", 0) < cost:
                raise ArchetypeActionError("Insufficient resources for Repair (requires 50)")
            new_state["resources"] -= cost
            new_state["base_hp"] = min(100, new_state.get("base_hp", 100) + 25)
            return new_state, {"base_hp": new_state["base_hp"]}, []

        raise ArchetypeActionError(f"Unsupported action '{action}' for Strategy / Defense")

    def compute_game_score(
        self, state: dict[str, Any], *, educational_score: int, config: dict[str, Any]
    ) -> int:
        return (
            int(state.get("enemies_defeated", 0)) * 100
            + int(state.get("bosses_defeated", 0)) * 250
            + int(state.get("base_hp", 0)) * 5
            + len(state.get("towers", [])) * 50
        )
