import asyncio
from uuid import uuid4

import pytest

from src.app.errors import ConcurrentAppendError, VersionMismatchError
from src.infra.sqlalchemy.event_store import SQLAlchemyEventStore
from src.infra.sqlalchemy.uow import NoDBSessionFound, SQLAlchemyUOW


@pytest.fixture
def make_uow(session_factory):
    def _inner(session_factory=session_factory):
        return SQLAlchemyUOW(session_factory=session_factory)

    return _inner


@pytest.fixture
def uow(make_uow):
    return make_uow()


@pytest.fixture
def make_event_store(uow, event_registry, event_serializer):
    def _inner(uow=uow, event_registry=event_registry, event_serializer=event_serializer):
        return SQLAlchemyEventStore(
            uow=uow, event_registry=event_registry, event_serializer=event_serializer
        )

    return _inner


@pytest.fixture
def event_store(make_event_store):
    return make_event_store()


class TestSQLAlchemyEventStoreLoad:
    async def test_no_db_session_found(self, event_store):
        with pytest.raises(NoDBSessionFound):
            await event_store.load(uuid4())

    async def test_store_loads_no_events_for_id(self, event, event_store):
        agg_id = uuid4()

        async with event_store.uow:
            await event_store.append(uuid4(), 0, (event,))
            assert await event_store.load(agg_id) == ()

    async def test_appended_events_are_committed_in_order(
        self, make_uow, make_event_type, make_event_store, make_event_registry
    ):
        agg_id = uuid4()

        event_type_1 = make_event_type("event_1")
        event_type_2 = make_event_type("event_2")
        event_registry = make_event_registry((event_type_1, event_type_2))
        events = (event_type_1(), event_type_2(), event_type_1())

        async with make_uow() as uow:
            await make_event_store(uow=uow, event_registry=event_registry).append(agg_id, 0, events)

        async with make_uow() as uow:
            loaded = await make_event_store(uow=uow, event_registry=event_registry).load(agg_id)

        assert loaded == events


class TestSQLAlchemyEventStoreAppend:
    async def test_append_no_db_session_found(self, event_store):
        with pytest.raises(NoDBSessionFound):
            await event_store.append(uuid4(), 0, ())

    async def test_append_raises_for_incorrect_expected_version(
        self, event, make_uow, make_event_store
    ):
        agg_id = uuid4()
        async with make_uow() as uow:
            await make_event_store(uow=uow).append(agg_id, 0, (event,))

        async with make_uow() as uow:
            with pytest.raises(VersionMismatchError, match=f"expected {0}, actual {1}"):
                await make_event_store(uow=uow).append(agg_id, 0, (event,))

        async with make_uow() as uow:
            assert await make_event_store(uow=uow).load(agg_id) == (event,)

    async def test_append_events_in_order(
        self, make_uow, make_event_type, make_event_registry, make_event_store
    ):
        agg_id = uuid4()
        event_type_1 = make_event_type("event_1")
        event_type_2 = make_event_type("event_2")
        event_registry = make_event_registry((event_type_1, event_type_2))

        event_1 = event_type_1()
        event_2 = event_type_2()
        event_3 = event_type_1()

        async with make_uow() as uow:
            await make_event_store(uow=uow, event_registry=event_registry).append(
                agg_id, 0, (event_1,)
            )

        async with make_uow() as uow:
            await make_event_store(uow=uow, event_registry=event_registry).append(
                agg_id, 1, (event_2, event_3)
            )

        async with make_uow() as uow:
            assert await make_event_store(uow=uow, event_registry=event_registry).load(agg_id) == (
                event_1,
                event_2,
                event_3,
            )

    async def test_append_empty_batch_no_op(self, make_uow, make_event_store):
        agg_id = uuid4()
        async with make_uow() as uow:
            await make_event_store(uow=uow).append(agg_id, 0, ())

        async with make_uow() as uow:
            assert await make_event_store(uow=uow).load(agg_id) == ()

    async def test_append_empty_batch_raises_for_incorrect_expected_version(
        self, make_uow, make_event_store
    ):
        agg_id = uuid4()
        async with make_uow() as uow:
            with pytest.raises(VersionMismatchError, match=f"expected {1}, actual {0}"):
                await make_event_store(uow=uow).append(agg_id, 1, ())

    async def test_append_rollsback_when_fails(self, make_uow, make_event_store, event):
        agg_id = uuid4()
        with pytest.raises(RuntimeError):
            async with make_uow() as uow:
                await make_event_store(uow=uow).append(agg_id, 0, (event,))
                raise RuntimeError

        async with make_uow() as uow:
            assert await make_event_store(uow=uow).load(agg_id) == ()

    async def test_append_raises_when_uows_race(self, make_uow, make_event_store, event_type):
        agg_id = uuid4()

        async def append_once():
            async with make_uow() as uow:
                await make_event_store(uow=uow).append(agg_id, 0, (event_type(),))

        results = await asyncio.gather(append_once(), append_once(), return_exceptions=True)

        errors = [r for r in results if isinstance(r, Exception)]
        assert len(errors) == 1
        assert isinstance(errors[0], ConcurrentAppendError)
