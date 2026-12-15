"""FastAPI application entry point: exposes the event management endpoints."""

import datetime

from fastapi import Depends, FastAPI, Query, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

import models  # noqa: F401  (imported so the tables are registered on Base)
import schemas
import services
from db import Base, engine, get_db

# Create the database tables if they do not exist yet
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Corporate Event Management API",
    description="Internal event management system for Acme Corp.",
    version="1.0.0",
)


# ------------------------------------------------------ Error handling
# Services raise plain Python exceptions; here we translate them to HTTP.


@app.exception_handler(services.NotFoundError)
async def not_found_handler(
    request: Request, exc: services.NotFoundError
) -> JSONResponse:
    """Convert NotFoundError into a 404 response."""
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)}
    )


@app.exception_handler(services.ConflictError)
async def conflict_handler(
    request: Request, exc: services.ConflictError
) -> JSONResponse:
    """Convert ConflictError into a 409 response."""
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)}
    )


# --------------------------------------------------------------- Events


@app.post(
    "/events",
    response_model=schemas.EventResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Events"],
    summary="Create a new event",
)
def create_event(data: schemas.EventCreate, db: Session = Depends(get_db)):
    """Create an event and return it."""
    return services.create_event(db, data)


@app.get(
    "/events",
    response_model=list[schemas.EventResponse],
    tags=["Events"],
    summary="Retrieve all events",
)
def list_events(
    skip: int = Query(0, ge=0, description="Number of events to skip"),
    limit: int = Query(
        10, ge=1, le=100, description="Maximum number of events to return"
    ),
    title: str | None = Query(
        None, min_length=1, description="Search in title (case-insensitive)"
    ),
    date: datetime.date | None = Query(
        None, description="Only events on this date (YYYY-MM-DD)"
    ),
    db: Session = Depends(get_db),
):
    """Return events ordered by date, with optional pagination and filters."""
    return services.get_events(db, skip, limit, title, date)


@app.get(
    "/events/{event_id}",
    response_model=schemas.EventResponse,
    responses={404: {"description": "Event not found"}},
    tags=["Events"],
    summary="Retrieve a specific event",
)
def read_event(event_id: int, db: Session = Depends(get_db)):
    """Return one event by its ID."""
    return services.get_event(db, event_id)


@app.put(
    "/events/{event_id}",
    response_model=schemas.EventResponse,
    responses={
        404: {"description": "Event not found"},
        409: {"description": "Capacity lower than existing registrations"},
    },
    tags=["Events"],
    summary="Update an existing event",
)
def update_event(
    event_id: int, data: schemas.EventUpdate, db: Session = Depends(get_db)
):
    """Replace the fields of an existing event."""
    return services.update_event(db, event_id, data)


@app.delete(
    "/events/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"description": "Event not found"}},
    tags=["Events"],
    summary="Delete an event",
)
def delete_event(event_id: int, db: Session = Depends(get_db)):
    """Delete an event together with its registrations."""
    services.delete_event(db, event_id)


# -------------------------------------------------------- Registrations


@app.post(
    "/events/{event_id}/registrations",
    response_model=schemas.RegistrationResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        404: {"description": "Event not found"},
        409: {"description": "Duplicate registration or event is full"},
    },
    tags=["Registrations"],
    summary="Register for an event",
)
def register_for_event(
    event_id: int, data: schemas.RegistrationCreate, db: Session = Depends(get_db)
):
    """Register an employee for an event (no duplicates, capacity enforced)."""
    return services.create_registration(db, event_id, data)


@app.get(
    "/events/{event_id}/registrations",
    response_model=list[schemas.RegistrationResponse],
    responses={404: {"description": "Event not found"}},
    tags=["Registrations"],
    summary="View all registrations for an event",
)
def list_registrations(
    event_id: int,
    skip: int = Query(0, ge=0, description="Number of registrations to skip"),
    limit: int = Query(
        10, ge=1, le=100, description="Maximum number of registrations to return"
    ),
    db: Session = Depends(get_db),
):
    """Return the registrations of the given event, paginated."""
    return services.get_registrations(db, event_id, skip, limit)


@app.delete(
    "/registrations/{registration_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"description": "Registration not found"}},
    tags=["Registrations"],
    summary="Cancel a registration",
)
def cancel_registration(registration_id: int, db: Session = Depends(get_db)):
    """Cancel (delete) a registration."""
    services.delete_registration(db, registration_id)
