from uuid import UUID

from sqlalchemy import func, insert, select

from src.app.errors import ConcurrencyError
from src.app.event import DomainEvent
from src.app.event_registry import EventRegistry
from src.app.event_serializer import EventSerializer
from src.app.event_store import EventStore
from src.infra.sqlalchemy.tables import Events
from src.infra.sqlalchemy.uow import NoDBSessionFound, SQLAlchemyUOW


class SQLAlchemyEventStore(EventStore):
    def __init__(
        self,
        uow: SQLAlchemyUOW,
        registry: EventRegistry,
        serializer: EventSerializer,
    ) -> None:
        self.uow = uow
        self.registry = registry
        self.serializer = serializer

    async def load(self, aggregate_id: UUID) -> tuple[DomainEvent, ...]:
        session = self.uow.session
        if session is None:
            raise NoDBSessionFound()

        stmt = select(Events).where(Events.aggregate_id == aggregate_id).order_by(Events.version)
        result = await session.execute(stmt)
        rows = result.scalars().all()

        return tuple(
            self.serializer.deserialize(row.payload, self.registry.resolve(row.event_type))
            for row in rows
        )

    async def append(
        self,
        aggregate_id: UUID,
        expected_version: int,
        events: tuple[DomainEvent, ...],
    ) -> None:
        session = self.uow.session
        if session is None:
            raise NoDBSessionFound()

        stmt = select(func.coalesce(func.max(Events.version), 0)).where(
            Events.aggregate_id == aggregate_id
        )
        result = await session.execute(stmt)
        current_version = result.scalar_one()

        if current_version != expected_version:
            raise ConcurrencyError(
                aggregate_id=aggregate_id,
                expected=expected_version,
                actual=current_version,
            )

        if not events:
            return

        rows = [
            {
                "id": event.event_id,
                "aggregate_id": aggregate_id,
                "version": expected_version + index,
                "event_type": event.__event__,
                "payload": self.serializer.serialize(event),
            }
            for index, event in enumerate(events, start=1)
        ]

        await session.execute(insert(Events), rows)
