# GTI Performance

A Flask REST API for managing user-owned MK3 Volkswagen
GTI VR6 performance builds.

## Implemented Features

- User registration and password hashing
- JWT authentication and user profiles
- Role-based administrator authorization
- User-owned performance build CRUD
- Ownership-scoped pagination
- Request validation and structured JSON errors
- SQLAlchemy relationships and foreign keys
- Alembic database migrations
- Docker Compose deployment with PostgreSQL

## Quick Start

Requirements: Git, Docker with Docker Compose, and Python 3.

### 1. Clone the repository

    git clone https://github.com/Catanz85/gti-performance.git
    cd gti-performance

### 2. Generate local environment credentials

    python3 scripts/setup_compose_env.py

The script generates a private .env file with random
application, JWT, and PostgreSQL credentials.

Existing environment files are never overwritten.
See .env.example for the configuration variables.

To select an alternative host port, use:

    python3 scripts/setup_compose_env.py --port 18080

Ensure previously exported environment variables do not
override the generated Compose configuration.

### 3. Start Docker Compose

    docker compose up -d --build

PostgreSQL starts first and must pass its health check.
The web container applies Alembic migrations before
starting Gunicorn.

### 4. Verify application readiness

    docker compose ps
    curl -i http://127.0.0.1:8000/health

Expected HTTP status: 200.

Expected JSON response:

    {"status":"ok"}

Adjust the URL when using an alternative host port.
Allow time for database initialization and migrations.

### 5. Stop the application

    docker compose down

The PostgreSQL named volume is retained.

## API Reference

| Method | Endpoint | Access |
|---|---|---|
| GET | /health | Public |
| POST | /users | Public |
| POST | /users/login | Public |
| GET | /users/me | Authenticated |
| PATCH | /users/me | Authenticated |
| GET | /build-summary | Authenticated |
| POST | /performance-builds | Authenticated |
| GET | /performance-builds | Authenticated |
| GET | /performance-builds/{id} | Owner |
| PATCH | /performance-builds/{id} | Owner |
| DELETE | /performance-builds/{id} | Owner |
| GET | /admin/status | Administrator |

### Registration and Login

POST /users and POST /users/login accept JSON containing
exactly email and password.

Successful registration returns HTTP 201.
Successful login returns HTTP 200 and access_token.

Protected endpoints require the following HTTP header:

    Authorization: Bearer YOUR_ACCESS_TOKEN

### Create a Performance Build

Send an authenticated POST request to /performance-builds
with a JSON payload such as:

    {
      "build_name": "MK3 VR6 Example",
      "model_year": 1996,
      "engine_code": "AAA",
      "displacement_liters": 2.8,
      "aspiration": "Naturally aspirated",
      "horsepower": 174,
      "torque_lb_ft": 173
    }

Successful creation returns HTTP 201 with the record ID
and authenticated owner's user ID.

### Retrieve a Performance Build

Send an authenticated GET request to:

    /performance-builds/{id}

Replace the ID with the value returned during creation.
Successful retrieval by the owner returns HTTP 200.

### Ownership Protection

The server determines ownership using the authenticated
user identity. Clients cannot supply ownership fields.

Individual record retrieval and collection queries are
scoped to the authenticated owner.

An authenticated user attempting to retrieve another
user's existing record receives HTTP 404:

    {
      "code": "build_not_found",
      "message": "Performance build not found."
    }

## Technology Stack

Python 3.13, Flask, SQLAlchemy, Flask-Migrate, Alembic,
PostgreSQL 16, SQLite, PyJWT, Gunicorn and Docker Compose.

## Project Structure

- gti_performance/: Application source
- migrations/: Database migration history
- scripts/: Local environment setup utilities
- Dockerfile: Application container definition
- compose.yaml: Web and PostgreSQL configuration
- ENGINEERING_EVIDENCE.md: Historical verification evidence

## Data Persistence

The PostgreSQL named volume retains data across container
restarts and normal Docker Compose shutdowns.

Existing SQLite databases are not imported automatically.

## Security and Deployment

The Compose web port is bound to the local loopback
interface. PostgreSQL is reachable on the internal
Compose network.

Never commit generated environment files or credentials.

The local Compose stack is intended for development and
acceptance testing. Public hosting requires additional
deployment and operational safeguards.

## Hosted Deployment

The Docker image runs migrations before Gunicorn starts.
Use a single web instance for this release and configure
the hosting environment with SECRET_KEY, JWT_SECRET,
JWT_SECRET_KEY, DATABASE_URL, APP_CONFIG=production
and the provider-assigned PORT.

Use /health as the host health-check endpoint.

## Automated Acceptance Verification

With Docker Compose running and the health endpoint ready,
execute:

    python3 scripts/verify_acceptance.py

For an alternative host port:

    python3 scripts/verify_acceptance.py --base-url http://127.0.0.1:18080

The verifier uses Python's standard library and real HTTP
requests against the running application.

It creates two synthetic user accounts and a performance
build, verifies authentication and record ownership,
and checks that the second user cannot retrieve the
first user's existing record.

It also checks validation, unauthenticated access,
collection isolation, and JSON response contracts.

Run this verifier against a local acceptance database.
Synthetic test records remain in the database.

See REMEDIATION_EVIDENCE.md for recorded qualification
results.
