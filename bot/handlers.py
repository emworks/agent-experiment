import json
import logging
import re

from aiogram import Bot, Router, F
from aiogram.filters import Command, CommandObject
from aiogram.types import Message, Poll, PollAnswer

from bot.config import BOT_TYPE
from bot.llm import chat
from bot.prompts import get_system_prompt
from bot.session import create_session, get_session, finish_session

router = Router()
log = logging.getLogger(__name__)


async def _is_admin(bot: Bot, chat_id: int, user_id: int) -> bool:
    admins = await bot.get_chat_administrators(chat_id)
    return any(a.user.id == user_id for a in admins)


def _parse_router_response(text: str) -> tuple[str, str]:
    """Return (role, reply_text). If Observer, reply_text is empty."""
    match = re.match(r"ROLE:\s*(\w+)\s*\n---\n?(.*)", text, re.DOTALL)
    if match:
        role = match.group(1).strip()
        body = match.group(2).strip()
        if role == "Observer":
            return role, ""
        return role, body
    return "Unknown", text.strip()


async def _generate_poll_options(topic: str, session) -> list[str]:
    prompt = (
        "Ты помощник модератора. На основе вопроса для обсуждения сгенерируй 5-8 вариантов "
        "для голосования в Telegram poll. Ответь ТОЛЬКО JSON-массивом строк, без пояснений.\n\n"
        f"Вопрос: {topic}"
    )
    if session.messages:
        prompt += "\n\nКонтекст обсуждения (последние сообщения):\n"
        for m in session.messages[-10:]:
            prompt += f"- {m['content']}\n"
    raw = await chat(prompt, [])
    raw = raw.strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```\w*\n?", "", raw)
        raw = re.sub(r"\n?```$", "", raw)
    try:
        options = json.loads(raw)
        if isinstance(options, list) and all(isinstance(o, str) for o in options):
            return options[:10]  # Telegram limit
    except json.JSONDecodeError:
        log.warning("Failed to parse poll options: %s", raw)
    return ["1", "2", "3", "5", "8", "13", "21"]


@router.message(Command("start"))
async def cmd_start(message: Message, command: CommandObject, bot: Bot):
    if not message.chat.id or message.chat.type in ("private",):
        await message.reply("Эта команда работает только в группах.")
        return

    if not await _is_admin(bot, message.chat.id, message.from_user.id):
        await message.reply("Только админ может запустить обсуждение.")
        return

    topic = command.args
    if not topic:
        await message.reply("Укажите тему: /start <вопрос>")
        return

    session = create_session(message.chat.id, topic, BOT_TYPE)
    system_prompt = get_system_prompt(BOT_TYPE)

    intro_prompt = (
        f"Переформулируй задачу для группового обсуждения коротко и ясно.\n"
        f"Исходный вопрос: {topic}"
    )
    intro = await chat(intro_prompt, [])
    await message.answer(intro)

    session.add_bot_message(intro)
    session.logger.log(
        "bot_message",
        chat_id=message.chat.id,
        role="facilitator",
        text=intro,
    )

    # Generate and send first poll
    options = await _generate_poll_options(topic, session)
    session.poll_options = options
    poll_msg = await bot.send_poll(
        chat_id=message.chat.id,
        question=topic[:300],  # Telegram limit
        options=options,
        is_anonymous=False,
    )
    session.logger.log(
        "poll_created",
        chat_id=message.chat.id,
        text=json.dumps(options, ensure_ascii=False),
    )


@router.message(Command("poll"))
async def cmd_poll(message: Message, bot: Bot):
    if not await _is_admin(bot, message.chat.id, message.from_user.id):
        await message.reply("Только админ может запустить голосование.")
        return

    session = get_session(message.chat.id)
    if not session:
        await message.reply("Нет активного обсуждения. Начните с /start <вопрос>")
        return

    options = await _generate_poll_options(session.topic, session)
    session.poll_options = options
    await bot.send_poll(
        chat_id=message.chat.id,
        question=session.topic[:300],
        options=options,
        is_anonymous=False,
    )
    session.logger.log(
        "poll_created",
        chat_id=message.chat.id,
        text=json.dumps(options, ensure_ascii=False),
    )


@router.message(Command("finish"))
async def cmd_finish(message: Message, bot: Bot):
    if not await _is_admin(bot, message.chat.id, message.from_user.id):
        await message.reply("Только админ может завершить обсуждение.")
        return

    session = get_session(message.chat.id)
    if not session:
        await message.reply("Нет активного обсуждения.")
        return

    summary_prompt = (
        "Подведи краткий итог группового обсуждения. Укажи ключевые позиции, "
        "результат последнего голосования (если есть) и итоговое решение группы (если есть).\n"
        "Будь лаконичен, 3-5 предложений."
    )
    if session.poll_results:
        summary_prompt += f"\n\nРезультаты голосований: {json.dumps(session.poll_results, ensure_ascii=False)}"

    summary = await chat(summary_prompt, session.messages)
    await message.answer(summary)

    session.logger.log(
        "bot_message",
        chat_id=message.chat.id,
        role="summary",
        text=summary,
    )
    session.logger.log("system_finish", chat_id=message.chat.id)
    finish_session(message.chat.id)


@router.message(F.text & ~F.text.startswith("/"))
async def on_message(message: Message, bot: Bot):
    session = get_session(message.chat.id)
    if not session:
        return

    username = message.from_user.username or message.from_user.full_name
    text = message.text

    session.add_user_message(username, text)
    session.logger.log(
        "user_message",
        chat_id=message.chat.id,
        user_id=message.from_user.id,
        username=username,
        text=text,
    )

    system_prompt = get_system_prompt(session.bot_type)
    response = await chat(system_prompt, session.messages)

    if session.bot_type == "simple":
        if response.strip().startswith("[SILENCE]"):
            return
        role = "simple"
        reply_text = response.strip()
    else:
        role, reply_text = _parse_router_response(response)
        if not reply_text:
            return

    await message.answer(reply_text)
    session.add_bot_message(reply_text)
    session.logger.log(
        "bot_message",
        chat_id=message.chat.id,
        role=role,
        text=reply_text,
    )


@router.poll_answer()
async def on_poll_answer(poll_answer: PollAnswer):
    log.info("Poll answer from user %s: options %s", poll_answer.user.id, poll_answer.option_ids)
