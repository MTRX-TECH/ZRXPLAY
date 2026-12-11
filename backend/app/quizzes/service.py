import uuid
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import Quiz, QuizVersion


def serialize_quiz(quiz: Quiz, include_questions: bool = True) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": str(quiz.id),
        "host_id": str(quiz.host_id),
        "title": quiz.title,
        "description": quiz.description,
        "subject": quiz.subject,
        "category": quiz.category,
        "difficulty": quiz.difficulty,
        "language": quiz.language,
        "visibility": quiz.visibility,
        "cover_image_url": quiz.cover_image_url,
        "status": quiz.status,
        "default_timer_seconds": quiz.default_timer_seconds,
        "default_points": quiz.default_points,
        "current_version_number": quiz.current_version_number,
        "question_count": len(quiz.questions),
        "created_at": quiz.created_at.isoformat(),
        "updated_at": quiz.updated_at.isoformat(),
    }
    if include_questions:
        data["questions"] = [
            {
                "id": str(q.id),
                "order_index": q.order_index,
                "question_type": q.question_type,
                "question_text": q.question_text,
                "explanation": q.explanation,
                "timer_seconds": q.timer_seconds,
                "points": q.points,
                "options": [
                    {
                        "id": str(o.id),
                        "option_code": o.option_code,
                        "option_text": o.option_text,
                        "is_correct": o.is_correct,
                        "order_index": o.order_index,
                    }
                    for o in sorted(q.options, key=lambda x: x.order_index)
                ],
            }
            for q in sorted(quiz.questions, key=lambda x: x.order_index)
        ]
    return data


def create_immutable_quiz_snapshot(db: Session, quiz: Quiz, actor_id: uuid.UUID) -> QuizVersion:
    if not quiz.questions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot publish or snapshot a quiz with zero questions",
        )

    for q in quiz.questions:
        if len(q.options) < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Question '{q.question_text[:40]}' must have at least 2 options",
            )
        if sum(1 for o in q.options if o.is_correct) != 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Question '{q.question_text[:40]}' must have exactly 1 correct option",
            )

    next_ver = quiz.current_version_number + 1
    snapshot = {
        "quiz_id": str(quiz.id),
        "title": quiz.title,
        "subject": quiz.subject,
        "category": quiz.category,
        "difficulty": quiz.difficulty,
        "default_timer_seconds": quiz.default_timer_seconds,
        "default_points": quiz.default_points,
        "questions": [
            {
                "question_id": str(q.id),
                "order_index": q.order_index,
                "question_type": q.question_type,
                "question_text": q.question_text,
                "explanation": q.explanation,
                "timer_seconds": q.timer_seconds,
                "points": q.points,
                "options": [
                    {
                        "code": o.option_code,
                        "text": o.option_text,
                        "is_correct": o.is_correct,
                    }
                    for o in sorted(q.options, key=lambda x: x.order_index)
                ],
                "correct_option_code": next(o.option_code for o in q.options if o.is_correct),
            }
            for q in sorted(quiz.questions, key=lambda x: x.order_index)
        ],
    }

    version = QuizVersion(
        quiz_id=quiz.id,
        version_number=next_ver,
        snapshot_json=snapshot,
        created_by_id=actor_id,
    )
    quiz.current_version_number = next_ver
    db.add(version)
    db.flush()
    return version


def get_owned_quiz(db: Session, quiz_id: uuid.UUID, host_id: uuid.UUID, is_admin: bool = False) -> Quiz:
    quiz = db.scalar(select(Quiz).where(Quiz.id == quiz_id))
    if not quiz:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found")
    if not is_admin and quiz.host_id != host_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this quiz")
    return quiz
