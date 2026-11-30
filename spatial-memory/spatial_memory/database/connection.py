"""
Database connection and session lifecycle management.
Optimized for SQLite with Write-Ahead Logging (WAL) and foreign keys enabled.
"""

from __future__ import annotations
from contextlib import contextmanager
import os
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, Session

from ..config import SpatialMemoryConfig
from .schema import Base


@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """
    Enforces SQLite WAL mode, foreign keys, and synchronous NORMAL for high performance.
    """
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.execute("PRAGMA busy_timeout=5000")
    cursor.close()


class DatabaseConnection:
    """
    Manages SQLAlchemy engine, schema creation, and session generation.
    """
    def __init__(self, config: Optional[SpatialMemoryConfig] = None):
        self.config = config or SpatialMemoryConfig()
        
        # Prepare directory if file-based database
        if self.config.db_path != ":memory:":
            db_file = Path(self.config.db_path)
            db_file.parent.mkdir(parents=True, exist_ok=True)
            db_uri = f"sqlite:///{self.config.db_path}"
        else:
            # Shared in-memory database for testing
            db_uri = "sqlite:///:memory:"

        self.engine = create_engine(
            db_uri,
            echo=False,
            future=True,
            connect_args={"check_same_thread": False} if ":memory:" not in db_uri else {}
        )
        self.session_factory = sessionmaker(
            bind=self.engine,
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
        )
        self.create_schema()

    def create_schema(self) -> None:
        """Creates all registered database tables if they do not exist."""
        Base.metadata.create_all(self.engine)

    def drop_schema(self) -> None:
        """Drops all database tables (useful for test resets)."""
        Base.metadata.drop_all(self.engine)

    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """
        Context manager for acquiring and closing a database session.
        Commits automatically on success; rolls back on exception.
        """
        session: Session = self.session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def close(self) -> None:
        """Disposes the underlying connection pool."""
        self.engine.dispose()
