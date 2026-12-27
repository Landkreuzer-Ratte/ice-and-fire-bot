"""Интеграционный тест: полный сценарий «/start первый вопрос» через HTTP API"""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.database import get_session
from app.main import app
from app.models import GameQuestion, User
from app.routers.auth import get_current_user
from app.routers.games import api_service


@pytest.fixture
def test_user():
    return User(
        id=uuid.uuid4(),
        username="integration_user",
        password_hash="dummy",
        telegram_id=111111111,
    )


@pytest.fixture
def test_question():
    return GameQuestion(
        id=uuid.uuid4(),
        game_id=uuid.uuid4(),
        position=0,
        question_text="What are the words of House Stark?",
        options_json=[
            {"text": "Winter is coming", "is_correct": True},
            {"text": "Fire and blood", "is_correct": False},
            {"text": "Hear me roar", "is_correct": False},
            {"text": "Ours is the fury", "is_correct": False},
        ],
        answer_json={"correct_option_index": 0},
    )


@pytest.fixture
async def client(test_user):
    app.dependency_overrides[get_current_user] = lambda: test_user

    db_mock = AsyncMock()
    db_mock.add = MagicMock()
    db_mock.commit = AsyncMock()
    db_mock.rollback = AsyncMock()

    async def fake_refresh(obj):
        """Эмулируем DB: если id не задан — присваиваем UUID."""
        if getattr(obj, "id", None) is None:
            obj.id = uuid.uuid4()

    db_mock.refresh = AsyncMock(side_effect=fake_refresh)

    async def fake_session():
        yield db_mock

    app.dependency_overrides[get_session] = fake_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c

    app.dependency_overrides.clear()


async def test_start_game_user_story(
    client, test_user, test_question, monkeypatch
):
    """
    User story: «Когда я запускаю команду /start, я хочу начать игру
    и сразу увидеть первый вопрос».

    Проверяем через HTTP:
    - POST /games/start - 200
    - в ответе есть game_id и question
    - 4 опции в правильном порядке
    """

    async def fake_generate(game_id, db, count=10):
        q = test_question
        q.game_id = game_id
        return [q]

    monkeypatch.setattr(
        api_service, "generate_questions_for_game", fake_generate
    )

    resp = await client.post("/games/start")

    assert resp.status_code == 200, resp.text
    data = resp.json()

    assert "game_id" in data
    assert "question" in data

    question = data["question"]
    assert question["question_text"] == test_question.question_text
    assert len(question["options"]) == 4
    assert [o["text"] for o in question["options"]] == [
        "Winter is coming",
        "Fire and blood",
        "Hear me roar",
        "Ours is the fury",
    ]

    raw = str(data)
    assert "is_correct" not in raw
    assert "correct_option_index" not in raw