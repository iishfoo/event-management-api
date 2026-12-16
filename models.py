"""SQLAlchemy database models for the Event Management API."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db import Base


class Event(Base):
    """An event organised by the company (launch, workshop, etc.)."""

    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    event_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    max_capacity: Mapped[int] = mapped_column(Integer, nullable=False)

    # One event has many registrations. passive_deletes=True lets the database
    # remove them through the foreign key's ON DELETE CASCADE, so the ORM does
    # not have to load them first (lazy loading is not allowed in async code).
    registrations: Mapped[list["Registration"]] = relationship(
        back_populates="event", cascade="all, delete-orphan", passive_deletes=True
    )


class Registration(Base):
    """An employee's registration for a specific event."""

    __tablename__ = "registrations"

    # The same employee cannot register for the same event twice.
    # This is enforced at database level as a safety net.
    __table_args__ = (
        UniqueConstraint("event_id", "employee_email", name="uq_event_employee"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    event_id: Mapped[int] = mapped_column(
        ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    employee_name: Mapped[str] = mapped_column(String(100), nullable=False)
    employee_email: Mapped[str] = mapped_column(String(255), nullable=False)
    registered_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    event: Mapped["Event"] = relationship(back_populates="registrations")


class User(Base):
    """A user who can log in and manage events (JWT authentication)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    # Only the hash is stored, never the real password
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
