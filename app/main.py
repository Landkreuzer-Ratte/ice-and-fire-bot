import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.routers import agreements, auth, games


class SecretFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        # маскируем всё что похоже на токен
        if isinstance(record.args, tuple):
            record.args = tuple(
                "***" if isinstance(a, str) and len(a) > 40 else a
                for a in record.args
            )
        return True

logging.getLogger("uvicorn.access").addFilter(SecretFilter())

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    try:
        yield
    finally:
        await games.api_service.close()


app = FastAPI(title="Ice & Fire Bot API", version="1.0.0", lifespan=lifespan)

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(games.router, prefix="/games", tags=["games"])
app.include_router(agreements.router, prefix="/agreements", tags=["agreements"])