import uuid
from typing import Any

from sqlalchemy import case, func, select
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


def build_host_leaderboard(
    db: Session,
    room: GameRoom,
    *,
    include_avatars: bool = True,
) -> list[dict[str, Any]]:
    """Build the Host-only live leaderboard using SQL aggregation.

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

    agg_rows = db.execute(
        select(
            PlayerAnswer.participant_id,
            func.coalesce(func.sum(PlayerAnswer.total_points), 0).label("edu_score"),
            func.coalesce(
                func.sum(case((PlayerAnswer.is_correct.is_(True), 1), else_=0)), 0
            ).label("correct_cnt"),
            func.coalesce(func.sum(PlayerAnswer.response_time_ms), 0).label("rt_total"),
        )
        .where(PlayerAnswer.room_id == room.id)
        .group_by(PlayerAnswer.participant_id)
    ).all()

    agg_map: dict[uuid.UUID, tuple[int, int, int]] = {
        row.participant_id: (int(row.edu_score), int(row.correct_cnt), int(row.rt_total))
        for row in agg_rows
    }

    states = db.scalars(select(PlayerGameState).where(PlayerGameState.room_id == room.id)).all()
    state_map = {s.participant_id: s.state_json for s in states}

    avatar_map: dict[uuid.UUID, dict[str, str]] = {}
    if include_avatars:
        avatars = db.scalars(select(PlayerAvatar).where(PlayerAvatar.room_id == room.id)).all()
        avatar_map = {
            a.participant_id: sanitize_or_fallback_config(db, a.configuration) for a in avatars
        }

    engine = get_archetype_engine(room.archetype)
    entries: list[dict[str, Any]] = []
    for p in participants:
        p_state = state_map.get(p.id, {})
        edu, correct_cnt, rt_total = agg_map.get(p.id, (0, 0, 0))
        game_score = engine.compute_game_score(
            p_state, educational_score=edu, config=room.config_json
        )
        final_score = edu + game_score
        entry: dict[str, Any] = {
            "participant_id": str(p.id),
            "display_name": p.display_name,
            "educational_score": edu,
            "game_score": game_score,
            "final_score": final_score,
            "correct_count": correct_cnt,
            "total_response_time_ms": rt_total,
            "is_connected": p.is_connected,
        }
        if include_avatars:
            entry["avatar"] = avatar_map.get(p.id) or sanitize_or_fallback_config(db, None)
        entries.append(entry)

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
