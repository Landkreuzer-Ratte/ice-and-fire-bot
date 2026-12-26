FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# build-essential нужен для сборки asyncpg/argon2 на случай отсутствия wheel
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Сначала только pyproject
COPY pyproject.toml ./


# Бот в образе не запускается - просто заглушка(бота придеться вручную запускать из-за блокировок ибо своего прокси нема)
COPY app ./app
COPY bot ./bot

RUN pip install --upgrade pip && pip install .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]