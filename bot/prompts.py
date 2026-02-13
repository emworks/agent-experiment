from pathlib import Path

_BASE_DIR = Path(__file__).resolve().parent.parent


def load_prompt(bot_type: str) -> str:
    filename = "simple_bot.md" if bot_type == "simple" else "router_bot.md"
    return (_BASE_DIR / filename).read_text(encoding="utf-8")


SIMPLE_SUFFIX = (
    "\n\nЕсли решаешь молчать, ответь ТОЛЬКО словом [SILENCE]. "
    "Если решаешь вмешаться, напиши ответ."
)

ROUTER_SUFFIX = (
    "\n\nОтветь в формате:\n"
    "ROLE: <Observer|Facilitator|Analyst|DevilAdvocate|Recommender>\n"
    "---\n"
    "<текст ответа или пусто если Observer>"
)


def get_system_prompt(bot_type: str) -> str:
    base = load_prompt(bot_type)
    suffix = SIMPLE_SUFFIX if bot_type == "simple" else ROUTER_SUFFIX
    return base + suffix
