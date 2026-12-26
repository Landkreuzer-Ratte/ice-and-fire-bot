from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Literal, Optional  # noqa: UP035

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    username: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )

    games: Mapped[List["Game"]] = relationship(
        "Game", back_populates="player", cascade="all, delete-orphan"
    )
    agreements: Mapped[List["UserAgreement"]] = relationship(
        "UserAgreement", back_populates="user", cascade="all, delete-orphan"
    )


class Game(Base):
    __tablename__ = "games"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    player_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    status: Mapped[Literal["active", "finished"]] = mapped_column(
        Enum("active", "finished", name="game_status"),
        nullable=False,
        default="active",
    )
    score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
    finished_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    __table_args__ = (
        CheckConstraint(
            "(status = 'active' AND finished_at IS NULL) "
            "OR (status = 'finished' AND finished_at IS NOT NULL)",
            name="chk_game_status_finished",
        ),
    )

    player: Mapped["User"] = relationship("User", back_populates="games")
    questions: Mapped[List["GameQuestion"]] = relationship(
        "GameQuestion", back_populates="game", cascade="all, delete-orphan"
    )
    answers: Mapped[List["GameAnswer"]] = relationship(
        "GameAnswer", back_populates="game", cascade="all, delete-orphan"
    )


class GameQuestion(Base):
    __tablename__ = "game_questions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    game_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("games.id", ondelete="CASCADE"),
        nullable=False,
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    options_json: Mapped[list] = mapped_column(JSON, nullable=False)
    answer_json: Mapped[dict] = mapped_column(JSON, nullable=False)

    __table_args__ = (
        UniqueConstraint("id", "game_id", name="uq_game_question_id_game"),
    )

    game: Mapped["Game"] = relationship("Game", back_populates="questions")
    answers: Mapped[List["GameAnswer"]] = relationship(
    "GameAnswer",
    back_populates="question",
    cascade="all, delete-orphan",
    overlaps="answers,game",
)


class GameAnswer(Base):
    __tablename__ = "game_answers"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    game_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("games.id", ondelete="CASCADE"),
        nullable=False,
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False
    )
    option_index: Mapped[int] = mapped_column(Integer, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    answered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )

    __table_args__ = (
        UniqueConstraint(
            "game_id", "question_id", name="uq_game_answer_game_question"
        ),
        ForeignKeyConstraint(
            ["question_id", "game_id"],
            ["game_questions.id", "game_questions.game_id"],
            ondelete="CASCADE",
            name="fk_game_answer_question",
        ),
        CheckConstraint("option_index >= 0", name="chk_game_answer_option_index"),
    )

    game: Mapped["Game"] = relationship(
    "Game",
    back_populates="answers",
    overlaps="answers",
)
    question: Mapped["GameQuestion"] = relationship(
    "GameQuestion",
    back_populates="answers",
    overlaps="answers,game",
)


class Agreement(Base):
    __tablename__ = "agreements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    version: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)

    user_agreements: Mapped[List["UserAgreement"]] = relationship(
        "UserAgreement",
        back_populates="agreement",
        cascade="all, delete-orphan",
    )


class UserAgreement(Base):
    __tablename__ = "user_agreements"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    agreement_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("agreements.id", ondelete="RESTRICT"),
        primary_key=True,
    )
    accepted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )

    user: Mapped["User"] = relationship("User", back_populates="agreements")
    agreement: Mapped["Agreement"] = relationship(
        "Agreement", back_populates="user_agreements"
    )