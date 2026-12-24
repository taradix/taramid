"""SQLAlchemy models."""

import uuid
from datetime import datetime as dt

from sqlalchemy import (
    JSON,
    DateTime,
    Enum,
    String,
    Uuid,
    inspect,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
)
from sqlalchemy.sql import func


class ReprMixin:

    def __repr__(self):
        mapper = inspect(self.__class__)
        attrs = [
            f"{n}={getattr(self, n)!r}"
            for n, c in mapper.columns.items()
        ]
        return f"<{self.__class__.__name__}({', '.join(attrs)})>"


class SQLModel(ReprMixin, DeclarativeBase):
    pass


class TimestampMixin:

    created: Mapped[dt] = mapped_column(
        DateTime(timezone=True),
        server_default=func.current_timestamp(),
    )


class InvitationModel(TimestampMixin, SQLModel):

    __tablename__ = "invitations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    first_name: Mapped[str] = mapped_column(String(100))
    last_name: Mapped[str] = mapped_column(String(100))
    groups: Mapped[list[str]] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(
        Enum("pending", "accepted", "expired", name="invitation_status"),
        default="pending",
    )
    expires_at: Mapped[dt] = mapped_column(DateTime(timezone=True))
    accepted_at: Mapped[dt | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid)
    user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
