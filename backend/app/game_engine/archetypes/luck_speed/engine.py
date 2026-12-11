import secrets
from typing import Any

from app.game_engine.core.base_archetype import ArchetypeActionError, BaseArchetypeEngine

TREASURE_POOL = [
    {"name": "MTRX Crown Relic", "rarity": "Legendary", "min_gold": 220, "max_gold": 360, "multiplier": 2.0, "steal_charge": True},
    {"name": "Royal Sapphire", "rarity": "Epic", "min_gold": 140, "max_gold": 240, "multiplier": 1.5, "steal_charge": False},
    {"name": "Phantom Key", "rarity": "Rare", "min_gold": 90, "max_gold": 160, "multiplier": 1.25, "steal_charge": True},
    {"name": "Ancient Gold Pouch", "rarity": "Common", "min_gold": 60, "max_gold": 130, "multiplier": 1.0, "steal_charge": False},
    {"name": "Lucky Clover", "rarity": "Rare", "min_gold": 95, "max_gold": 170, "multiplier": 1.5, "steal_charge": True},
    {"name": "Mystery Dust", "rarity": "Common", "min_gold": 35, "max_gold": 65, "multiplier": 1.0, "steal_charge": False},
]


def _roll_treasure_item(config: dict[str, Any], streak: int = 0) -> dict[str, Any]:
    # Higher lucky streak increases odds of higher rarity items
    pool_idx = secrets.randbelow(len(TREASURE_POOL))
    if streak >= 2 and pool_idx > 2:
        pool_idx = secrets.randbelow(3)
    item = TREASURE_POOL[pool_idx]
    min_g = max(int(config.get("min_chest_gold", item["min_gold"])), item["min_gold"])
    max_g = max(min_g, item["max_gold"])
    base_gold = min_g + secrets.randbelow(max(1, max_g - min_g + 1))
    mult = item["multiplier"]
    total_gold = int(base_gold * mult)
    return {
        "name": item["name"],
        "rarity": item["rarity"],
        "multiplier": mult,
        "gold": total_gold,
        "steal_charge": item["steal_charge"],
    }


