from typing import Any, Optional

from pydantic import BaseModel, Field


class RoomCreateIn(BaseModel):
    quiz_id: str
    archetype: str = Field(
        pattern="^(luck_speed|sabotage|race|strategy_defense|economy_idle|mystery_escape|survival_challenge|space_expedition|last_player_standing|team_quest)$"
    )
    max_players: int = Field(default=50, ge=2, le=200)
    question_timer_override: Optional[int] = Field(default=None, ge=5, le=300)
    config_json: dict[str, Any] = Field(default_factory=dict)


class RemovePlayerIn(BaseModel):
    participant_id: str
