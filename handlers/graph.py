import io
from collections import defaultdict
from datetime import date

import matplotlib.pyplot as plt
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message, BufferedInputFile

router = Router()


@router.message(Command("month"))
async def month_graph(msg: Message):
    user_id = msg.from_user.id
    pool = msg.bot.db_pool

    async with pool.acquire() as conn:
        # Проверяем, есть ли пара
        pair_id = await conn.fetchval(
            "SELECT pair_id FROM users WHERE user_id=$1",
            user_id
        )

        if not pair_id:
            await msg.answer("💔 Ты не состоишь в паре")
            return

        # Получаем пользователей пары
        users = await conn.fetch("""
            SELECT u.user_id, b.username
            FROM users u
            JOIN bot_users b ON b.user_id = u.user_id
            WHERE u.pair_id = $1
        """, pair_id)

        # Статистика за текущий месяц с пустыми днями
        rows = await conn.fetch("""
            WITH days AS (
                SELECT generate_series(
                    date_trunc('month', CURRENT_DATE),
                    CURRENT_DATE,
                    interval '1 day'
                )::date AS day
            )
            SELECT
                d.day,
                s.from_user,
                COALESCE(SUM(s.kisses), 0) AS kisses,
                COALESCE(SUM(s.hugs), 0) AS hugs
            FROM days d
            LEFT JOIN stats s
                ON s.date = d.day
               AND s.pair_id = $1
            GROUP BY d.day, s.from_user
            ORDER BY d.day
        """, pair_id)

    usernames = {
        u["user_id"]: (u["username"] or str(u["user_id"]))
        for u in users
    }

    days = sorted({r["day"] for r in rows})
    labels = [d.strftime("%d.%m") for d in days]
    index = {d: i for i, d in enumerate(days)}

    kisses = defaultdict(lambda: [0] * len(days))
    hugs = defaultdict(lambda: [0] * len(days))

    for r in rows:
        if r["from_user"] is None:
            continue
        i = index[r["day"]]
        kisses[r["from_user"]][i] = r["kisses"]
        hugs[r["from_user"]][i] = r["hugs"]

    # ====== РИСУЕМ ГРАФИК ======
    plt.figure(figsize=(14, 6))

    for uid, values in kisses.items():
        plt.plot(
            labels,
            values,
            marker="o",
            label=f"@{usernames.get(uid, uid)} — поцелуи"
        )

    for uid, values in hugs.items():
        plt.plot(
            labels,
            values,
            linestyle="--",
            label=f"@{usernames.get(uid, uid)} — объятия"
        )

    plt.title("Любовная статистика за месяц")
    plt.xlabel("День")
    plt.ylabel("Количество")
    plt.grid(True)
    plt.legend()

    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=200, bbox_inches="tight")
    plt.close()

    photo = BufferedInputFile(
        buf.getvalue(),
        filename="love_month.png"
    )

    await msg.answer_photo(photo)
