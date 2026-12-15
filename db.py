"""Database connection and session configuration."""

import os
from collections.abc import Generator

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# Load variables from the .env file into the environment
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set. Check your .env file.")

# The engine manages the actual connections to PostgreSQL
engine = create_engine(DATABASE_URL)

# Each request gets its own session created from this factory
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    """Base class that all SQLAlchemy models inherit from."""


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency: yield a database session and always close it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
