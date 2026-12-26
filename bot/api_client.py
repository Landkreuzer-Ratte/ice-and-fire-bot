from __future__ import annotations

from typing import Any, Optional

import httpx


class ApiClient:
    def __init__(self, base_url: str, bot_secret: str, timeout: float = 10.0):
        self.base_url = base_url.rstrip("/")
        self.bot_secret = bot_secret
        self.client = httpx.AsyncClient(timeout=timeout)

    async def close(self) -> None:
        await self.client.aclose()

    @staticmethod
    def _auth(token: Optional[str]) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"} if token else {}

    async def telegram_login(self, telegram_id: int, username: str) -> str:
        r = await self.client.post(
            f"{self.base_url}/auth/telegram",
            json={"telegram_id": telegram_id, "username": username},
            headers={"X-Bot-Secret": self.bot_secret},
        )
        r.raise_for_status()
        return r.json()["access_token"]

    async def get_latest_agreement(self) -> Optional[dict[str, Any]]:
        r = await self.client.get(f"{self.base_url}/agreements/")
        if r.status_code == 404:
            return None
        r.raise_for_status()
        return r.json()

    async def agreement_status(self, token: str) -> dict[str, Any]:
        r = await self.client.get(
            f"{self.base_url}/agreements/status", headers=self._auth(token)
        )
        r.raise_for_status()
        return r.json()

    async def accept_agreement(self, token: str, agreement_id: int) -> None:
        r = await self.client.post(
            f"{self.base_url}/agreements/accept",
            json={"agreement_id": agreement_id},
            headers=self._auth(token),
        )
        r.raise_for_status()

    async def start_game(self, token: str) -> dict[str, Any]:
        r = await self.client.post(
            f"{self.base_url}/games/start", headers=self._auth(token)
        )
        r.raise_for_status()
        return r.json()

    async def answer(
        self, token: str, game_id: str, question_id: str, option_index: int
    ) -> dict[str, Any]:
        r = await self.client.post(
            f"{self.base_url}/games/{game_id}/answer",
            json={"question_id": question_id, "option_index": option_index},
            headers=self._auth(token),
        )
        r.raise_for_status()
        return r.json()

    async def next_question(
        self, token: str, game_id: str
    ) -> Optional[dict[str, Any]]:
        r = await self.client.post(
            f"{self.base_url}/games/{game_id}/next", headers=self._auth(token)
        )
        if r.status_code == 404:
            return None
        r.raise_for_status()
        return r.json()

    async def stats(self, token: str, game_id: str) -> dict[str, Any]:
        r = await self.client.get(
            f"{self.base_url}/games/{game_id}/stats", headers=self._auth(token)
        )
        r.raise_for_status()
        return r.json()

    async def leaderboard(self, token: str) -> list[dict[str, Any]]:
        r = await self.client.get(
            f"{self.base_url}/games/leaderboard", headers=self._auth(token)
        )
        r.raise_for_status()
        return r.json()