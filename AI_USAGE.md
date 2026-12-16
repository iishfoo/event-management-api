# AI Usage Documentation

This document describes how AI assistance was used in the Corporate Event Management API assignment.

## Tools and models

| Item | Details |
|------|---------|
| Tool | Claude (Anthropic), used through the claude.ai chat interface |
| Model | `<write the model name shown in the chat's model selector>` |

## Configuration

- Default chat settings, no custom system prompt.
- `<note any setting you changed, for example web search, extended thinking, or memory>`

## How AI was used

The AI acted as a step-by-step tutor and code assistant. The work was done one stage at a time, each on its own Git branch:

1. **Project setup:** virtual environment, dependencies, `.gitignore`, Git initialisation and GitHub repository.
2. **PostgreSQL setup:** creating the database, connection string, and fixing driver and password errors.
3. **Core code:** `db.py`, `models.py`, `schemas.py`, `services.py`, `main.py` (event CRUD and registrations with the three business rules).
4. **Bonus features:** pagination and filtering, JWT authentication (`auth.py`), migration to async SQLAlchemy, and the pytest suite.
5. **Debugging:** missing `psycopg`/`greenlet` packages, Git branch and merge problems, `.env` and test-database errors.
6. **Documentation:** README structure and this document.

## What I did myself

- Ran every step on my machine, created the databases, and tested each endpoint in Swagger UI.
- Reported errors back, applied the fixes, and re-tested.
- Created the Git branches, made the commits and merges, and pushed to GitHub.
- `<add anything else you did or changed on your own>`

## Prompts and chat history

The complete list of prompts and the full chat history are included in:

- `<file name of the exported chat, for example ai-chat-history.pdf>`

## Understanding of the code

I can explain the submitted code, including the layered structure, how the business rules are enforced, how JWT authentication works, why the database calls are async, and how the tests are isolated from the application database.
