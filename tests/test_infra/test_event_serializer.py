from dataclasses import dataclass
from datetime import datetime
from uuid import UUID, uuid4

from src.app.event import DomainEvent
from src.infra.msgspec.event_serializer import MsgspecEventSerializer


@dataclass(frozen=True)
class ItemCreated(DomainEvent):
    __event__ = "item_created"

    id: UUID
    name: str


def test_event_serialization_round_trip():
    serializer = MsgspecEventSerializer()
    event = ItemCreated(id=uuid4(), name="test")

    payload = serializer.serialize(event)

    assert payload["id"] == str(event.id)
    assert payload["name"] == event.name
    assert payload["event_id"] == str(event.event_id)
    assert datetime.fromisoformat(payload["timestamp"]) == event.timestamp

    restored = serializer.deserialize(payload, ItemCreated)

    assert restored == event
