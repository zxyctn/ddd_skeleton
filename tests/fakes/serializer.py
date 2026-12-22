import dataclasses
from datetime import datetime
from typing import Any, get_type_hints
from uuid import UUID

from src.app.event import DomainEvent


class FakeEventSerializer:
    def serialize(self, event: DomainEvent) -> dict[str, Any]:
        return {
            key: str(value) if isinstance(value, UUID | datetime) else value
            for key, value in dataclasses.asdict(event).items()
        }

    def deserialize(self, payload: dict[str, Any], event_type: type[DomainEvent]) -> DomainEvent:
        hints = get_type_hints(event_type)
        kwargs = {}
        for key, value in payload.items():
            if hints[key] is UUID:
                value = UUID(value)
            elif hints[key] is datetime:
                value = datetime.fromisoformat(value)
            kwargs[key] = value
        return event_type(**kwargs)
