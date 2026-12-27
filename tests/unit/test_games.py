"""Unit-тесты _to_question_response и answer_question."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.models import Game, GameAnswer, GameQuestion
from app.routers.games import _to_question_response, answer_question


class TestToQuestionResponse:
    def test_strips_is_correct_flag(self, make_question):
        q = make_question(game_id=uuid.uuid4(), correct_index=2)
        resp = _to_question_response(q)

        assert resp.id == q.id
        assert resp.question_text == q.question_text
        assert len(resp.options) == 4
        for opt in resp.options:
            assert not hasattr(opt, "is_correct")

    def test_preserves_option_order(self, make_question):
        q = make_question(game_id=uuid.uuid4(), correct_index=1)
        resp = _to_question_response(q)
        assert [o.text for o in resp.options] == [
            "Option A", "Option B", "Option C", "Option D",
        ]


class TestAnswerQuestion:
    @pytest.fixture
    def setup(self, make_user, make_game, make_question):
        """Возвращает (user, game, question, db_mock)."""
        user = make_user()
        game = make_game(user=user)
        question = make_question(game_id=game.id, correct_index=2)

        db = AsyncMock()
        db.scalar = AsyncMock(side_effect=[game, question, None])
        db.scalar_count = AsyncMock()
        return user, game, question, db

    async def test_correct_answer_increments_score(
        self, setup, make_question
    ):
        from app.schemas import AnswerRequest

        user, game, question, db = setup
        req = AnswerRequest(question_id=question.id, option_index=2)

        db.scalar = AsyncMock(side_effect=[game, question, None, 1, 1])

        result = await answer_question(
            game_id=game.id, req=req, user=user, db=db
        )

        assert result.correct is True
        assert result.correct_option_index == 2
        db.execute.assert_awaited()  # был UPDATE score

    async def test_wrong_answer_returns_correct_index(
        self, setup
    ):
        from app.schemas import AnswerRequest

        user, game, question, db = setup
        req = AnswerRequest(question_id=question.id, option_index=0)

        db.scalar = AsyncMock(side_effect=[game, question, None, 1, 1])

        result = await answer_question(
            game_id=game.id, req=req, user=user, db=db
        )

        assert result.correct is False
        assert result.correct_option_index == 2

    async def test_invalid_option_index_raises_400(self, setup):
        from app.schemas import AnswerRequest

        user, game, question, db = setup
        req = AnswerRequest(question_id=question.id, option_index=99)

        with pytest.raises(HTTPException) as exc:
            await answer_question(
                game_id=game.id, req=req, user=user, db=db
            )
        assert exc.value.status_code == 400

    async def test_already_answered_raises_409(
        self, setup, make_question
    ):
        from app.schemas import AnswerRequest

        user, game, question, db = setup
        existing = GameAnswer(
            id=uuid.uuid4(),
            game_id=game.id,
            question_id=question.id,
            option_index=0,
            is_correct=True,
        )
        req = AnswerRequest(question_id=question.id, option_index=2)

        db.scalar = AsyncMock(side_effect=[game, question, existing])

        with pytest.raises(HTTPException) as exc:
            await answer_question(
                game_id=game.id, req=req, user=user, db=db
            )
        assert exc.value.status_code == 409

    async def test_game_not_found_or_inactive_raises_404(self, make_user):
        from app.schemas import AnswerRequest

        user = make_user()
        db = AsyncMock()
        db.scalar = AsyncMock(return_value=None)
        req = AnswerRequest(question_id=uuid.uuid4(), option_index=0)

        with pytest.raises(HTTPException) as exc:
            await answer_question(
                game_id=uuid.uuid4(), req=req, user=user, db=db
            )
        assert exc.value.status_code == 404

    async def test_question_not_found_raises_404(self, setup):
        from app.schemas import AnswerRequest

        user, game, question, db = setup
        req = AnswerRequest(question_id=uuid.uuid4(), option_index=0)
        db.scalar = AsyncMock(side_effect=[game, None])  # game ok, question None

        with pytest.raises(HTTPException) as exc:
            await answer_question(
                game_id=game.id, req=req, user=user, db=db
            )
        assert exc.value.status_code == 404