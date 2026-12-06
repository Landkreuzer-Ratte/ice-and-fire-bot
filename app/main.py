from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.routers import agreements, auth, games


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