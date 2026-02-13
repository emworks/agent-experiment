import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_API_KEY = os.environ["TELEGRAM_BOT_API_KEY"]
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
BOT_TYPE = os.getenv("BOT_TYPE", "simple")  # "simple" or "router"
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")
