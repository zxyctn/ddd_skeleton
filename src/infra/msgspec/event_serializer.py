from typing import Any, cast

import msgspec

from src.app.event import DomainEvent
from src.app.event_serializer import EventSerializer


class MsgspecEventSerializer(EventSerializer):
    def serialize(self, event: DomainEvent) -> dict[str, Any]:
        return cast(dict[str, Any], msgspec.to_builtins(event))

    def deserialize(
        self,
        payload: dict[str, Any],
        event_type: type[DomainEvent],
    ) -> DomainEvent:
        return msgspec.convert(payload, type=event_type)
