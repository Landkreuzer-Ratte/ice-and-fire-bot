from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

LETTERS = "ABCD"


def options_kb(question_id: str, options: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    for i, opt in enumerate(options):
        letter = LETTERS[i] if i < len(LETTERS) else str(i + 1)
        rows.append([
            InlineKeyboardButton(
                text=f"{letter}. {opt['text']}",
                callback_data=f"ans:{question_id}:{i}",
            )
        ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def show_answer_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="Показать правильный ответ", callback_data="show_correct"),
        InlineKeyboardButton(text="Продолжить", callback_data="continue"),
    ]])


def accept_agreement_kb(agreement_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(
            text="Принять соглашение",
            callback_data=f"accept_agr:{agreement_id}",
        )
    ]])