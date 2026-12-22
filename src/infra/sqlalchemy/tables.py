from typing import Any
from uuid import UUID

from sqlalchemy import String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.infra.sqlalchemy.base import Base

EVENTS_AGGREGATE_VERSION_CONSTRAINT = "uq_events_aggregate_version"


class Events(Base):
    __tablename__ = "events"

    __table_args__ = (
        UniqueConstraint(
            "aggregate_id",
            "version",
            name=EVENTS_AGGREGATE_VERSION_CONSTRAINT,
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    aggregate_id: Mapped[UUID]
    version: Mapped[int]
    event_type: Mapped[str] = mapped_column(String(255))
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
