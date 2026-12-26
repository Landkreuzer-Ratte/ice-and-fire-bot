import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
env_path = BASE_DIR / ".env"
if env_path.exists():
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=env_path)

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

BOT_SHARED_SECRET = os.getenv("BOT_SHARED_SECRET")
if not BOT_SHARED_SECRET:
    raise RuntimeError("BOT_SHARED_SECRET not set in .env")