class LuckSpeedEngine(BaseArchetypeEngine):
    archetype_id = "luck_speed"
    display_name = "Luck & Speed — Treasure Rush"
    scoring_formula_doc = (
        "final_score = educational_score + (gold * 2). "
        "Correct answers build lucky streaks, unlock 3 hidden treasures with rarities and multipliers, "
        "and trigger jackpot rounds every 5th question. Players can steal, protect gold, or risk-gamble."
    )

    def initialize_player_state(self, config: dict[str, Any]) -> dict[str, Any]:
        return {
            "gold": int(config.get("starting_gold", 0)),
            "pending_chests": 0,
            "steal_charges": 0,
            "chests_opened": 0,
            "total_stolen": 0,
            "lucky_streak": 0,
            "protected_rounds": 0,
            "last_chest_reveal": None,
            "history": [],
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
        new_state["history"] = list(state.get("history", []))
        rewards: list[dict[str, Any]] = []

        if not is_correct:
            new_state["lucky_streak"] = 0
            return new_state, rewards

        streak = new_state.get("lucky_streak", 0) + 1
        new_state["lucky_streak"] = streak
        is_jackpot = (round_index + 1) % 5 == 0
        chest_gain = 2 if is_jackpot else 1
        new_state["pending_chests"] = new_state.get("pending_chests", 0) + chest_gain

        streak_bonus = min(150, streak * 20)
        quick_gold = (25 + (speed_bonus // 25) + streak_bonus) * (2 if is_jackpot else 1)
        new_state["gold"] = new_state.get("gold", 0) + quick_gold
        new_state["history"].append(
            {
                "round": round_index,
                "event": "jackpot_bonus" if is_jackpot else "correct_bonus",
                "gold": quick_gold,
                "streak": streak,
            }
        )
        rewards.append(
            {
                "reward_type": "jackpot_gold" if is_jackpot else "question_gold_bonus",
                "amount": quick_gold,
                "balance_after": new_state["gold"],
                "metadata": {"round": round_index, "streak": streak, "jackpot": is_jackpot},
            }
        )
        return new_state, rewards

    def on_round_end(
        self, state: dict[str, Any], *, round_index: int, config: dict[str, Any]
    ) -> dict[str, Any]:
        new_state = dict(state)
        if new_state.get("protected_rounds", 0) > 0:
            new_state["protected_rounds"] -= 1
        return new_state

    def handle_player_action(
        self,
        state: dict[str, Any],
        *,
        action: str,
        payload: dict[str, Any],
        context: dict[str, Any],
    ) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
        config = context.get("config", {})
        new_state = dict(state)
        new_state["history"] = list(state.get("history", []))
        side_effects: list[dict[str, Any]] = []

        if action == "open_chest":
            if new_state.get("pending_chests", 0) <= 0:
                raise ArchetypeActionError("No pending hidden treasures to open")

            slot = payload.get("slot", 0)
            if not isinstance(slot, int) or slot not in (0, 1, 2):
                slot = 0

            streak = new_state.get("lucky_streak", 0)
            three_slots = [_roll_treasure_item(config, streak) for _ in range(3)]
            chosen = three_slots[slot]

            new_state["pending_chests"] -= 1
            new_state["chests_opened"] = new_state.get("chests_opened", 0) + 1
            new_state["gold"] = new_state.get("gold", 0) + chosen["gold"]
            if chosen["steal_charge"]:
                new_state["steal_charges"] = new_state.get("steal_charges", 0) + 1

            reveal = {
                "chosen_slot": slot,
                "reward_name": chosen["name"],
                "rarity": chosen["rarity"],
                "multiplier": chosen["multiplier"],
                "gold_awarded": chosen["gold"],
                "steal_charge_awarded": chosen["steal_charge"],
                "all_slots": three_slots,
            }
            new_state["last_chest_reveal"] = reveal
            new_state["history"].append(
                {
                    "event": "chest_opened",
                    "reward_name": chosen["name"],
                    "rarity": chosen["rarity"],
                    "gold": chosen["gold"],
                }
            )
            side_effects.append(
                {
                    "type": "reward",
                    "reward_type": "chest_gold",
                    "amount": chosen["gold"],
                    "balance_after": new_state["gold"],
                    "metadata": {"reward_name": chosen["name"], "rarity": chosen["rarity"]},
                }
            )
            return new_state, reveal, side_effects

        if action == "protect_gold":
            cost = 50
            if new_state.get("gold", 0) < cost:
                raise ArchetypeActionError("Need 50 gold to activate Vault Protection")
            new_state["gold"] -= cost
            new_state["protected_rounds"] = 2
            return new_state, {"protected_rounds": 2}, side_effects

        if action == "risk_gamble":
            stake = 100
            if new_state.get("gold", 0) < stake:
                raise ArchetypeActionError("Need at least 100 gold for Risk & Reward")
            won = secrets.randbelow(2) == 1
            if won:
                new_state["gold"] += 120
                return new_state, {"won": True, "net_gold": 120}, side_effects
            new_state["gold"] = max(0, new_state["gold"] - stake)
            return new_state, {"won": False, "net_gold": -stake}, side_effects

        if action == "steal_gold":
            if new_state.get("steal_charges", 0) <= 0:
                raise ArchetypeActionError("No steal charges available")
            target_id = payload.get("target_participant_id")
            if not target_id or target_id == context.get("participant_id"):
                raise ArchetypeActionError("Must select a valid opponent to steal from")
            target_state = context.get("target_state")
            if target_state is None:
                raise ArchetypeActionError("Target player not found in this room")

            if target_state.get("protected_rounds", 0) > 0:
                new_state["steal_charges"] -= 1
                return new_state, {"blocked_by_protection": True, "stolen_gold": 0}, side_effects

            target_gold = int(target_state.get("gold", 0))
            if target_gold <= 0:
                raise ArchetypeActionError("Target player has no gold to steal")

            max_steal = int(config.get("max_steal_gold", 100))
            stolen = min(max_steal, target_gold)
            new_state["steal_charges"] -= 1
            new_state["gold"] = new_state.get("gold", 0) + stolen
            new_state["total_stolen"] = new_state.get("total_stolen", 0) + stolen
            new_state["history"].append({"event": "steal_gold", "amount": stolen})

            updated_target = dict(target_state)
            updated_target["gold"] = max(0, target_gold - stolen)
            side_effects.append(
                {
                    "type": "target_update",
                    "target_participant_id": target_id,
                    "target_state": updated_target,
                }
            )
            side_effects.append(
                {
                    "type": "reward",
                    "reward_type": "steal_gold",
                    "amount": stolen,
                    "balance_after": new_state["gold"],
                    "metadata": {"target_participant_id": target_id},
                }
            )
            return new_state, {"stolen_gold": stolen}, side_effects

        raise ArchetypeActionError(f"Unsupported action '{action}' for Luck & Speed")

    def compute_game_score(
        self, state: dict[str, Any], *, educational_score: int, config: dict[str, Any]
    ) -> int:
        return max(0, int(state.get("gold", 0)) * 2)
