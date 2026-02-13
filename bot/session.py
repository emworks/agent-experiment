from dataclasses import dataclass, field

from bot.logger import SessionLogger


@dataclass
class Session:
    chat_id: int
    topic: str
    bot_type: str
    is_active: bool = True
    messages: list[dict] = field(default_factory=list)
    poll_options: list[str] = field(default_factory=list)
    poll_results: list[dict] = field(default_factory=list)
    logger: SessionLogger | None = None

    def add_user_message(self, username: str, text: str):
        self.messages.append({"role": "user", "content": f"{username}: {text}"})

    def add_bot_message(self, text: str):
        self.messages.append({"role": "assistant", "content": text})


_sessions: dict[int, Session] = {}


def get_session(chat_id: int) -> Session | None:
    s = _sessions.get(chat_id)
    if s and s.is_active:
        return s
    return None


def create_session(chat_id: int, topic: str, bot_type: str) -> Session:
    if chat_id in _sessions and _sessions[chat_id].logger:
        _sessions[chat_id].logger.close()
    logger = SessionLogger(chat_id, bot_type)
    session = Session(chat_id=chat_id, topic=topic, bot_type=bot_type, logger=logger)
    _sessions[chat_id] = session
    return session


def finish_session(chat_id: int) -> Session | None:
    session = _sessions.get(chat_id)
    if session:
        session.is_active = False
        if session.logger:
            session.logger.close()
    return session
