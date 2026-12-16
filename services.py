"""Business logic and database operations for events, registrations and users."""

from datetime import date, datetime, time, timedelta

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import auth
import models
import schemas


class NotFoundError(Exception):
    """Raised when a requested event or registration does not exist."""


class ConflictError(Exception):
    """Raised when an action breaks a business rule (duplicate, full event)."""


def _count_registrations(db: Session, event_id: int) -> int:
    """Return how many registrations an event currently has."""
    return db.scalar(
        select(func.count())
        .select_from(models.Registration)
        .where(models.Registration.event_id == event_id)
    )


# ---------------------------------------------------------------- Events

def create_event(db: Session, data: schemas.EventCreate) -> models.Event:
    """Create and return a new event."""
    event = models.Event(**data.model_dump())
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def get_events(
    db: Session,
    skip: int = 0,
    limit: int = 10,
    title: str | None = None,
    event_date: date | None = None,
) -> list[models.Event]:
    """Return events with optional title/date filters and pagination."""
    query = select(models.Event)

    # Case-insensitive partial match: "python" finds "Python Workshop"
    if title:
        query = query.where(models.Event.title.ilike(f"%{title}%"))

    # Match any event that takes place on the given calendar day
    if event_date:
        day_start = datetime.combine(event_date, time.min)
        query = query.where(
            models.Event.event_date >= day_start,
            models.Event.event_date < day_start + timedelta(days=1),
        )

    # id is a tie-breaker so pages stay stable when dates are equal
    query = query.order_by(models.Event.event_date, models.Event.id)
    return list(db.scalars(query.offset(skip).limit(limit)))


def get_event(db: Session, event_id: int) -> models.Event:
    """Return one event or raise NotFoundError."""
    event = db.get(models.Event, event_id)
    if event is None:
        raise NotFoundError(f"Event {event_id} not found")
    return event


def update_event(db: Session, event_id: int, data: schemas.EventUpdate) -> models.Event:
    """Replace an event's fields. Capacity cannot drop below current registrations."""
    event = get_event(db, event_id)
    if data.max_capacity < _count_registrations(db, event_id):
        raise ConflictError("max_capacity is lower than the number of existing registrations")
    for field, value in data.model_dump().items():
        setattr(event, field, value)
    db.commit()
    db.refresh(event)
    return event


def delete_event(db: Session, event_id: int) -> None:
    """Delete an event (its registrations are deleted by cascade)."""
    event = get_event(db, event_id)
    db.delete(event)
    db.commit()


# --------------------------------------------------------- Registrations

def create_registration(
    db: Session, event_id: int, data: schemas.RegistrationCreate
) -> models.Registration:
    """Register an employee for an event, enforcing all business rules."""
    # Rule 3: event must exist. The row is locked so two simultaneous
    # requests cannot both take the last seat.
    event = db.get(models.Event, event_id, with_for_update=True)
    if event is None:
        raise NotFoundError(f"Event {event_id} not found")

    email = data.employee_email.lower()  # same email in different case = same person

    # Rule 1: no duplicate registration
    already_registered = db.scalar(
        select(models.Registration.id).where(
            models.Registration.event_id == event_id,
            models.Registration.employee_email == email,
        )
    )
    if already_registered:
        raise ConflictError("This employee is already registered for the event")

    # Rule 2: capacity limit
    if _count_registrations(db, event_id) >= event.max_capacity:
        raise ConflictError("Event has reached its maximum capacity")

    registration = models.Registration(
        event_id=event_id, employee_name=data.employee_name, employee_email=email
    )
    db.add(registration)
    try:
        db.commit()
    except IntegrityError:
        # The unique constraint is the last safety net against duplicates
        db.rollback()
        raise ConflictError("This employee is already registered for the event")
    db.refresh(registration)
    return registration


def get_registrations(
    db: Session, event_id: int, skip: int = 0, limit: int = 10
) -> list[models.Registration]:
    """Return an event's registrations, paginated (404 if the event does not exist)."""
    get_event(db, event_id)
    return list(
        db.scalars(
            select(models.Registration)
            .where(models.Registration.event_id == event_id)
            .order_by(models.Registration.registered_at, models.Registration.id)
            .offset(skip)
            .limit(limit)
        )
    )


def delete_registration(db: Session, registration_id: int) -> None:
    """Cancel a registration or raise NotFoundError."""
    registration = db.get(models.Registration, registration_id)
    if registration is None:
        raise NotFoundError(f"Registration {registration_id} not found")
    db.delete(registration)
    db.commit()


# ----------------------------------------------------------------- Users

def create_user(db: Session, data: schemas.UserCreate) -> models.User:
    """Create a user account with a hashed password (409 if the name is taken)."""
    username = data.username.lower()  # "Ali" and "ali" are the same account

    if db.scalar(select(models.User.id).where(models.User.username == username)):
        raise ConflictError("Username is already taken")

    user = models.User(username=username, hashed_password=auth.hash_password(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        # The unique constraint catches two simultaneous sign-ups
        db.rollback()
        raise ConflictError("Username is already taken")
    db.refresh(user)
    return user


def authenticate_user(db: Session, username: str, password: str) -> models.User | None:
    """Return the user if the credentials are correct, otherwise None."""
    user = db.scalar(select(models.User).where(models.User.username == username.lower()))
    if user is None or not auth.verify_password(password, user.hashed_password):
        return None
    return user
