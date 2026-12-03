"""Unique fixtures for data generation."""

import uuid
from datetime import UTC, datetime
from functools import partial
from secrets import choice

from sqlalchemy.types import JSON, DateTime, Enum, String, Uuid


def unique_db_model(unique, model, **data):
    """Make a unique database model."""
    # Only make values for columns that absolutely need a value.
    for column in model.__table__.columns:
        if not (column.nullable or column.default or column.server_default):
            data.setdefault(column.name, unique("db-value", column.type))

    return model(**data)


def unique_db_value(unique, column_type):
    """Make a unique database value given a type."""
    # Enum before String, which it subclasses.
    for value_type, value_factory in [
        (DateTime, lambda: datetime.now(UTC)),
        (Enum, lambda: choice(column_type.enums)),
        (JSON, list),
        (String, partial(unique, "text")),
        (Uuid, uuid.uuid4),
    ]:
        if isinstance(column_type, value_type):
            return value_factory()

    raise ValueError(f"Column type {column_type!r} not supported")
