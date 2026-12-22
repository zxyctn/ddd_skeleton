import os
from collections.abc import AsyncGenerator, Callable, Sequence
from typing import Any
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncEngine

from src.app.aggregate import AggregateRoot
from src.app.application import Application
from src.app.di import DI
from src.app.event import DomainEvent
from src.app.event_registry import EventRegistry
from src.app.module import Command, Module, Query
from src.infra.sqlalchemy.db import create_engine, create_session_factory
from tests.fakes.event_store import FakeEventStore
from tests.fakes.serializer import FakeEventSerializer
from tests.fakes.uow import FakeUnitOfWork


@pytest_asyncio.fixture
async def db_engine() -> AsyncGenerator[AsyncEngine, None]:
    url = os.environ["TEST_DATABASE_URL"]
    engine = create_engine(url)

    yield engine

    await engine.dispose()


@pytest.fixture
def session_factory(db_engine):
    return create_session_factory(db_engine)


@pytest_asyncio.fixture
async def db_session(session_factory):
    async with session_factory() as session:
        yield session


@pytest.fixture
def app() -> Application:
    return Application()


@pytest.fixture
def di() -> DI:
    return DI()


@pytest.fixture
def module() -> Module:
    return Module(name="test_module")


@pytest.fixture
def command() -> type[Command]:
    class TestCommand(Command):
        __command__ = "test_command"

        type Request = str
        type Response = str

    return TestCommand


@pytest.fixture
def query() -> type[Query]:
    class TestQuery(Query):
        __query__ = "test_query"

        type Request = str
        type Response = str

    return TestQuery


@pytest.fixture
def handler() -> Callable[..., Any]:
    async def _handler(data: str) -> str:
        return "handled"

    return _handler


@pytest.fixture
def make_event_type():
    def _inner(name: str) -> type[DomainEvent]:
        class Event(DomainEvent):
            __event__ = name

        Event.__name__ = Event.__qualname__ = name
        return Event

    return _inner


@pytest.fixture
def event_type(make_event_type) -> type[DomainEvent]:
    return make_event_type("test")


@pytest.fixture
def event(event_type) -> DomainEvent:
    return event_type()


@pytest.fixture
def agg() -> AggregateRoot:
    return AggregateRoot(aggregate_id=uuid4())


@pytest.fixture
def uow():
    return FakeUnitOfWork()


@pytest.fixture
def event_store():
    return FakeEventStore()


@pytest.fixture
def make_event_registry():
    def _inner(event_types: Sequence[type[DomainEvent]]):
        event_registry = EventRegistry()
        for event_type in event_types:
            event_registry.register(event_type)
        return event_registry

    return _inner


@pytest.fixture
def event_registry(event_type, make_event_registry):
    return make_event_registry((event_type,))


@pytest.fixture
def event_serializer():
    return FakeEventSerializer()
