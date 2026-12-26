import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Load .env if it exists
env_path = BASE_DIR / ".env"
if env_path.exists():
    from dotenv import load_dotenv

    load_dotenv(dotenv_path=env_path)


DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL not setted. Must be in .env")


JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
if not JWT_SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY must be set in .env грг")

if len(JWT_SECRET_KEY) < 32:
    raise RuntimeError("JWT_SECRET_KEY too short (min 32 chars)")


JWT_ALGORITHM = "HS256"
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 1 day

#  Ice Fire API
ICE_AND_FIRE_API_URL = os.getenv(
    "ICE_AND_FIRE_API_URL", "https://www.anapioficeandfire.com/api"
)

BOT_SHARED_SECRET = os.getenv("BOT_SHARED_SECRET")
if not BOT_SHARED_SECRET:
    raise RuntimeError("BOT_SHARED_SECRET not setted in .env")