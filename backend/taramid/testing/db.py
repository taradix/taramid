"""Database fixtures."""

import pytest
from attrs import define, field
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from taramid.models import SQLModel


@pytest.fixture(scope="session")
def db_engine():
    """Create an in-memory SQLite engine with the tables of the models."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    SQLModel.metadata.create_all(engine)
    try:
        yield engine
    finally:
        SQLModel.metadata.drop_all(engine)


@pytest.fixture
def db_session(db_engine):
    """Create a new database session with a rollback at the end of the test."""
    SessionLocal = sessionmaker(
        bind=db_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        future=True,
    )

    connection = db_engine.connect()
    transaction = connection.begin()
    session = SessionLocal(bind=connection)
    try:
        yield session
    finally:
        session.close()
        if transaction.is_active:
            transaction.rollback()
        connection.close()


@define(frozen=True)
class DbModel:
    """Fixture for adding unique models to the database."""

    session = field()
    unique = field()

    def __call__(self, model, **kwargs):
        """Make a unique model and add it to the database.

        This also flushes the session so that the default values are realized.
        """
        obj = self.unique("db-model", model, **kwargs)
        self.session.add(obj)
        self.session.flush()

        return obj


@pytest.fixture
def db_model(db_session, unique):
    """Database model fixture."""
    return DbModel(db_session, unique)
