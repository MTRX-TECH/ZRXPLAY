import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.avatars.validator import sanitize_or_fallback_config
from app.database.models import (
    GameParticipant,
    GameRoom,
    PlayerAnswer,
    PlayerAvatar,
    PlayerGameState,
)
from app.game_engine.core.registry import get_archetype_engine


def build_host_leaderboard(db: Session, room: GameRoom) -> list[dict[str, Any]]:
    """Build the Host-only live leaderboard with documented tie-breaking rules.

    Tie-breaking order:
    1. final_score DESC
    2. educational_score DESC
    3. correct_count DESC
    4. total_response_time_ms ASC
    5. display_name ASC
    """
    participants = db.scalars(
        select(GameParticipant).where(
            GameParticipant.room_id == room.id,
            GameParticipant.is_removed.is_(False),
        )
    ).all()

    answers = db.scalars(select(PlayerAnswer).where(PlayerAnswer.room_id == room.id)).all()
    states = db.scalars(select(PlayerGameState).where(PlayerGameState.room_id == room.id)).all()
    avatars = db.scalars(select(PlayerAvatar).where(PlayerAvatar.room_id == room.id)).all()

    state_map = {s.participant_id: s.state_json for s in states}
    avatar_map = {a.participant_id: sanitize_or_fallback_config(db, a.configuration) for a in avatars}
    edu_scores: dict[uuid.UUID, int] = {}
    correct_counts: dict[uuid.UUID, int] = {}
    rt_totals: dict[uuid.UUID, int] = {}

    for ans in answers:
        pid = ans.participant_id
        edu_scores[pid] = edu_scores.get(pid, 0) + ans.total_points
        if ans.is_correct:
            correct_counts[pid] = correct_counts.get(pid, 0) + 1
        rt_totals[pid] = rt_totals.get(pid, 0) + ans.response_time_ms

    engine = get_archetype_engine(room.archetype)
    entries: list[dict[str, Any]] = []
    for p in participants:
        p_state = state_map.get(p.id, {})
        edu = edu_scores.get(p.id, 0)
        game_score = engine.compute_game_score(
            p_state, educational_score=edu, config=room.config_json
        )
        final_score = edu + game_score
        entries.append(
            {
                "participant_id": str(p.id),
                "display_name": p.display_name,
                "educational_score": edu,
                "game_score": game_score,
                "final_score": final_score,
                "correct_count": correct_counts.get(p.id, 0),
                "total_response_time_ms": rt_totals.get(p.id, 0),
                "is_connected": p.is_connected,
                "avatar": avatar_map.get(p.id) or sanitize_or_fallback_config(db, None),
            }
        )

    entries.sort(
        key=lambda x: (
            -x["final_score"],
            -x["educational_score"],
            -x["correct_count"],
            x["total_response_time_ms"],
            x["display_name"].lower(),
        )
    )
    for idx, item in enumerate(entries, start=1):
        item["rank"] = idx
    return entries
