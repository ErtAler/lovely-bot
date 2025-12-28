import asyncpg

async def create_pool():
    return await asyncpg.create_pool(
        user="postgres",
        password="Obamabanana23",
        database="lovelybase",
        host="localhost",
        port=5432
    )
