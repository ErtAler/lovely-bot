from datetime import date
from asyncpg import Pool


async def add_love(user_id: int, field: str, db_pool: Pool) -> bool:
    async with db_pool.acquire() as conn:
        pair_id = await conn.fetchval(
            "SELECT pair_id FROM users WHERE user_id=$1",
            user_id
        )
        if not pair_id:
            return False

        partner = await conn.fetchval("""
            SELECT CASE WHEN user1=$1 THEN user2 ELSE user1 END
            FROM pairs
            WHERE id=$2
        """, user_id, pair_id)

        today = date.today()

        await conn.execute("""
            INSERT INTO stats (pair_id, from_user, to_user, date, kisses, hugs)
            VALUES ($1, $2, $3, $4, 0, 0)
            ON CONFLICT DO NOTHING
        """, pair_id, user_id, partner, today)

        await conn.execute(f"""
            UPDATE stats
            SET {field} = {field} + 1
            WHERE pair_id=$1 AND from_user=$2 AND date=$3
        """, pair_id, user_id, today)

    return True


async def get_pair_id(user_id: int, db_pool: Pool):
    async with db_pool.acquire() as conn:
        return await conn.fetchval(
            "SELECT pair_id FROM users WHERE user_id=$1",
            user_id
        )
