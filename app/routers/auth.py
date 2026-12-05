"""Authentication endpoints.

The endpoints are intentionally minimal – we only support registration
and login.  Passwords are hashed with Argon2 and JWT tokens are
generated for subsequent authenticated requests.
"""

from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from argon2 import PasswordHasher
from jose import JWTError, jwt
from pydantic import ValidationError
import uuid

from app.schemas import AuthRegisterRequest, AuthLoginRequest, AuthResponse
from app.models import User
from app.database import AsyncSessionLocal, AsyncSession, init_db
from app.database import get_session
from app.config import JWT_SECRET_KEY, JWT_ALGORITHM, JWT_ACCESS_TOKEN_EXPIRE_MINUTES

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")
ph = PasswordHasher()


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=JWT_ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode["exp"] = expire
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return encoded_jwt


async def get_current_user(token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_session)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        user_id: str | None = payload.get("sub")
        if user_id is None:
            raise credentials_exception
        user_uuid = uuid.UUID(user_id)
    except (JWTError, ValidationError, ValueError):
        raise credentials_exception
    user = await db.get(User, user_uuid)
    if user is None:
        raise credentials_exception
    return user


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(req: AuthRegisterRequest, db: AsyncSession = Depends(get_session)):
    # Check uniqueness
    existing = await db.execute(
        "SELECT 1 FROM users WHERE username = :username OR telegram_id = :telegram_id",
        {"username": req.username, "telegram_id": req.telegram_id},
    )
    if existing.first():
        raise HTTPException(status_code=400, detail="Username or Telegram ID already in use")

    hashed = ph.hash(req.password)
    new_user = User(
        username=req.username,
        password_hash=hashed,
        telegram_id=req.telegram_id,
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    token = create_access_token({"sub": str(new_user.id)})
    return AuthResponse(access_token=token)


@router.post("/login", response_model=AuthResponse)
async def login(req: AuthLoginRequest, db: AsyncSession = Depends(get_session)):
    res = await db.execute(
        "SELECT * FROM users WHERE username = :username", {"username": req.username}
    )
    user = res.fetchone()
    if user is None:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    # Convert row to dict
    user_dict = dict(user)
    try:
        ph.verify(user_dict["password_hash"], req.password)
    except Exception:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    token = create_access_token({"sub": str(user_dict["id"])})
    return AuthResponse(access_token=token)