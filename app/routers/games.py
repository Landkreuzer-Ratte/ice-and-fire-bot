import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import and_, func, select, update
from sqlalchemy.exc import IntegrityError

from app.database import AsyncSession, get_session
from app.models import Game, GameAnswer, GameQuestion, User
from app.routers.auth import get_current_user
from app.schemas import (
    AnswerRequest,
    AnswerResponse,
    GameQuestionResponse,
    GameStartResponse,
    GameStatsResponse,
    LeaderboardEntry,
    Option,
)
from app.services.external_api import ExternalAPIService

router = APIRouter()
api_service = ExternalAPIService()


@router.get("/leaderboard", response_model=list[LeaderboardEntry])
async def leaderboard(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
    limit: int = 10,
):
    """Топ игроков по сумме очков во всех завершённых играх"""
    subq = (
        select(
            Game.player_id.label("player_id"),
            func.sum(Game.score).label("total_score"),
        )
        .where(Game.status == "finished")
        .group_by(Game.player_id)
        .subquery()
    )
    rows = await db.execute(
        select(User.id, User.username, subq.c.total_score)
        .join(subq, subq.c.player_id == User.id)
        .order_by(subq.c.total_score.desc())
        .limit(limit)
    )
    return [
        LeaderboardEntry(user_id=r[0], username=r[1], score=int(r[2] or 0))
        for r in rows
    ]

def _to_question_response(q: GameQuestion) -> GameQuestionResponse:
    """Convert ORM question to public DTO – strips ``is_correct``."""
    return GameQuestionResponse(
        id=q.id,
        question_text=q.question_text,
        options=[Option(text=opt["text"]) for opt in q.options_json],
    )


@router.post("/start", response_model=GameStartResponse)
async def start_game(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    game = Game(player_id=user.id)
    db.add(game)
    await db.commit()
    await db.refresh(game)

    questions = await api_service.generate_questions_for_game(game.id, db)
    if not questions:
        raise HTTPException(status_code=500, detail="Failed to generate questions")

    return GameStartResponse(
        game_id=game.id, question=_to_question_response(questions[0])
    )


@router.post("/{game_id}/next", response_model=GameQuestionResponse)
async def next_question(
    game_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    game = await db.scalar(
        select(Game).where(
            and_(
                Game.id == game_id,
                Game.player_id == user.id,
                Game.status == "active",
            )
        )
    )
    if game is None:
        raise HTTPException(status_code=404, detail="Game not found or not active")

    answered_subq = select(GameAnswer.question_id).where(
        GameAnswer.game_id == game.id
    )
    question = await db.scalar(
        select(GameQuestion)
        .where(
            GameQuestion.game_id == game.id,
            GameQuestion.id.not_in(answered_subq),
        )
        .order_by(GameQuestion.position, GameQuestion.id)
        .limit(1)
    )
    if question is None:
        raise HTTPException(status_code=404, detail="No more questions")
    return _to_question_response(question)


@router.post("/{game_id}/answer", response_model=AnswerResponse)
async def answer_question(
    game_id: uuid.UUID,
    req: AnswerRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    game = await db.scalar(
        select(Game).where(
            and_(
                Game.id == game_id,
                Game.player_id == user.id,
                Game.status == "active",
            )
        )
    )
    if game is None:
        raise HTTPException(status_code=404, detail="Game not found or not active")

    question = await db.scalar(
        select(GameQuestion).where(
            and_(
                GameQuestion.id == req.question_id,
                GameQuestion.game_id == game.id,
            )
        )
    )
    if question is None:
        raise HTTPException(status_code=404, detail="Question not found")

    options = question.options_json or []
    if not (0 <= req.option_index < len(options)):
        raise HTTPException(status_code=400, detail="Invalid option_index")

    existing = await db.scalar(
        select(GameAnswer).where(
            and_(
                GameAnswer.game_id == game.id,
                GameAnswer.question_id == question.id,
            )
        )
    )
    if existing is not None:
        raise HTTPException(status_code=409, detail="Question already answered")

    correct_index = question.answer_json["correct_option_index"]
    is_correct = correct_index == req.option_index

    db.add(
        GameAnswer(
            game_id=game.id,
            question_id=question.id,
            option_index=req.option_index,
            is_correct=is_correct,
        )
    )
    if is_correct:
        # Atomic increment — avoids lost update under concurrency.
        await db.execute(
            update(Game).where(Game.id == game.id).values(score=Game.score + 1)
        )

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Question already answered")

    total = await db.scalar(
        select(func.count())
        .select_from(GameQuestion)
        .where(GameQuestion.game_id == game.id)
    )
    answered = await db.scalar(
        select(func.count())
        .select_from(GameAnswer)
        .where(GameAnswer.game_id == game.id)
    )
    if total is not None and answered is not None and answered >= total:
        await db.execute(
            update(Game)
            .where(and_(Game.id == game.id, Game.status == "active"))
            .values(status="finished", finished_at=datetime.now(timezone.utc))
        )
        await db.commit()

    return AnswerResponse(correct=is_correct, correct_option_index=correct_index)


@router.get("/{game_id}/stats", response_model=GameStatsResponse)
async def game_stats(
    game_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    game = await db.scalar(
        select(Game).where(and_(Game.id == game_id, Game.player_id == user.id))
    )
    if game is None:
        raise HTTPException(status_code=404, detail="Game not found")

    total = await db.scalar(
        select(func.count())
        .select_from(GameQuestion)
        .where(GameQuestion.game_id == game.id)
    )
    correct = await db.scalar(
        select(func.count())
        .select_from(GameAnswer)
        .where(
            and_(GameAnswer.game_id == game.id, GameAnswer.is_correct == True)  # noqa: E712
        )
    )

    return GameStatsResponse(
        game_id=game.id,
        score=game.score,
        total_questions=total or 0,
        correct_answers=correct or 0,
        finished_at=game.finished_at,
    )