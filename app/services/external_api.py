import random
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple  # noqa: UP035

import httpx

from app.config import ICE_AND_FIRE_API_URL
from app.database import AsyncSession
from app.models import GameQuestion

_CACHE: Dict[str, Tuple[float, Any]] = {}
_CACHE_TTL_SECONDS = 300


async def _fetch_cached(
    url: str, client: httpx.AsyncClient
) -> List[Dict[str, Any]]:
    """Fetch list endpoint (raises on HTTPError)."""
    now = time.monotonic()
    cached = _CACHE.get(url)
    if cached is not None and now - cached[0] < _CACHE_TTL_SECONDS:
        return cached[1]

    resp = await client.get(url)
    resp.raise_for_status()
    data: List[Dict[str, Any]] = resp.json()
    _CACHE[url] = (now, data)
    return data


async def _fetch_entity_cached(
    url: str, client: httpx.AsyncClient
) -> Optional[Dict[str, Any]]:
    """Fetch single entity (dict) by URL; returns None on HTTP error."""
    now = time.monotonic()
    cached = _CACHE.get(url)
    if cached is not None and now - cached[0] < _CACHE_TTL_SECONDS:
        return cached[1]

    try:
        resp = await client.get(url)
        resp.raise_for_status()
        data: Dict[str, Any] = resp.json()
    except httpx.HTTPError:
        return None
    _CACHE[url] = (now, data)
    return data


def _pick_first_nonempty(values: list) -> Optional[str]:
    """Return first non-empty stripped string from a list, or None."""
    for v in values:
        if isinstance(v, str) and v.strip():
            return v.strip()
    return None


# Question builders

OptionDict = Dict[str, Any]


def _build_options(
    correct: Any, candidates: List[Any]
) -> Optional[Tuple[List[OptionDict], int]]:
    """Build a 4-option list (1 correct + 3 distinct distractors)."""
    if not isinstance(correct, str) or not correct:
        return None

    distractors = {
        c for c in candidates if isinstance(c, str) and c and c != correct
    }
    if len(distractors) < 3:
        return None

    chosen = random.sample(list(distractors), 3)
    options: List[OptionDict] = [{"text": correct, "is_correct": True}]
    options.extend({"text": d, "is_correct": False} for d in chosen)
    random.shuffle(options)
    correct_index = next(i for i, o in enumerate(options) if o["is_correct"])
    return options, correct_index


