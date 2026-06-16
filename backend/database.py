"""
Database connection configuration.

Uses SQLAlchemy + PostgreSQL, configured via the ``DATABASE_URL`` environment variable.
"""

import logging
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from dotenv import load_dotenv
from pathlib import Path

# Load .env from the project root
_dotenv_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=_dotenv_path)

logger = logging.getLogger(__name__)

# ── Database URL ─────────────────────────────────────────────────────────
# Format: postgresql://user:password@host:port/database
_DEFAULT_DB_URL = "postgresql://postgres:CHANGE_ME@localhost:5432/facade_fast"

DATABASE_URL = os.getenv("DATABASE_URL", _DEFAULT_DB_URL)

# ── Engine & Session Factory ──────────────────────────────────────────────
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


# ── Dependency Injection ─────────────────────────────────────────────────


def get_db():
    """FastAPI dependency: provides a database session, auto-closes after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
