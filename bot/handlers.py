from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from .api_client import ApiClient
from .keyboards import accept_agreement_kb, options_kb, show_answer_kb

router = Router()

_TOKENS: dict[int, str] = {}


class GameSG(StatesGroup):
    awaiting_agreement = State()
    in_game = State()


def _token(uid: int) -> str:
    return _TOKENS[uid]


#  /start

@router.message(Command("start"))
async def cmd_start(msg: Message, state: FSMContext, api: ApiClient) -> None:
    uid = msg.from_user.id
    username = msg.from_user.username or f"user{uid}"

    token = await api.telegram_login(uid, username)
    _TOKENS[uid] = token

    agr = await api.get_latest_agreement()
    if agr is not None:
        status = await api.agreement_status(token)
        if not status["has_latest"]:
            await msg.answer(
                f"Перед началом игры нужно принять соглашение:\n\n{agr['text'][:3500]}",
                reply_markup=accept_agreement_kb(agr["id"]),
            )
            await state.set_state(GameSG.awaiting_agreement)
            return

    await _start_game(msg, state, api, token, uid)


async def _start_game(target, state, api, token, uid) -> None:
    data = await api.start_game(token)
    q = data["question"]
    await state.set_state(GameSG.in_game)
    await state.update_data(
        game_id=data["game_id"],
        question_id=q["id"],
        correct_index=None,
        question_text=q["question_text"],
        options=q["options"],
    )
    await _send_question(target, state)


async def _send_question(target, state) -> None:
    d = await state.get_data()
    text = d["question_text"]
    kb = options_kb(d["question_id"], d["options"])
    if isinstance(target, CallbackQuery):
        await target.message.answer(text, reply_markup=kb)
    else:
        await target.answer(text, reply_markup=kb)


#  Принять соглашение

@router.callback_query(F.data.startswith("accept_agr:"))
async def cb_accept_agr(cb: CallbackQuery, state: FSMContext, api: ApiClient) -> None:
    agr_id = int(cb.data.split(":")[1])
    uid = cb.from_user.id
    await api.accept_agreement(_token(uid), agr_id)
    await cb.answer("Соглашение принято")
    await cb.message.edit_reply_markup(reply_markup=None)
    await _start_game(cb, state, api, _token(uid), uid)


# Ответ на вопрос

@router.callback_query(F.data.startswith("ans:"))
async def cb_answer(cb: CallbackQuery, state: FSMContext, api: ApiClient) -> None:
    _, qid, idx_s = cb.data.split(":")
    idx = int(idx_s)
    uid = cb.from_user.id
    d = await state.get_data()
    if "game_id" not in d:
        await cb.answer("Игра не найдена. Нажми /start")
        return

    result = await api.answer(_token(uid), d["game_id"], qid, idx)
    await state.update_data(correct_index=result["correct_option_index"])

    await cb.message.edit_reply_markup(reply_markup=None)

    if result["correct"]:
        await cb.message.answer("GOOD JOB Верно!")
        await cb.answer("Верно")
        await _next_or_finish(cb, state, api, uid)
    else:
        await cb.message.answer("!ACHTUNG! Неверно.")
        await cb.answer("Неверно")
        await cb.message.answer(
            "Показать правильный ответ?",
            reply_markup=show_answer_kb(),
        )


# Показать правильный ответ

@router.callback_query(F.data == "show_correct")
async def cb_show_correct(cb: CallbackQuery, state: FSMContext, api: ApiClient) -> None:
    d = await state.get_data()
    ci = d.get("correct_index")
    if ci is None:
        await cb.answer("Нет данных")
        return
    opt = d["options"][ci]
    await cb.message.answer(f"Правильный ответ: {opt['text']}")
    await cb.answer()
    await _next_or_finish(cb, state, api, cb.from_user.id)


@router.callback_query(F.data == "continue")
async def cb_continue(cb: CallbackQuery, state: FSMContext, api: ApiClient) -> None:
    await cb.answer()
    await _next_or_finish(cb, state, api, cb.from_user.id)


async def _next_or_finish(cb: CallbackQuery, state, api, uid) -> None:
    d = await state.get_data()
    q = await api.next_question(_token(uid), d["game_id"])
    if q is None:
        await _finish(cb, state, api, uid)
        return
    await state.update_data(
        question_id=q["id"],
        correct_index=None,
        question_text=q["question_text"],
        options=q["options"],
    )
    await _send_question(cb, state)


async def _finish(cb: CallbackQuery, state, api, uid) -> None:
    d = await state.get_data()
    stats = await api.stats(_token(uid), d["game_id"])
    await state.clear()
    await cb.message.answer(
        "Игра завершена!\n"
        f"Очки: {stats['score']}\n"
        f"Правильных ответов: {stats['correct_answers']} из {stats['total_questions']}\n"
        "Начать новую — /start, посмотреть лидерборд — /leaderboard."
    )


# /leaderboard

@router.message(Command("leaderboard"))
async def cmd_leaderboard(msg: Message, api: ApiClient) -> None:
    uid = msg.from_user.id
    if uid not in _TOKENS:
        await msg.answer("Сначала нажми /start")
        return
    entries = await api.leaderboard(_token(uid))
    if not entries:
        await msg.answer("Лидерборд пока пуст.")
        return
    lines = ["🏆 Топ игроков:"]
    for i, e in enumerate(entries[:10], 1):
        lines.append(f"{i}. {e['username']} — {e['score']}")
    await msg.answer("\n".join(lines))