class ExternalAPIService:
    def __init__(self, timeout: float = 10.0):
        self.timeout = timeout
        self.client = httpx.AsyncClient(timeout=timeout)

    async def close(self) -> None:
        await self.client.aclose()


    async def _house_words_question(self) -> Optional[GameQuestion]:
        data = await _fetch_cached(
            f"{ICE_AND_FIRE_API_URL}/houses?pageSize=50", self.client
        )
        candidates = [h for h in data if h.get("name") and h.get("words")]
        if len(candidates) < 4:
            return None
        entity = random.choice(candidates)
        result = _build_options(entity.get("words"), [h.get("words") for h in candidates])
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
        result = _build_options(entity.get("region"), [h.get("region") for h in candidates])
        if result is None:
            return None
        options, correct_index = result
        return GameQuestion(
            question_text=f'In which region is House {entity["name"]} located?',
            options_json=options,
            answer_json={"correct_option_index": correct_index},
        )

    async def _house_seat_question(self) -> Optional[GameQuestion]:
        data = await _fetch_cached(
            f"{ICE_AND_FIRE_API_URL}/houses?pageSize=50", self.client
        )
        candidates = [h for h in data if h.get("name") and h.get("seat")]
        if len(candidates) < 4:
            return None
        entity = random.choice(candidates)
        result = _build_options(entity.get("seat"), [h.get("seat") for h in candidates])
        if result is None:
            return None
        options, correct_index = result
        return GameQuestion(
            question_text=f'What is the seat of House {entity["name"]}?',
            options_json=options,
            answer_json={"correct_option_index": correct_index},
        )

    async def _house_ancestral_weapon_question(self) -> Optional[GameQuestion]:
        data = await _fetch_cached(
            f"{ICE_AND_FIRE_API_URL}/houses?pageSize=50", self.client
        )
        candidates = [h for h in data if h.get("name") and h.get("ancestral_weapon")]
        if len(candidates) < 4:
            return None
        entity = random.choice(candidates)
        result = _build_options(
            entity.get("ancestral_weapon"),
            [h.get("ancestral_weapon") for h in candidates],
        )
        if result is None:
            return None
        options, correct_index = result
        return GameQuestion(
            question_text=f'What is the ancestral weapon of House {entity["name"]}?',
            options_json=options,
            answer_json={"correct_option_index": correct_index},
        )

    async def _house_coat_of_arms_question(self) -> Optional[GameQuestion]:
        data = await _fetch_cached(
            f"{ICE_AND_FIRE_API_URL}/houses?pageSize=50", self.client
        )
        candidates = [h for h in data if h.get("name") and h.get("coat_of_arms")]
        if len(candidates) < 4:
            return None
        entity = random.choice(candidates)
        result = _build_options(
            entity.get("coat_of_arms"),
            [h.get("coat_of_arms") for h in candidates],
        )
        if result is None:
            return None
        options, correct_index = result
        return GameQuestion(
            question_text=f'What is the coat of arms of House {entity["name"]}?',
            options_json=options,
            answer_json={"correct_option_index": correct_index},
        )

    #  characters 

    async def _character_culture_question(self) -> Optional[GameQuestion]:
        data = await _fetch_cached(
            f"{ICE_AND_FIRE_API_URL}/characters?pageSize=50", self.client
        )
        candidates = [c for c in data if c.get("name") and c.get("culture")]
        if len(candidates) < 4:
            return None
        entity = random.choice(candidates)
        result = _build_options(entity.get("culture"), [c.get("culture") for c in candidates])
        if result is None:
            return None
        options, correct_index = result
        return GameQuestion(
            question_text=f'What culture does {entity["name"]} belong to?',
            options_json=options,
            answer_json={"correct_option_index": correct_index},
        )

    async def _character_title_question(self) -> Optional[GameQuestion]:
        data = await _fetch_cached(
            f"{ICE_AND_FIRE_API_URL}/characters?pageSize=50", self.client
        )
        pairs = []
        for c in data:
            title = _pick_first_nonempty(c.get("titles") or [])
            if c.get("name") and title:
                pairs.append((c["name"], title))
        if len(pairs) < 4:
            return None
        name, correct = random.choice(pairs)
        result = _build_options(correct, [t for _, t in pairs])
        if result is None:
            return None
        options, correct_index = result
        return GameQuestion(
            question_text=f'What title does {name} bear?',
            options_json=options,
            answer_json={"correct_option_index": correct_index},
        )

    async def _character_alias_question(self) -> Optional[GameQuestion]:
        data = await _fetch_cached(
            f"{ICE_AND_FIRE_API_URL}/characters?pageSize=50", self.client
        )
        pairs = []
        for c in data:
            alias = _pick_first_nonempty(c.get("aliases") or [])
            if c.get("name") and alias:
                pairs.append((c["name"], alias))
        if len(pairs) < 4:
            return None
        name, correct = random.choice(pairs)
        result = _build_options(correct, [a for _, a in pairs])
        if result is None:
            return None
        options, correct_index = result
        return GameQuestion(
            question_text=f'What is an alias of {name}?',
            options_json=options,
            answer_json={"correct_option_index": correct_index},
        )

    #  Complex 

    async def _character_house_question(self) -> Optional[GameQuestion]:
        """Which house does character belong to (via allegiances URL)."""
        characters = await _fetch_cached(
            f"{ICE_AND_FIRE_API_URL}/characters?pageSize=50", self.client
        )
        with_house = [c for c in characters if c.get("name") and c.get("allegiances")]
        if not with_house:
            return None
        entity = random.choice(with_house)
        house_url = entity["allegiances"][0]
        house = await _fetch_entity_cached(house_url, self.client)
        if house is None or not house.get("name"):
            return None
        correct_name = house["name"]

        houses = await _fetch_cached(
            f"{ICE_AND_FIRE_API_URL}/houses?pageSize=50", self.client
        )
        candidate_names = [h.get("name") for h in houses if h.get("name")]
        result = _build_options(correct_name, candidate_names)
        if result is None:
            return None
        options, correct_index = result
        return GameQuestion(
            question_text=f'Which house does {entity["name"]} belong to?',
            options_json=options,
            answer_json={"correct_option_index": correct_index},
        )

    async def _house_founder_question(self) -> Optional[GameQuestion]:
        """Who founded House X (via founder URL)."""
        houses = await _fetch_cached(
            f"{ICE_AND_FIRE_API_URL}/houses?pageSize=50", self.client
        )
        with_founder = [h for h in houses if h.get("name") and h.get("founder")]
        if not with_founder:
            return None
        entity = random.choice(with_founder)
        founder_url = entity["founder"]
        founder = await _fetch_entity_cached(founder_url, self.client)
        if founder is None or not founder.get("name"):
            return None
        correct_name = founder["name"]

        characters = await _fetch_cached(
            f"{ICE_AND_FIRE_API_URL}/characters?pageSize=50", self.client
        )
        candidate_names = [c.get("name") for c in characters if c.get("name")]
        result = _build_options(correct_name, candidate_names)
        if result is None:
            return None
        options, correct_index = result
        return GameQuestion(
            question_text=f'Who founded House {entity["name"]}?',
            options_json=options,
            answer_json={"correct_option_index": correct_index},
        )

    async def _character_not_in_tv_question(self) -> Optional[GameQuestion]:
        """Which character did NOT appear in the TV series."""
        characters = await _fetch_cached(
            f"{ICE_AND_FIRE_API_URL}/characters?pageSize=50", self.client
        )
        with_tv = [c for c in characters if c.get("name") and c.get("tvSeries")]
        without_tv = [c for c in characters if c.get("name") and not c.get("tvSeries")]
        if len(with_tv) < 3 or len(without_tv) < 1:
            return None
        correct = random.choice(without_tv)["name"]
        distractor_pool = [c["name"] for c in with_tv]
        result = _build_options(correct, distractor_pool)
        if result is None:
            return None
        options, correct_index = result
        return GameQuestion(
            question_text="Which of these characters did NOT appear in the TV series?",
            options_json=options,
            answer_json={"correct_option_index": correct_index},
        )

    #  Dispatch

    SIMPLE_TYPES = [  # noqa: RUF012
        "house_words",
        "house_region",
        "house_seat",
        "house_ancestral_weapon",
        "house_coat_of_arms",
        "character_culture",
        "character_title",
        "character_alias",
    ]
    COMPLEX_TYPES = [  # noqa: RUF012
        "character_house",
        "house_founder",
        "character_not_in_tv",
    ]

    async def _generate_question(self) -> Optional[GameQuestion]:
        kind = random.choice(self.SIMPLE_TYPES + self.COMPLEX_TYPES)
        try:
            return await {
                "house_words": self._house_words_question,
                "house_region": self._house_region_question,
                "house_seat": self._house_seat_question,
                "house_ancestral_weapon": self._house_ancestral_weapon_question,
                "house_coat_of_arms": self._house_coat_of_arms_question,
                "character_culture": self._character_culture_question,
                "character_title": self._character_title_question,
                "character_alias": self._character_alias_question,
                "character_house": self._character_house_question,
                "house_founder": self._house_founder_question,
                "character_not_in_tv": self._character_not_in_tv_question,
            }[kind]()
        except httpx.HTTPError:
            return None

    #Public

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
            if any(existing.question_text == q.question_text for existing in questions):
                continue

            q.game_id = game_id
            q.position = len(questions)
            db.add(q)
            questions.append(q)

        if questions:
            await db.commit()
        return questions