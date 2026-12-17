from src.app.errors import EventAlreadyRegisteredError, EventNotRegisteredError
from src.app.event import DomainEvent


class EventRegistry:
    def __init__(self) -> None:
        self._events: dict[str, type[DomainEvent]] = {}

    def register(self, event_type: type[DomainEvent]) -> None:
        name = event_type.__event__
        if name in self._events:
            raise EventAlreadyRegisteredError(name)
        self._events[name] = event_type

    def resolve(self, name: str) -> type[DomainEvent]:
        try:
            return self._events[name]
        except KeyError:
            raise EventNotRegisteredError(name=name) from None
