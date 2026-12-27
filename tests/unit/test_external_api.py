from __future__ import annotations

import pytest

from app.services import external_api as ea
from app.services.external_api import _build_options, _pick_first_nonempty


class TestBuildOptions:
    def test_returns_four_options_with_one_correct(self):
        options, correct_idx = _build_options(
            "Winter is coming",
            ["Winter is coming", "Fire and blood", "Hear me roar", "Ours is the fury", "Growing strong"],
        )
        assert len(options) == 4
        assert sum(1 for o in options if o["is_correct"]) == 1
        assert options[correct_idx]["text"] == "Winter is coming"
        assert options[correct_idx]["is_correct"] is True

    def test_distractors_are_distinct_and_not_correct(self):
        options, _ = _build_options(
            "correct", ["correct", "a", "b", "c", "a", "b"]
        )
        texts = [o["text"] for o in options]
        assert len(set(texts)) == 4
        assert texts.count("correct") == 1

    def test_returns_none_if_less_than_three_distractors(self):
        result = _build_options("correct", ["correct", "a", "b"])
        assert result is None

    def test_returns_none_for_empty_correct(self):
        result = _build_options("", ["a", "b", "c", "d"])
        assert result is None

    def test_returns_none_for_non_string_correct(self):
        result = _build_options(123, ["a", "b", "c", "d"])
        assert result is None

class TestPickFirstNonempty:
    def test_returns_first_nonempty(self):
        assert _pick_first_nonempty(["", "  ", "Title", "Other"]) == "Title"

    def test_strips_whitespace(self):
        assert _pick_first_nonempty(["  Title  "]) == "Title"

    def test_returns_none_for_empty_list(self):
        assert _pick_first_nonempty([]) is None

    def test_returns_none_for_non_strings_only(self):
        assert _pick_first_nonempty([None, 123, ""]) is None

    def test_returns_none_for_whitespace_only(self):
        assert _pick_first_nonempty(["   ", "\t", "\n"]) is None

class TestCharacterNotInTv:
    async def test_builds_question_with_correct_answer(self, monkeypatch):
        async def fake_fetch_cached(url, client):
            return [
                {"name": "Jon Snow", "tvSeries": ["Season 1", "Season 2"]},
                {"name": "Arya Stark", "tvSeries": ["Season 1"]},
                {"name": "Sansa Stark", "tvSeries": ["Season 1"]},
                {"name": "Ghost", "tvSeries": []},  # не появлялся в сериале
            ]

        monkeypatch.setattr(ea, "_fetch_cached", fake_fetch_cached)
        svc = ea.ExternalAPIService()
        try:
            q = await svc._character_not_in_tv_question()
        finally:
            await svc.close()

        assert q is not None
        assert len(q.options_json) == 4
        correct_opt = q.options_json[q.answer_json["correct_option_index"]]
        assert correct_opt["text"] == "Ghost"