import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Load .env if it exists
env_path = BASE_DIR / ".env"
if env_path.exists():
    from dotenv import load_dotenv

    load_dotenv(dotenv_path=env_path)


# postgresql+asyncpg://user:password@host:port/dbname
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/icefire",
)


# потом поменять надо через .env вроде или как-то иначк
JWT_SECRET_KEY = os.getenv(
    "JWT_SECRET_KEY",
    "ляляля тополя",
)
JWT_ALGORITHM = "HS256"
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 1 day

#  Ice & Fire API
ICE_AND_FIRE_API_URL = os.getenv(
    "ICE_AND_FIRE_API_URL", "https://www.anapioficeandfire.com/api"
)