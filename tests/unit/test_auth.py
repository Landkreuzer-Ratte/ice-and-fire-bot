"""Unit-тесты для JWT, create_access_token, get_current_user."""
from __future__ import annotations

import uuid
from datetime import timedelta
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from jose import jwt

from app.config import JWT_ALGORITHM, JWT_SECRET_KEY
from app.routers.auth import create_access_token, get_current_user


class TestCreateAccessToken:
    def test_token_contains_sub(self):
        user_id = uuid.uuid4()
        token = create_access_token({"sub": str(user_id)})
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        assert payload["sub"] == str(user_id)

    def test_token_contains_exp(self):
        token = create_access_token({"sub": str(uuid.uuid4())})
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        assert "exp" in payload


class TestGetCurrentUser:
    async def test_valid_token_returns_user(self, make_user):
        user = make_user()
        db = AsyncMock()
        db.get = AsyncMock(return_value=user)

        token = create_access_token({"sub": str(user.id)})
        result = await get_current_user(token=token, db=db)

        assert result is user
        db.get.assert_awaited_once()

    async def test_expired_token_raises_401(self):
        token = create_access_token(
            {"sub": str(uuid.uuid4())},
            expires_delta=timedelta(seconds=-1),  # уже истёк
        )
        db = AsyncMock()
        with pytest.raises(HTTPException) as exc:
            await get_current_user(token=token, db=db)
        assert exc.value.status_code == 401

    async def test_malformed_token_raises_401(self):
        db = AsyncMock()
        with pytest.raises(HTTPException) as exc:
            await get_current_user(token="not-a-jwt", db=db)
        assert exc.value.status_code == 401

    async def test_token_without_sub_raises_401(self):
        token = jwt.encode(
            {"exp": 9999999999},
            JWT_SECRET_KEY,
            algorithm=JWT_ALGORITHM,
        )
        db = AsyncMock()
        with pytest.raises(HTTPException) as exc:
            await get_current_user(token=token, db=db)
        assert exc.value.status_code == 401

    async def test_token_with_invalid_uuid_sub_raises_401(self):
        token = jwt.encode(
            {"sub": "not-a-uuid"},
            JWT_SECRET_KEY,
            algorithm=JWT_ALGORITHM,
        )
        db = AsyncMock()
        with pytest.raises(HTTPException) as exc:
            await get_current_user(token=token, db=db)
        assert exc.value.status_code == 401

    async def test_unknown_user_raises_401(self):
        db = AsyncMock()
        db.get = AsyncMock(return_value=None)  # user не найден
        token = create_access_token({"sub": str(uuid.uuid4())})
        with pytest.raises(HTTPException) as exc:
            await get_current_user(token=token, db=db)
        assert exc.value.status_code == 401