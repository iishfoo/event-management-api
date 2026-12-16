# Corporate Event Management API

A REST API for Acme Corp's internal event system. Employees can create and manage events, register for them, and cancel registrations. Built with **FastAPI**, **PostgreSQL**, **SQLAlchemy 2.0 (async)**, **Pydantic**, **JWT** authentication and **pytest**.

## Features

**Mandatory**
- Full CRUD for events (`/events`)
- Event registrations: register, list, cancel
- Business rules: no duplicate registration, no registration beyond capacity, no registration for non-existent events
- Pydantic validation, proper HTTP status codes, and automatic Swagger documentation

**Bonus**
- Pagination (`skip`, `limit`) on list endpoints
- Search and filtering by title and date
- JWT authentication (create, update and delete events require a token)
- Async database access (SQLAlchemy 2.0 async engine with `asyncpg`)
- Unit tests with pytest

## Project structure

```
event-management-api/
├── db.py              # Async engine, session factory and the get_db dependency
├── models.py          # SQLAlchemy models: Event, Registration, User
├── schemas.py         # Pydantic schemas for requests and responses
├── services.py        # Business logic and database operations
├── auth.py            # Password hashing, JWT creation, current-user dependency
├── main.py            # FastAPI app, routes and error handlers
├── tests/             # pytest suite (conftest.py + test files)
├── pytest.ini         # pytest configuration
├── requirements.txt   # Python dependencies
├── .env.example       # Template for the environment variables
└── AI_USAGE.md        # AI usage documentation
```

Routes in `main.py` stay thin: they validate input and call `services.py`, which holds all business logic. Services raise plain Python exceptions (`NotFoundError`, `ConflictError`) and `main.py` converts them to `404` and `409` responses.

## Installation

**Requirements:** Python 3.10 or newer and a running PostgreSQL server.

```bash
git clone https://github.com/iishfoo/event-management-api.git
cd event-management-api

python -m venv venv
# Windows:        venv\Scripts\activate
# macOS / Linux:  source venv/bin/activate

pip install -r requirements.txt
```

## Database configuration

1. Create two databases in PostgreSQL (for example with pgAdmin or `psql`):
   - `event_management` for the application
   - `event_management_test` for the tests (the tests drop and recreate its tables)

   ```sql
   CREATE DATABASE event_management;
   CREATE DATABASE event_management_test;
   ```

2. Copy `.env.example` to `.env` and fill it in:

   ```
   DATABASE_URL=postgresql+asyncpg://postgres:YOUR_PASSWORD@localhost:5432/event_management
   TEST_DATABASE_URL=postgresql+asyncpg://postgres:YOUR_PASSWORD@localhost:5432/event_management_test
   SECRET_KEY=<generate it, see below>
   ACCESS_TOKEN_EXPIRE_MINUTES=30
   ```

   Generate a secret key with:

   ```bash
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

   The URLs must use the `postgresql+asyncpg://` driver. If the password contains special characters (`@`, `#`, `/`, `:`, `%`), URL-encode it. `.env` is git-ignored and must never be committed.

Tables are created automatically when the application starts.

## Running the application

```bash
uvicorn main:app --reload
```

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## Authentication

Viewing events and managing registrations is public. Creating, updating and deleting events requires a JWT.

1. Create an account with `POST /auth/register` (`{"username": "admin", "password": "admin12345"}`).
2. Log in with `POST /auth/login` (form fields `username` and `password`) to receive an access token.
3. Send it as `Authorization: Bearer <token>`.

In Swagger UI, click **Authorize**, enter the username and password, and the token is attached to every request automatically. Tokens expire after `ACCESS_TOKEN_EXPIRE_MINUTES` minutes.

## API endpoints

