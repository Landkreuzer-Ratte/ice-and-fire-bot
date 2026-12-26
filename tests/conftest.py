from __future__ import annotations

import uuid
from unittest.mock import AsyncMock

import pytest

from app.models import Game, GameQuestion, User


@pytest.fixture
def make_user():
    def _make(
        username: str = "testuser",
        telegram_id: int = 123456,
    ) -> User:
        return User(
            id=uuid.uuid4(),
            username=username,
            password_hash="$argon2id$v=19$m=65536,t=3,p=4$dummy",
            telegram_id=telegram_id,
        )
    return _make


@pytest.fixture
def make_game(make_user):
    def _make(user: User | None = None) -> Game:
        u = user or make_user()
        return Game(id=uuid.uuid4(), player_id=u.id, score=0)
    return _make


@pytest.fixture
def make_question():
    """0 - правильная"""
    def _make(
        game_id: uuid.UUID,
        correct_index: int = 0,
        position: int = 0,
    ) -> GameQuestion:
        options = [
            {"text": "Option A", "is_correct": correct_index == 0},
            {"text": "Option B", "is_correct": correct_index == 1},
            {"text": "Option C", "is_correct": correct_index == 2},
            {"text": "Option D", "is_correct": correct_index == 3},
        ]
        return GameQuestion(
            id=uuid.uuid4(),
            game_id=game_id,
            position=position,
            question_text="What is the words of House Stark?",
            options_json=options,
            answer_json={"correct_option_index": correct_index},
        )
    return _make


@pytest.fixture
def mock_db():
    db = AsyncMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()
    db.rollback = AsyncMock()
    return db