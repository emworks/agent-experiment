import csv
import os
from datetime import datetime, timezone
from pathlib import Path

_LOGS_DIR = Path(__file__).resolve().parent.parent / "logs"
_FIELDNAMES = ["timestamp", "chat_id", "user_id", "username", "message_type", "role", "text"]


class SessionLogger:
    def __init__(self, chat_id: int, bot_type: str):
        _LOGS_DIR.mkdir(exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        self.path = _LOGS_DIR / f"{chat_id}_{ts}.csv"
        self._file = open(self.path, "w", newline="", encoding="utf-8")
        self._writer = csv.DictWriter(self._file, fieldnames=_FIELDNAMES)
        self._writer.writeheader()
        self.log("system_start", chat_id=chat_id, text=f"bot_type={bot_type}")

    def log(
        self,
        message_type: str,
        *,
        chat_id: int = 0,
        user_id: int = 0,
        username: str = "",
        role: str = "",
        text: str = "",
    ):
        self._writer.writerow({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "chat_id": chat_id,
            "user_id": user_id,
            "username": username,
            "message_type": message_type,
            "role": role,
            "text": text,
        })
        self._file.flush()

    def close(self):
        self._file.close()
