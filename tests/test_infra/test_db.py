from sqlalchemy import text


async def test_database_connection(db_engine):
    async with db_engine.connect() as conn:
        result = await conn.execute(text("SELECT 1"))

    assert result.scalar_one() == 1
