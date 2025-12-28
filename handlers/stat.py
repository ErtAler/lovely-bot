from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from datetime import date, datetime

router = Router()


@router.message(Command("stat"))
async def stat_cmd(msg: Message):
    user_id = msg.from_user.id
    pool = msg.bot.db_pool

    args = msg.text.split(maxsplit=1)
    mode = args[1].lower() if len(args) > 1 else None

    async with pool.acquire() as conn:
        pair = await conn.fetchrow("""
            SELECT p.id
            FROM users u
            JOIN pairs p ON p.id = u.pair_id
            WHERE u.user_id = $1
        """, user_id)

        if not pair:
            await msg.answer("💔 Ты не состоишь в паре")
            return

        pair_id = pair["id"]

        # ====== РЕЖИМЫ ======
        if mode == "all":
            title = "за всё время"
            where_sql = ""
            params = [pair_id, user_id]

        elif mode:
            try:
                month_date = datetime.strptime(mode, "%m-%Y")
                title = f"за {mode}"

                where_sql = """
                    AND date >= date_trunc('month', $3::date)
                    AND date < (date_trunc('month', $3::date) + interval '1 month')
                """
                params = [pair_id, user_id, month_date.date()]

            except ValueError:
                await msg.answer(
                    "❌ Неверный формат.\n\n"
                    "Используй:\n"
                    "`/stat` — текущий месяц\n"
                    "`/stat all` — за всё время\n"
                    "`/stat 11-2025` — нужный месяц",
                    parse_mode="Markdown"
                )
                return
        else:
            title = f"за {date.today().strftime('%m-%Y')}"
            where_sql = "AND date >= date_trunc('month', CURRENT_DATE)"
            params = [pair_id, user_id]

        # ====== ВСЕГО ======
        total = await conn.fetchrow(f"""
            SELECT
                COALESCE(SUM(kisses), 0) AS kisses,
                COALESCE(SUM(hugs), 0) AS hugs
            FROM stats
            WHERE pair_id = $1
              AND from_user = $2
              {where_sql}
        """, *params)

        # ====== СЕГОДНЯ (только если не all и не прошлый месяц) ======
        today_text = ""
        if not mode:
            today = await conn.fetchrow("""
                SELECT
                    COALESCE(SUM(kisses), 0) AS kisses,
                    COALESCE(SUM(hugs), 0) AS hugs
                FROM stats
                WHERE pair_id = $1
                  AND from_user = $2
                  AND date = CURRENT_DATE
            """, pair_id, user_id)

            today_text = (
                "\n📅 **Сегодня:**\n"
                f"💋 Поцелуев: **{today['kisses']}**\n"
                f"🤗 Объятий: **{today['hugs']}**"
            )

    text = (
        f"📊 **Твоя любовная статистика {title}**\n\n"
        f"💋 Поцелуев: **{total['kisses']}**\n"
        f"🤗 Объятий: **{total['hugs']}**"
        f"{today_text}"
    )

    await msg.answer(text, parse_mode="Markdown")
