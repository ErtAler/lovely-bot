from aiogram import Router, types
from aiogram.filters import Command
from db_utils import add_love

router = Router()

@router.message(Command("kiss"))
async def kiss(msg: types.Message):
    ok = await add_love(msg.from_user.id, "kisses", msg.bot.db_pool)
    await msg.answer("😘 +1 поцелуй!") if ok else await msg.answer("Ты не в паре 💔")


@router.message(Command("hug"))
async def hug(msg: types.Message):
    ok = await add_love(msg.from_user.id, "hugs", msg.bot.db_pool)
    await msg.answer("🤗 +1 обнимашка!") if ok else await msg.answer("Ты не в паре 💔")
