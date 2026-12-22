from uuid import uuid4

import pytest
from sqlalchemy import text

from src.infra.sqlalchemy.uow import SQLAlchemyUOW


@pytest.fixture
async def uow_table(db_engine):
    async with db_engine.begin() as conn:
        await conn.execute(text("CREATE SCHEMA IF NOT EXISTS test_infra"))
        await conn.execute(
            text("""
            CREATE TABLE IF NOT EXISTS test_infra.uow (
                id UUID PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)
        )

        await conn.execute(text("TRUNCATE TABLE test_infra.uow"))


@pytest.mark.usefixtures("uow_table")
class TestSQLAlchemyUOW:
    async def test_uow_commits(self, db_engine, session_factory):
        record_id = uuid4()

        # Execute a database operation inside our UoW
        async with SQLAlchemyUOW(session_factory) as uow:
            assert uow.session is not None

            await uow.session.execute(
                text("INSERT INTO test_infra.uow (id, value) VALUES (:id, :value)"),
                {"id": record_id, "value": "committed"},
            )

        # Verify using a separate database connection
        async with db_engine.connect() as conn:
            result = await conn.execute(
                text("SELECT value FROM test_infra.uow WHERE id = :id"),
                {"id": record_id},
            )

        assert result.scalar_one() == "committed"

    async def test_uow_rolls_back(self, db_engine, session_factory):
        record_id = uuid4()

        with pytest.raises(ValueError, match="Something went wrong"):
            async with SQLAlchemyUOW(session_factory) as uow:
                assert uow.session is not None

                await uow.session.execute(
                    text("INSERT INTO test_infra.uow (id, value) VALUES (:id, :value)"),
                    {"id": record_id, "value": "should_rollback"},
                )

                raise ValueError("Something went wrong")

        # Verify that the record was NOT persisted
        async with db_engine.connect() as conn:
            result = await conn.execute(
                text("SELECT value FROM test_infra.uow WHERE id = :id"),
                {"id": record_id},
            )

        assert result.scalar_one_or_none() is None

    async def test_uow_closes_session(self, session_factory):
        uow = SQLAlchemyUOW(session_factory)

        async with uow:
            assert uow.session is not None

        assert uow.session is None
