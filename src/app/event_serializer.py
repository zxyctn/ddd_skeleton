from typing import Any, Protocol

from src.app.event import DomainEvent


class EventSerializer(Protocol):
    def serialize(self, event: DomainEvent) -> dict[str, Any]: ...

    def deserialize(
        self,
        payload: dict[str, Any],
        event_type: type[DomainEvent],
    ) -> DomainEvent: ...
