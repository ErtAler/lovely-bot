from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder

router = Router()

# временное хранение запросов: key = target_id, value = requester_id
pair_requests = {}

@router.message(Command("start"))
async def start(msg: types.Message):
    user_id = msg.from_user.id
    username = (msg.from_user.username or "").lower()

    db_pool = msg.bot.db_pool
    async with db_pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS bot_users (
                user_id BIGINT PRIMARY KEY,
                username TEXT
            )
        """)
        await conn.execute("""
            INSERT INTO bot_users (user_id, username)
            VALUES ($1, $2)
            ON CONFLICT (user_id) DO UPDATE SET username = EXCLUDED.username
        """, user_id, username)

    await msg.answer("Ты зарегистрирован! Теперь можно использовать /pair @username")


@router.message(Command("pair"))
async def pair_cmd(msg: types.Message):
    user_id = msg.from_user.id
    args = (msg.text or "").split(maxsplit=1)

    if len(args) < 2:
        await msg.answer("Используй: /pair @username")
        return

    target_username = args[1].lstrip("@").lower()

    db_pool = msg.bot.db_pool
    async with db_pool.acquire() as conn:
        target_id = await conn.fetchval(
            "SELECT user_id FROM bot_users WHERE username=$1",
            target_username
        )

    if not target_id:
        await msg.answer("Пользователь не найден или ещё не писал боту 😢")
        return

    if target_id == user_id:
        await msg.answer("Нельзя создать пару с самим собой 😅")
        return

    pair_requests[target_id] = user_id

    # создаём кнопки
    kb = InlineKeyboardBuilder()
    kb.button(text="❤️ Принять", callback_data=f"pair_accept:{user_id}")
    kb.button(text="💔 Отклонить", callback_data=f"pair_decline:{user_id}")
    kb.adjust(2)

    try:
        await msg.bot.send_message(
            target_id,
            f"💞 Пользователь {msg.from_user.full_name} хочет создать с тобой пару!",
            reply_markup=kb.as_markup()
        )
        await msg.answer(f"Запрос отправлен пользователю @{target_username}!")
    except:
        await msg.answer("Пользователь не написал боту, невозможно отправить запрос.")


# ========================
#   CALLBACK HANDLERS
# ========================

@router.callback_query(F.data.startswith("pair_accept"))
async def callback_accept(call: types.CallbackQuery):
    target_id = call.from_user.id
    requester_id = int(call.data.split(":")[1])

    if pair_requests.get(target_id) != requester_id:
        await call.answer("Запрос не найден или устарел 💔", show_alert=True)
        return

    del pair_requests[target_id]

    db_pool = call.bot.db_pool
    async with db_pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS pairs (
                id SERIAL PRIMARY KEY,
                user1 BIGINT,
                user2 BIGINT
            )
        """)
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id BIGINT PRIMARY KEY,
                pair_id BIGINT
            )
        """)

        pair_id = await conn.fetchval(
            "INSERT INTO pairs (user1, user2) VALUES ($1, $2) RETURNING id",
            requester_id, target_id
        )

        await conn.execute("""
            INSERT INTO users (user_id, pair_id)
            VALUES ($1, $2)
            ON CONFLICT (user_id) DO UPDATE SET pair_id = EXCLUDED.pair_id
        """, requester_id, pair_id)

        await conn.execute("""
            INSERT INTO users (user_id, pair_id)
            VALUES ($1, $2)
            ON CONFLICT (user_id) DO UPDATE SET pair_id = EXCLUDED.pair_id
        """, target_id, pair_id)

    await call.message.edit_text("💘 Пара создана!")
    try:
        await call.bot.send_message(requester_id, "💘 Ваш запрос принят! Теперь вы пара!")
    except:
        pass


@router.callback_query(F.data.startswith("pair_decline"))
async def callback_decline(call: types.CallbackQuery):
    target_id = call.from_user.id
    requester_id = int(call.data.split(":")[1])

    if pair_requests.get(target_id) == requester_id:
        del pair_requests[target_id]

    await call.message.edit_text("💔 Вы отклонили запрос.")
    try:
        await call.bot.send_message(requester_id, "❌ Ваш запрос был отклонён.")
    except:
        pass
