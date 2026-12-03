"""Alembic environment."""

from alembic import context
from taramid.db import engine
from taramid.models import SQLModel

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=SQLModel.metadata)
    with context.begin_transaction():
        context.run_migrations()
