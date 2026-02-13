import asyncio
import logging

from aiogram import Bot, Dispatcher

from bot.config import TELEGRAM_BOT_API_KEY
from bot.handlers import router


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    bot = Bot(token=TELEGRAM_BOT_API_KEY)
    dp = Dispatcher()
    dp.include_router(router)

    asyncio.run(dp.start_polling(bot))


if __name__ == "__main__":
    main()
