import uuid
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import APIRouter, Depends, Header, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.config import (
    BOT_SHARED_SECRET,
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
    JWT_ALGORITHM,
    JWT_SECRET_KEY,
)
from app.database import AsyncSession, get_session
from app.models import User
from app.schemas import AuthRegisterRequest, AuthResponse, TelegramLoginRequest

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")
ph = PasswordHasher()


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode["exp"] = expire
    return jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_session),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise credentials_exception
        user_uuid = uuid.UUID(user_id)
    except (JWTError, ValidationError, ValueError):
        raise credentials_exception

    user = await db.get(User, user_uuid)
    if user is None:
        raise credentials_exception
    return user


@router.post(
    "/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED
)
async def register(
    req: AuthRegisterRequest, db: AsyncSession = Depends(get_session)
):
    existing = await db.scalar(
        select(User).where(
            (User.username == req.username) | (User.telegram_id == req.telegram_id)
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=400, detail="Username or Telegram ID already in use"
        )

    new_user = User(
        username=req.username,
        password_hash=ph.hash(req.password),
        telegram_id=req.telegram_id,
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    token = create_access_token({"sub": str(new_user.id)})
    return AuthResponse(access_token=token)


@router.post("/login", response_model=AuthResponse)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_session),
):
    user = await db.scalar(select(User).where(User.username == form_data.username))
    if user is None:
        # фитивная проверка дабы не палить наличие пользователя по времени ответа
        ph.hash("dummy")
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    try:
        ph.verify(user.password_hash, form_data.password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        raise HTTPException(status_code=400, detail="Incorrect username or password")

    token = create_access_token({"sub": str(user.id)})
    return AuthResponse(access_token=token)


@router.post("/telegram", response_model=AuthResponse)
async def telegram_login(
    req: TelegramLoginRequest,
    db: AsyncSession = Depends(get_session),
    x_bot_secret: str = Header(..., alias="X-Bot-Secret"),
):
    """Вход/регистрация по Telegram ID"""
    if x_bot_secret != BOT_SHARED_SECRET:
        raise HTTPException(status_code=403, detail="Forbidden")
    user = await db.scalar(select(User).where(User.telegram_id == req.telegram_id))
    if user is None:
        try:
            user = User(
                username=req.username,
                password_hash=ph.hash(uuid.uuid4().hex),
                telegram_id=req.telegram_id,
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
        except IntegrityError:
            await db.rollback()
            # username занят делаем уникальный суффикс
            user = User(
                username=f"{req.username}_{uuid.uuid4().hex[:6]}",
                password_hash=ph.hash(uuid.uuid4().hex),
                telegram_id=req.telegram_id,
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
    token = create_access_token({"sub": str(user.id)})
    return AuthResponse(access_token=token)