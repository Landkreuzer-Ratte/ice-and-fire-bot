from __future__ import annotations

from app.services.external_api import _build_options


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