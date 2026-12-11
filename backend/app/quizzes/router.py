import uuid
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import GameRoom, Question, QuestionOption, Quiz, User
from app.database.session import get_db
from app.quizzes.importer import parse_questions_from_text
from app.quizzes.schemas import (
    QuestionIn,
    QuestionUpdateIn,
    QuizCreateIn,
    QuizUpdateIn,
    ReorderQuestionsIn,
)
from app.quizzes.service import (
    create_immutable_quiz_snapshot,
    get_owned_quiz,
    serialize_quiz,
)
from app.security.dependencies import require_host_or_admin

router = APIRouter(tags=["Quiz Studio"])


@router.get("/quizzes")
def list_my_quizzes(
    search: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    subject: Optional[str] = Query(default=None),
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    stmt = select(Quiz).where(Quiz.host_id == user.id)
    if status_filter:
        stmt = stmt.where(Quiz.status == status_filter)
    if subject:
        stmt = stmt.where(Quiz.subject == subject)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(Quiz.title.ilike(pattern))
    stmt = stmt.order_by(Quiz.updated_at.desc())
    quizzes = db.scalars(stmt).all()
    return [serialize_quiz(q, include_questions=False) for q in quizzes]


@router.post("/quizzes", status_code=status.HTTP_201_CREATED)
def create_quiz(
    payload: QuizCreateIn,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    quiz = Quiz(
        host_id=user.id,
        title=payload.title.strip(),
        description=payload.description.strip() if payload.description else None,
        subject=payload.subject.strip(),
        category=payload.category.strip(),
        difficulty=payload.difficulty,
        language=payload.language,
        visibility=payload.visibility,
        cover_image_url=payload.cover_image_url,
        default_timer_seconds=payload.default_timer_seconds,
        default_points=payload.default_points,
        status="draft",
    )
    db.add(quiz)
    db.commit()
    db.refresh(quiz)
    return serialize_quiz(quiz)


@router.get("/quizzes/{quiz_id}")
def get_quiz(
    quiz_id: uuid.UUID,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    quiz = get_owned_quiz(db, quiz_id, user.id, is_admin=(user.role == "super_admin"))
    return serialize_quiz(quiz)


@router.patch("/quizzes/{quiz_id}")
def update_quiz(
    quiz_id: uuid.UUID,
    payload: QuizUpdateIn,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    quiz = get_owned_quiz(db, quiz_id, user.id, is_admin=(user.role == "super_admin"))
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(quiz, field, value.strip() if isinstance(value, str) else value)
    db.commit()
    db.refresh(quiz)
    return serialize_quiz(quiz)


@router.delete("/quizzes/{quiz_id}")
def delete_quiz(
    quiz_id: uuid.UUID,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    quiz = get_owned_quiz(db, quiz_id, user.id, is_admin=(user.role == "super_admin"))
    in_use = db.scalar(select(GameRoom.id).where(GameRoom.quiz_id == quiz.id).limit(1))
    if in_use:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Quiz has associated game rooms and cannot be deleted; archive it instead.",
        )
    db.delete(quiz)
    db.commit()
    return {"message": "Quiz deleted"}


@router.post("/quizzes/{quiz_id}/duplicate", status_code=status.HTTP_201_CREATED)
def duplicate_quiz(
    quiz_id: uuid.UUID,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    src = get_owned_quiz(db, quiz_id, user.id, is_admin=(user.role == "super_admin"))
    copy_quiz = Quiz(
        host_id=user.id,
        title=f"{src.title} (Copy)",
        description=src.description,
        subject=src.subject,
        category=src.category,
        difficulty=src.difficulty,
        language=src.language,
        visibility=src.visibility,
        cover_image_url=src.cover_image_url,
        default_timer_seconds=src.default_timer_seconds,
        default_points=src.default_points,
        status="draft",
    )
    db.add(copy_quiz)
    db.flush()

    for q in sorted(src.questions, key=lambda x: x.order_index):
        new_q = Question(
            quiz_id=copy_quiz.id,
            order_index=q.order_index,
            question_type=q.question_type,
            question_text=q.question_text,
            explanation=q.explanation,
            timer_seconds=q.timer_seconds,
            points=q.points,
        )
        db.add(new_q)
        db.flush()
        for opt in sorted(q.options, key=lambda x: x.order_index):
            db.add(
                QuestionOption(
                    question_id=new_q.id,
                    option_code=opt.option_code,
                    option_text=opt.option_text,
                    is_correct=opt.is_correct,
                    order_index=opt.order_index,
                )
            )

    db.commit()
    db.refresh(copy_quiz)
    return serialize_quiz(copy_quiz)


@router.post("/quizzes/{quiz_id}/publish")
def publish_quiz(
    quiz_id: uuid.UUID,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    quiz = get_owned_quiz(db, quiz_id, user.id, is_admin=(user.role == "super_admin"))
    version = create_immutable_quiz_snapshot(db, quiz, user.id)
    quiz.status = "published"
    db.commit()
    db.refresh(quiz)
    res = serialize_quiz(quiz)
    res["published_version_id"] = str(version.id)
    return res


@router.post("/quizzes/{quiz_id}/archive")
def archive_quiz(
    quiz_id: uuid.UUID,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    quiz = get_owned_quiz(db, quiz_id, user.id, is_admin=(user.role == "super_admin"))
    quiz.status = "archived"
    db.commit()
    db.refresh(quiz)
    return serialize_quiz(quiz)


@router.post("/quizzes/{quiz_id}/questions", status_code=status.HTTP_201_CREATED)
def add_question(
    quiz_id: uuid.UUID,
    payload: QuestionIn,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    quiz = get_owned_quiz(db, quiz_id, user.id, is_admin=(user.role == "super_admin"))
    next_index = len(quiz.questions)
    q = Question(
        quiz_id=quiz.id,
        order_index=next_index,
        question_type=payload.question_type,
        question_text=payload.question_text.strip(),
        explanation=payload.explanation.strip() if payload.explanation else None,
        timer_seconds=payload.timer_seconds,
        points=payload.points,
    )
    db.add(q)
    db.flush()

    for idx, opt in enumerate(payload.options):
        db.add(
            QuestionOption(
                question_id=q.id,
                option_code=opt.option_code,
                option_text=opt.option_text.strip(),
                is_correct=opt.is_correct,
                order_index=idx,
            )
        )

    db.commit()
    db.refresh(quiz)
    return serialize_quiz(quiz)


@router.post("/quizzes/{quiz_id}/questions/import-text", status_code=status.HTTP_201_CREATED)
def import_questions_from_text(
    quiz_id: uuid.UUID,
    payload: dict[str, str],
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    raw_text = payload.get("raw_text", "")
    if not raw_text.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="raw_text is required")

    quiz = get_owned_quiz(db, quiz_id, user.id, is_admin=(user.role == "super_admin"))
    try:
        parsed = parse_questions_from_text(
            raw_text,
            default_timer_seconds=quiz.default_timer_seconds,
            default_points=quiz.default_points,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    next_index = len(quiz.questions)
    for item in parsed:
        q = Question(
            quiz_id=quiz.id,
            order_index=next_index,
            question_type=item.question_type,
            question_text=item.question_text,
            explanation=item.explanation,
            timer_seconds=item.timer_seconds,
            points=item.points,
        )
        db.add(q)
        db.flush()
        for opt_idx, opt in enumerate(item.options):
            db.add(
                QuestionOption(
                    question_id=q.id,
                    option_code=opt.option_code,
                    option_text=opt.option_text,
                    is_correct=opt.is_correct,
                    order_index=opt_idx,
                )
            )
        next_index += 1

    db.commit()
    db.refresh(quiz)
    res = serialize_quiz(quiz)
    res["imported_count"] = len(parsed)
    return res


@router.post("/quizzes/{quiz_id}/questions/reorder")
def reorder_questions(
    quiz_id: uuid.UUID,
    payload: ReorderQuestionsIn,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    quiz = get_owned_quiz(db, quiz_id, user.id, is_admin=(user.role == "super_admin"))
    q_map = {str(q.id): q for q in quiz.questions}
    for idx, qid in enumerate(payload.question_ids):
        if qid in q_map:
            q_map[qid].order_index = idx
    db.commit()
    db.refresh(quiz)
    return serialize_quiz(quiz)


@router.patch("/questions/{question_id}")
def update_question(
    question_id: uuid.UUID,
    payload: QuestionUpdateIn,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    question = db.scalar(select(Question).where(Question.id == question_id))
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")
    quiz = get_owned_quiz(db, question.quiz_id, user.id, is_admin=(user.role == "super_admin"))

    if payload.question_type is not None:
        question.question_type = payload.question_type
    if payload.question_text is not None:
        question.question_text = payload.question_text.strip()
    if payload.explanation is not None:
        question.explanation = payload.explanation.strip()
    if payload.timer_seconds is not None:
        question.timer_seconds = payload.timer_seconds
    if payload.points is not None:
        question.points = payload.points

    if payload.options is not None:
        validated = QuestionIn(
            question_type=question.question_type,
            question_text=question.question_text,
            explanation=question.explanation,
            timer_seconds=question.timer_seconds,
            points=question.points,
            options=payload.options,
        )
        for existing_opt in list(question.options):
            db.delete(existing_opt)
        db.flush()
        for idx, opt in enumerate(validated.options):
            db.add(
                QuestionOption(
                    question_id=question.id,
                    option_code=opt.option_code,
                    option_text=opt.option_text.strip(),
                    is_correct=opt.is_correct,
                    order_index=idx,
                )
            )

    db.commit()
    db.refresh(quiz)
    return serialize_quiz(quiz)


@router.delete("/questions/{question_id}")
def delete_question(
    question_id: uuid.UUID,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    question = db.scalar(select(Question).where(Question.id == question_id))
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")
    quiz = get_owned_quiz(db, question.quiz_id, user.id, is_admin=(user.role == "super_admin"))
    db.delete(question)
    db.flush()
    remaining = sorted(
        [q for q in quiz.questions if q.id != question_id], key=lambda x: x.order_index
    )
    for idx, q in enumerate(remaining):
        q.order_index = idx
    db.commit()
    db.refresh(quiz)
    return serialize_quiz(quiz)
