from app.game_engine.archetypes.economy_idle.engine import EconomyIdleEngine
from app.game_engine.archetypes.last_player_standing.engine import LastPlayerStandingEngine
from app.game_engine.archetypes.luck_speed.engine import LuckSpeedEngine
from app.game_engine.archetypes.mystery_escape.engine import MysteryEscapeEngine
from app.game_engine.archetypes.race.engine import RaceEngine
from app.game_engine.archetypes.sabotage.engine import SabotageEngine
from app.game_engine.archetypes.space_expedition.engine import SpaceExpeditionEngine
from app.game_engine.archetypes.strategy_defense.engine import StrategyDefenseEngine
from app.game_engine.archetypes.survival_challenge.engine import SurvivalChallengeEngine
from app.game_engine.archetypes.team_quest.engine import TeamQuestEngine
from app.game_engine.core.base_archetype import BaseArchetypeEngine

ARCHETYPE_ENGINES: dict[str, BaseArchetypeEngine] = {
    "luck_speed": LuckSpeedEngine(),
    "sabotage": SabotageEngine(),
    "race": RaceEngine(),
    "strategy_defense": StrategyDefenseEngine(),
    "economy_idle": EconomyIdleEngine(),
    "mystery_escape": MysteryEscapeEngine(),
    "survival_challenge": SurvivalChallengeEngine(),
    "space_expedition": SpaceExpeditionEngine(),
    "last_player_standing": LastPlayerStandingEngine(),
    "team_quest": TeamQuestEngine(),
}


def get_archetype_engine(archetype_id: str) -> BaseArchetypeEngine:
    engine = ARCHETYPE_ENGINES.get(archetype_id)
    if not engine:
        raise ValueError(f"Unknown game archetype: {archetype_id}")
    return engine


def list_archetypes_metadata() -> list[dict[str, str]]:
    return [
        {
            "id": e.archetype_id,
            "name": e.display_name,
            "scoring_formula": e.scoring_formula_doc,
        }
        for e in ARCHETYPE_ENGINES.values()
    ]