| Method | Endpoint | Description | Auth | Success | Errors |
|--------|----------|-------------|------|---------|--------|
| POST | `/auth/register` | Create a user account | No | 201 | 409, 422 |
| POST | `/auth/login` | Log in and get a token | No | 200 | 401, 422 |
| POST | `/events` | Create an event | **Yes** | 201 | 401, 422 |
| GET | `/events` | List events (pagination, filters) | No | 200 | 422 |
| GET | `/events/{id}` | Get one event | No | 200 | 404 |
| PUT | `/events/{id}` | Update an event | **Yes** | 200 | 401, 404, 409, 422 |
| DELETE | `/events/{id}` | Delete an event and its registrations | **Yes** | 204 | 401, 404 |
| POST | `/events/{id}/registrations` | Register an employee | No | 201 | 404, 409, 422 |
| GET | `/events/{id}/registrations` | List an event's registrations | No | 200 | 404 |
| DELETE | `/registrations/{id}` | Cancel a registration | No | 204 | 404 |

### Pagination and filtering

```
GET /events?skip=0&limit=10
GET /events?title=python
GET /events?date=2026-12-20
GET /events?title=python&date=2026-12-20&skip=0&limit=5
```

- `skip` (default 0) and `limit` (default 10, maximum 100) also work on `GET /events/{id}/registrations`.
- `title` is a case-insensitive partial match. `date` (`YYYY-MM-DD`) matches events on that calendar day.

### Status codes

| Code | Meaning |
|------|---------|
| 200 | Successful retrieval or update |
| 201 | Resource created |
| 204 | Successful deletion |
| 401 | Missing, invalid or expired token, or wrong login credentials |
| 404 | Event or registration does not exist |
| 409 | Duplicate registration, event full, username taken, or capacity set below the current registrations |
| 422 | Invalid request data |

## Business rules

- An employee (identified by email, case-insensitive) cannot register for the same event twice. This is checked in the service layer and backed by a unique database constraint.
- An event cannot accept registrations beyond `max_capacity`. The event row is locked while registering, so two simultaneous requests cannot both take the last seat.
- Registering for a non-existent event returns 404.
- An event's capacity cannot be lowered below its current number of registrations.
- Deleting an event removes its registrations (database `ON DELETE CASCADE`).

## Validation

- Event title and location cannot be empty (whitespace is stripped).
- Event date must be a valid date-time.
- `max_capacity` must be greater than zero.
- Registration emails must be valid addresses.
- Usernames are 3 to 50 characters (letters, digits, `_`, `.`, `-`); passwords are at least 8 characters.

## Running the tests

The tests use a separate database and never touch application data.

```bash
pytest -v
```

Before running them, make sure `event_management_test` exists and `TEST_DATABASE_URL` is set in `.env`. The test fixtures refuse to run against a database whose name does not end in `_test`.

The suite covers:
- Event CRUD, validation errors, authentication rules (401), pagination and filters
- Registrations: success, duplicate (409), capacity limit (409), missing event (404), invalid data (422), cancellation, cascade on event deletion
- User registration, login, wrong credentials and invalid tokens

## Design decisions

- **Layered structure:** routes, business logic and database models live in separate files, as taught in the course.
- **Async all the way:** `AsyncSession` and `await` for every database call. Argon2 password hashing is CPU-heavy, so it runs in a worker thread (`asyncio.to_thread`) to keep the event loop free.
- **Passwords** are stored only as Argon2 hashes, never in plain text.
- **Secrets** (database URL, JWT key) are read from environment variables, not from source code.

## Git workflow

`main` is the stable branch. Each feature was developed on its own branch and merged with a merge commit:

`feature/event-crud`, `feature/registrations`, `feature/pagination-search`, `feature/jwt-auth`, `feature/async-db`, `feature/tests`, `docs/readme`

## Screenshots

Swagger UI screenshots of the tested endpoints are in the [`screenshots/`](screenshots/) folder.

## AI usage

AI tools were used as learning and development assistants. Details are in [AI_USAGE.md](AI_USAGE.md).
