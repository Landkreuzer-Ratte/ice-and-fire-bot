import random
import time
import uuid
from typing import Dict, List, Optional, Tuple  # noqa: UP035

import httpx

from app.config import ICE_AND_FIRE_API_URL
from app.database import AsyncSession
from app.models import GameQuestion

# ---------------------------------------------------------------------------
# Simple TTL cache (no extra dependencies)
# ---------------------------------------------------------------------------

_CACHE: Dict[str, Tuple[float, List[Dict]]] = {}
_CACHE_TTL_SECONDS = 300


async def _fetch_cached(url: str, client: httpx.AsyncClient) -> List[Dict]:
    now = time.monotonic()
    cached = _CACHE.get(url)
    if cached is not None and now - cached[0] < _CACHE_TTL_SECONDS:
        return cached[1]

    resp = await client.get(url)
    resp.raise_for_status()
    data = resp.json()
    _CACHE[url] = (now, data)
    return data


# ---------------------------------------------------------------------------
# Question builders
# ---------------------------------------------------------------------------

def _build_options(
    correct: str, candidates: List[str]
) -> Optional[Tuple[List[Dict], int]]:
    """Build a 4-option list (1 correct + 3 distinct distractors)."""
    if not correct:
        return None
    distractors = {c for c in candidates if c and c != correct}
    if len(distractors) < 3:
        return None

    chosen = random.sample(list(distractors), 3)
    options = [{"text": correct, "is_correct": True}] + [
        {"text": d, "is_correct": False} for d in chosen
    ]
    random.shuffle(options)
    correct_index = next(i for i, o in enumerate(options) if o["is_correct"])
    return options, correct_index


class ExternalAPIService:
    def __init__(self, timeout: float = 10.0):
        self.timeout = timeout
        self.client = httpx.AsyncClient(timeout=timeout)

    async def close(self) -> None:
        await self.client.aclose()

    # ------------------------------------------------------------------
    # Question generators
    # ------------------------------------------------------------------

    async def _house_words_question(self) -> Optional[GameQuestion]:
        data = await _fetch_cached(
            f"{ICE_AND_FIRE_API_URL}/houses?pageSize=50", self.client
        )
        candidates = [h for h in data if h.get("name") and h.get("words")]
        if len(candidates) < 4:
            return None

        entity = random.choice(candidates)
        result = _build_options(entity["words"], [h["words"] for h in candidates])
        if result is None:
            return None
        options, correct_index = result

        return GameQuestion(
            question_text=f'What are the words of House {entity["name"]}?',
            options_json=options,
            answer_json={"correct_option_index": correct_index},
        )

    async def _house_region_question(self) -> Optional[GameQuestion]:
        data = await _fetch_cached(
            f"{ICE_AND_FIRE_API_URL}/houses?pageSize=50", self.client
        )
        candidates = [h for h in data if h.get("name") and h.get("region")]
        if len(candidates) < 4:
            return None

        entity = random.choice(candidates)
        result = _build_options(entity["region"], [h["region"] for h in candidates])
        if result is None:
            return None
        options, correct_index = result

        return GameQuestion(
            question_text=f'In which region is House {entity["name"]} located?',
            options_json=options,
            answer_json={"correct_option_index": correct_index},
        )

    async def _character_culture_question(self) -> Optional[GameQuestion]:
        data = await _fetch_cached(
            f"{ICE_AND_FIRE_API_URL}/characters?pageSize=50", self.client
        )
        candidates = [c for c in data if c.get("name") and c.get("culture")]
        if len(candidates) < 4:
            return None

        entity = random.choice(candidates)
        result = _build_options(
            entity["culture"], [c["culture"] for c in candidates]
        )
        if result is None:
            return None
        options, correct_index = result

        return GameQuestion(
            question_text=f'What culture does {entity["name"]} belong to?',
            options_json=options,
            answer_json={"correct_option_index": correct_index},
        )

    async def _generate_question(self) -> Optional[GameQuestion]:
        kind = random.choice(
            ["house_words", "house_region", "character_culture"]
        )
        try:
            if kind == "house_words":
                return await self._house_words_question()
            if kind == "house_region":
                return await self._house_region_question()
            return await self._character_culture_question()
        except httpx.HTTPError:
            return None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def generate_questions_for_game(
        self, game_id: uuid.UUID, db: AsyncSession, count: int = 10
    ) -> List[GameQuestion]:
        questions: List[GameQuestion] = []
        max_attempts = count * 10
        attempts = 0

        while len(questions) < count and attempts < max_attempts:
            attempts += 1
            q = await self._generate_question()
            if q is None:
                continue
            # Avoid duplicate questions within the same game.
            if any(existing.question_text == q.question_text for existing in questions):
                continue

            q.game_id = game_id
            q.position = len(questions)
            db.add(q)
            questions.append(q)

        if questions:
            await db.commit()
        return questions