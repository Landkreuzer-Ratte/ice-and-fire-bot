from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Optional  # noqa: UP035

from pydantic import BaseModel, ConfigDict, Field

# Auth schemas

class AuthRegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6, max_length=128)
    telegram_id: int

    model_config = ConfigDict(from_attributes=True)


class AuthLoginRequest(BaseModel):
    username: str
    password: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# Game schemas

class Option(BaseModel):
    text: str


class GameQuestionResponse(BaseModel):
    id: uuid.UUID
    question_text: str
    options: List[Option]

    model_config = ConfigDict(from_attributes=True)


class GameStartResponse(BaseModel):
    game_id: uuid.UUID
    question: GameQuestionResponse


class AnswerRequest(BaseModel):
    question_id: uuid.UUID
    option_index: int = Field(ge=0)


class AnswerResponse(BaseModel):
    correct: bool
    correct_option_index: int


class GameStatsResponse(BaseModel):
    game_id: uuid.UUID
    score: int
    total_questions: int
    correct_answers: int
    finished_at: Optional[datetime] = None


# Agreement schemas

class AgreementResponse(BaseModel):
    id: int
    version: int
    text: str

    model_config = ConfigDict(from_attributes=True)


class AcceptAgreementRequest(BaseModel):
    agreement_id: int


class AgreementStatusResponse(BaseModel):
    has_latest: bool
    agreement_id: Optional[int] = None
    version: Optional[int] = None


class LeaderboardEntry(BaseModel):
    user_id: uuid.UUID
    username: str
    score: int

    model_config = ConfigDict(from_attributes=True)


class TelegramLoginRequest(BaseModel):
    telegram_id: int
    username: str = Field(min_length=1, max_length=255)