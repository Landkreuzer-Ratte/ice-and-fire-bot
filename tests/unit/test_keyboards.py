"""Unit-тесты для bot/keyboards.p"""
from __future__ import annotations

from bot.keyboards import (
    LETTERS,
    accept_agreement_kb,
    options_kb,
    show_answer_kb,
)


class TestOptionsKb:
    def test_four_options_produce_four_buttons(self):
        qid = "11111111-1111-1111-1111-111111111111"
        options = [
            {"text": "Winter is coming"},
            {"text": "Fire and blood"},
            {"text": "Hear me roar"},
            {"text": "Ours is the fury"},
        ]
        kb = options_kb(qid, options)

        assert len(kb.inline_keyboard) == 4
        for row in kb.inline_keyboard:
            assert len(row) == 1

    def test_button_text_has_letter_prefix(self):
        qid = "q1"
        options = [{"text": "A1"}, {"text": "B1"}, {"text": "C1"}, {"text": "D1"}]
        kb = options_kb(qid, options)

        texts = [row[0].text for row in kb.inline_keyboard]
        assert texts == ["A. A1", "B. B1", "C. C1", "D. D1"]
        # первые 4 буквы — из LETTERS
        assert LETTERS == "ABCD"

    def test_callback_data_format(self):
        qid = "11111111-1111-1111-1111-111111111111"
        options = [{"text": "x"} for _ in range(4)]
        kb = options_kb(qid, options)

        for i, row in enumerate(kb.inline_keyboard):
            assert row[0].callback_data == f"ans:{qid}:{i}"

    def test_more_than_four_options_use_numbers(self):
        qid = "q"
        options = [{"text": f"opt{i}"} for i in range(5)]
        kb = options_kb(qid, options)

        texts = [row[0].text for row in kb.inline_keyboard]
        assert texts[4] == "5. opt4"  # 5-я опция — цифра, а не буква


class TestShowAnswerKb:
    def test_two_buttons(self):
        kb = show_answer_kb()
        assert len(kb.inline_keyboard) == 1
        assert len(kb.inline_keyboard[0]) == 2

    def test_callback_data_values(self):
        kb = show_answer_kb()
        callbacks = [btn.callback_data for btn in kb.inline_keyboard[0]]
        assert callbacks == ["show_correct", "continue"]


class TestAcceptAgreementKb:
    def test_single_button_with_agreement_id(self):
        kb = accept_agreement_kb(42)
        assert len(kb.inline_keyboard) == 1
        assert len(kb.inline_keyboard[0]) == 1
        btn = kb.inline_keyboard[0][0]
        assert btn.callback_data == "accept_agr:42"