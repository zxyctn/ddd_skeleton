import pytest

from src.app.errors import EventAlreadyRegisteredError, EventNotRegisteredError
from src.app.event import DomainEvent
from src.app.event_registry import EventRegistry


def test_event_registry_registers_event(event, event_type):
    registry = EventRegistry()
    registry.register(event_type)

    assert registry.resolve(event.__event__) == event_type


def test_event_registry_raises_if_already_registered(event_type):
    registry = EventRegistry()
    registry.register(event_type)

    with pytest.raises(EventAlreadyRegisteredError, match=event_type.__event__):
        registry.register(event_type)


def test_event_registry_raises_if_already_duplicate_name(event_type):
    class AnotherEvent(DomainEvent):
        __event__ = event_type.__event__

    registry = EventRegistry()
    registry.register(event_type)

    with pytest.raises(EventAlreadyRegisteredError, match=event_type.__event__):
        registry.register(AnotherEvent)


def test_event_registry_raises_if_not_registered(event, event_type):
    registry = EventRegistry()

    with pytest.raises(EventNotRegisteredError, match=event_type.__event__):
        registry.resolve(event.__event__)
