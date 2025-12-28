import asyncio
from aiogram import Bot, Dispatcher
from db import create_pool
from handlers.pair import router as pair_router
from handlers.love import router as love_router
from handlers.graph import router as graph_router
from handlers.stat import router as stat_router

TOKEN = "8169143959:AAEIQV4Y6Li-XNthAYyrAFgHC4Ksxn_NxmA"

async def main():
    bot = Bot(token=TOKEN)
    bot.db_pool = await create_pool()

    dp = Dispatcher()
    dp.include_router(pair_router)
    dp.include_router(love_router)
    dp.include_router(graph_router)
    dp.include_router(stat_router)

    try:
        await dp.start_polling(bot)
    finally:
        await bot.db_pool.close()
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
