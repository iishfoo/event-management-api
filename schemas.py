"""Pydantic schemas for request validation and API responses."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class EventBase(BaseModel):
    """Fields shared by event create/update requests."""

    # Strip leading/trailing spaces so a title like "   " is rejected as empty
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=200, examples=["Python Workshop"])
    description: str | None = Field(default=None, examples=["Hands-on intro to FastAPI"])
    event_date: datetime = Field(examples=["2026-11-20T10:00:00"])
    location: str = Field(min_length=1, max_length=255, examples=["Conference Room A"])
    max_capacity: int = Field(gt=0, examples=[50])  # must be greater than zero


class EventCreate(EventBase):
    """Request body for creating an event."""


class EventUpdate(EventBase):
    """Request body for updating an event (full replacement, as PUT implies)."""


class EventResponse(EventBase):
    """Event data returned by the API."""

    # Allows building this schema directly from a SQLAlchemy model object
    model_config = ConfigDict(from_attributes=True)

    id: int


class RegistrationCreate(BaseModel):
    """Request body for registering an employee to an event."""

    model_config = ConfigDict(str_strip_whitespace=True)

    employee_name: str = Field(min_length=1, max_length=100, examples=["Ali Khan"])
    employee_email: EmailStr = Field(examples=["ali.khan@acme.com"])


class RegistrationResponse(BaseModel):
    """Registration data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: int
    employee_name: str
    employee_email: EmailStr
    registered_at: datetime


class UserCreate(BaseModel):
    """Request body for registering a new user account."""

    # The pattern also keeps spaces out of usernames
    username: str = Field(
        min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$", examples=["osama_admin"]
    )
    password: str = Field(min_length=8, max_length=128, examples=["a-strong-password"])


class UserResponse(BaseModel):
    """User data returned by the API (never includes the password)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str


class Token(BaseModel):
    """Response returned after a successful login."""

    access_token: str
    token_type: str = "bearer"
