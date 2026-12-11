from typing import Any

from app.game_engine.core.base_archetype import ArchetypeActionError, BaseArchetypeEngine


class SabotageEngine(BaseArchetypeEngine):
    archetype_id = "sabotage"
    display_name = "Sabotage — Battle Arena"
    scoring_formula_doc = (
        "final_score = educational_score + score_tokens + (energy * 2). "
        "Players earn energy for Attack/Defense cards, shields, counterattacks, resource steals, "
        "production disruptions, recovery abilities, and team alliances."
    )

    def initialize_player_state(self, config: dict[str, Any]) -> dict[str, Any]:
        return {
            "energy": int(config.get("starting_energy", 50)),
            "score_tokens": 0,
            "shield_rounds": 0,
            "counterattack_rounds": 0,
            "slowdown_rounds": 0,
            "cooldown_until_round": 0,
            "alliance": "Unaligned",
            "events": [],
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
        new_state["events"] = list(state.get("events", []))
        rewards: list[dict[str, Any]] = []
        if is_correct:
            energy_gain = 45
            if new_state.get("slowdown_rounds", 0) > 0:
                energy_gain = energy_gain // 2
            if new_state.get("alliance") != "Unaligned":
                energy_gain += 10
            token_gain = 100
            new_state["energy"] = new_state.get("energy", 0) + energy_gain
            new_state["score_tokens"] = new_state.get("score_tokens", 0) + token_gain
            new_state["events"].append(
                {"round": round_index, "event": "energy_earned", "amount": energy_gain}
            )
            rewards.append(
                {
                    "reward_type": "sabotage_energy",
                    "amount": energy_gain,
                    "balance_after": new_state["energy"],
                    "metadata": {"round": round_index},
                }
            )
        return new_state, rewards

    def on_round_end(
        self, state: dict[str, Any], *, round_index: int, config: dict[str, Any]
    ) -> dict[str, Any]:
        new_state = dict(state)
        for key in ("shield_rounds", "counterattack_rounds", "slowdown_rounds"):
            if new_state.get(key, 0) > 0:
                new_state[key] -= 1
        return new_state

    def handle_player_action(
        self,
        state: dict[str, Any],
        *,
        action: str,
        payload: dict[str, Any],
        context: dict[str, Any],
    ) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
        current_round = int(context.get("current_round", 0))
        new_state = dict(state)
        new_state["events"] = list(state.get("events", []))
        side_effects: list[dict[str, Any]] = []

        if action == "join_alliance":
            alliance = str(payload.get("alliance", "Vanguard"))
            if alliance not in ("Vanguard", "Phantom", "Apex"):
                raise ArchetypeActionError("Invalid alliance")
            new_state["alliance"] = alliance
            return new_state, {"alliance": alliance}, side_effects

        if action == "activate_shield":
            cost = 30
            if new_state.get("energy", 0) < cost:
                raise ArchetypeActionError("Insufficient energy for Shield (requires 30)")
            new_state["energy"] -= cost
            new_state["shield_rounds"] = 2
            new_state["events"].append({"event": "shield_activated"})
            return new_state, {"shield_rounds": 2}, side_effects

        if action == "activate_counter":
            cost = 35
            if new_state.get("energy", 0) < cost:
                raise ArchetypeActionError("Insufficient energy for Counterattack Card (requires 35)")
            new_state["energy"] -= cost
            new_state["counterattack_rounds"] = 2
            new_state["events"].append({"event": "counter_card_ready"})
            return new_state, {"counterattack_rounds": 2}, side_effects

        if action == "recover":
            cost = 20
            if new_state.get("energy", 0) < cost:
                raise ArchetypeActionError("Insufficient energy for Recovery (requires 20)")
            new_state["energy"] -= cost
            new_state["slowdown_rounds"] = 0
            new_state["score_tokens"] = new_state.get("score_tokens", 0) + 35
            new_state["events"].append({"event": "recovered"})
            return new_state, {"recovered": True}, side_effects

        if action in ("drain_resources", "slowdown_production", "shield_bypass"):
            if current_round < new_state.get("cooldown_until_round", 0):
                raise ArchetypeActionError("Attack card is on cooldown until next round")

            target_id = payload.get("target_participant_id")
            if not target_id or target_id == context.get("participant_id"):
                raise ArchetypeActionError("Must select a valid opponent")
            target_state = context.get("target_state")
            if target_state is None:
                raise ArchetypeActionError("Target player not found")

            if (
                new_state.get("alliance") != "Unaligned"
                and new_state.get("alliance") == target_state.get("alliance")
            ):
                raise ArchetypeActionError("Cannot attack an ally in your same alliance")

            costs = {"drain_resources": 40, "slowdown_production": 35, "shield_bypass": 70}
            cost = costs[action]
            if new_state.get("energy", 0) < cost:
                raise ArchetypeActionError(f"Insufficient energy (requires {cost})")

            updated_target = dict(target_state)
            updated_target["events"] = list(target_state.get("events", []))

            if action != "shield_bypass" and updated_target.get("shield_rounds", 0) > 0:
                new_state["energy"] -= cost
                new_state["cooldown_until_round"] = current_round + 1
                return new_state, {"blocked_by_shield": True}, side_effects

            new_state["energy"] -= cost
            new_state["cooldown_until_round"] = current_round + (
                2 if action == "shield_bypass" else 1
            )

            # Counterattack reflection
            if updated_target.get("counterattack_rounds", 0) > 0:
                new_state["energy"] = max(0, new_state["energy"] - 25)
                new_state["events"].append({"event": "hit_by_counterattack"})

            if action == "drain_resources":
                drained = min(30, updated_target.get("energy", 0))
                updated_target["energy"] = max(0, updated_target.get("energy", 0) - 30)
                updated_target["score_tokens"] = max(0, updated_target.get("score_tokens", 0) - 50)
                new_state["energy"] += drained // 2
                updated_target["events"].append({"event": "drained", "amount": drained})
            elif action == "slowdown_production":
                updated_target["slowdown_rounds"] = 1
                updated_target["events"].append({"event": "slowed"})
            elif action == "shield_bypass":
                updated_target["shield_rounds"] = 0
                updated_target["energy"] = max(0, updated_target.get("energy", 0) - 40)
                updated_target["score_tokens"] = max(0, updated_target.get("score_tokens", 0) - 75)
                updated_target["events"].append({"event": "shield_bypassed"})

            new_state["events"].append({"event": action})
            side_effects.append(
                {
                    "type": "target_update",
                    "target_participant_id": target_id,
                    "target_state": updated_target,
                }
            )
            return new_state, {"action_applied": action, "blocked_by_shield": False}, side_effects

        raise ArchetypeActionError(f"Unsupported action '{action}' for Sabotage")

    def compute_game_score(
        self, state: dict[str, Any], *, educational_score: int, config: dict[str, Any]
    ) -> int:
        return max(0, int(state.get("score_tokens", 0)) + int(state.get("energy", 0)) * 2)
