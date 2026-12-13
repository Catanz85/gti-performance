# GTI Performance

## Project Overview

GTI Performance is a standalone Flask application focused
on managing MK3 Volkswagen GTI VR6 performance build data.

The initial reference vehicle is a 1996 MK3 GTI with a
2.8-liter 12-valve AAA VR6 engine.

The current application implements an application factory,
environment-driven configuration, SQLAlchemy modeling,
database migrations, persistent storage, and a build-summary
endpoint.

The planned capstone will extend this foundation to support
user-owned performance builds. Authentication and full CRUD
operations have not yet been implemented.

## Technology Stack

- Python 3.13.5 (Python 3.10 or newer required)
- Flask
- Flask-SQLAlchemy
- Flask-Migrate
- Alembic
- SQLite
- python-dotenv
- PyJWT (installed for future authentication functionality)
- Git

## Project Architecture

- gti_performance/__init__.py: Application factory
- gti_performance/settings.py: Configuration management
- gti_performance/extensions.py: Extension definitions
- gti_performance/builds.py: PerformanceBuild model
- gti_performance/performance.py: Blueprint and endpoint
- migrations/: Database migration history
- run.py: Application entry point
- requirements.txt: Dependency declaration
- .env.example: Environment configuration template

## Installation

Clone the repository and enter the project directory:

```bash
git clone https://github.com/Catanz85/gti-performance.git
cd gti-performance
```

Create and activate an isolated Python environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the pinned dependencies:

```bash
python -m pip install -r requirements.txt
python -m pip check
```

Complete the environment configuration below before running
migration or application startup commands.

## Environment Configuration

Create a private local environment file from the safe template:

```bash
cp .env.example .env
```

Generate independent random secrets for SECRET_KEY and
JWT_SECRET. The following command can be run separately
for each secret:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Insert the generated values into the local .env file.
Do not publish or commit these values.

| Variable | Purpose |
|---|---|
| APP_CONFIG | Selects development, testing, or production |
| SECRET_KEY | Private Flask application secret |
| JWT_SECRET | Private secret reserved for future JWT functionality |
| DATABASE_URL | Environment-controlled SQLAlchemy database URI |
| TEST_DATABASE_URI | Optional explicit testing database override |
| APP_PORT | Local application port, default 5060 |

The .env.example file contains safe placeholders and local
SQLite URI examples.

The real .env file is excluded from Git. Local secrets
must never be included in source code or engineering evidence.

A SQLite URI such as sqlite:///dev.db resolves relative to
the Flask application instance directory.

## Application Factory

The application is created using:

    create_app("development")
    create_app("testing")

Configuration is loaded before database-dependent
extensions are initialized.

The model is imported before migration initialization,
and the performance blueprint is registered in the factory.

Invalid configuration names and missing required environment
variables produce explicit errors.

## Configuration Environments

The application provides three configuration classes.

| Configuration | Debug | Testing | Database selection |
|---|---|---|---|
| DevelopmentConfig | True | False | DATABASE_URL, otherwise sqlite:///dev.db |
| TestingConfig | False | True | TEST_DATABASE_URI when provided, otherwise required DATABASE_URL |
| ProductionConfig | False | False | Required DATABASE_URL |

Both SECRET_KEY and JWT_SECRET are required in all environments.

Development uses sqlite:///dev.db only when DATABASE_URL
is absent or empty.

Testing supports an explicit database override to preserve
database isolation. Tests should always use an isolated
database configuration.

Testing and production do not silently adopt the development
fallback.

The factory loads environment variables before creating the
selected configuration instance. Configuration is applied
before database extensions are initialized.

Select a configuration explicitly:

```python
create_app("development")
create_app("testing")
create_app("production")
```

Unknown configuration names and missing required environment
variables cause explicit failures.

ProductionConfig provides configuration selection only.
It does not imply that the application is deployed or
production-ready.

## Database Model

The PerformanceBuild model contains:

- id
- build_name
- model_year
- engine_code
- displacement_liters
- aspiration
- horsepower
- torque_lb_ft
- created_at

The model includes a generated primary key, required fields,
and check constraints for meaningful build names and positive
displacement, horsepower, and torque values.

## Database Migrations

The existing database schema is managed using Flask-Migrate
and Alembic.

The repository already contains the initial migration.
Do not initialize a second migration directory.

After installing dependencies and configuring .env, prepare
the local development database:

```bash
export APP_CONFIG=development
python -m flask --app run db upgrade
```

Verify the applied migration:

```bash
python -m flask --app run db current
python -m flask --app run db heads
python -m flask --app run db check
```

Initial migration revision:

    db94bf7635a5

For a fresh checkout, use the committed migration rather
than generating a duplicate migration.

Database tables are created through migrations rather than
manual table creation or db.create_all().

Local SQLite files are excluded from version control.
A fresh migrated database does not contain the original
developer's reference build records.

## Application Startup

After completing installation, environment configuration,
and database migration preparation:

```bash
export APP_CONFIG=development
python run.py
```

Default local address:

    http://127.0.0.1:5060

The port can be changed through APP_PORT in the environment.

For a local verification run without the interactive debugger
or automatic reloader, use:

```bash
python -m flask --app 'gti_performance:create_app("development")' run --host 127.0.0.1 --port 5060 --no-reload --no-debugger
```

Stop the development server with Ctrl+C when verification
is complete.

## Endpoint Verification

    curl -i http://127.0.0.1:5060/build-summary

The endpoint returns JSON describing the application,
active configuration, database connectivity, and build count.

Expected HTTP status:

    200 OK

Example response from the development database:

    {
      "application": "GTI Performance",
      "build_count": 1,
      "configuration": "development",
      "database": "connected",
      "platform": "MK3 GTI VR6",
      "status": "operational"
    }

A newly migrated database without seed data returns a
build_count of 0.

Database operation failures return HTTP 503.

## Development Reference Build

The local development database contains one illustrative build:

- Build: Project MK3 VR6
- Model year: 1996
- Engine code: AAA
- Displacement: 2.8 liters
- Aspiration: Naturally aspirated
- Horsepower: 172
- Torque: 173 lb-ft

These performance values are illustrative seed data,
not independently measured dyno results.

The reference build was inserted through SQLAlchemy.
The local database is intentionally excluded from Git.

## Runtime Verification Results

- HTTP status: 200 OK
- Database: Connected
- Application status: Operational
- Stored build count: 1
- Observed local response time: 0.002350 seconds
- Applied migration: db94bf7635a5
- Schema drift: None detected by Alembic

The response time represents one observed local request,
not a production benchmark.

## Known Limitations

The current application is intentionally limited to its
verified foundation.

The project does not yet implement:

- User registration or login
- Password hashing
- JWT issuance or authentication enforcement
- Authorization or user-owned build access
- Full CRUD endpoints
- Relationships or foreign keys
- Async processing
- Caching or rate limiting
- External API integrations
- A complete automated application test suite
- Production deployment infrastructure

PyJWT and environment-controlled JWT_SECRET configuration
are available, but authentication behavior is not implemented.

SQLite does not enforce VARCHAR length limits solely through
the declared column type. Additional input validation will
be appropriate when write endpoints are introduced.

Existing engineering verification results describe the
application state at the time those checks were executed.

## Local Docker Compose with PostgreSQL

The Compose database starts empty. Existing SQLite development and testing files are not imported, mounted, or modified. The existing application factory and Alembic migrations remain authoritative.

### Environment setup

Keep the existing `.env` intact. Create a separate private Compose environment file outside the repository, for example `~/.gti-compose.env`, with permissions 600. Use the variable names in `.env.example`. Set `POSTGRES_DB=gti_performance`, `POSTGRES_USER=gti_app`, a generated URL-safe password for `POSTGRES_PASSWORD`, and `DATABASE_URL=postgresql+psycopg://gti_app:<password>@db:5432/gti_performance` with the matching password (URL-encode reserved characters). Generate independent long random values for `SECRET_KEY`, `JWT_SECRET`, and `JWT_SECRET_KEY`. Set `PORT=8000`, `HOST_PORT=8000` and `JWT_ACCESS_TOKEN_EXPIRES_SECONDS=3600`. Never commit or print the private file. Ensure exported shell variables do not override these values. Use the same environment file for all commands below.

### Start and migrate

```sh
docker compose --env-file ~/.gti-compose.env up -d --build --wait
docker compose --env-file ~/.gti-compose.env exec -T web flask --app gti_performance:create_app db upgrade
docker compose --env-file ~/.gti-compose.env ps
docker compose --env-file ~/.gti-compose.env logs db web
curl -fsS http://127.0.0.1:8000/health
```

PostgreSQL is reachable internally at `db:5432`; only the web port is published on loopback. Do not exercise database-backed routes until migrations succeed. Inspect service logs for readiness, and wait for `/health` to return HTTP 200 before running HTTP checks.

### HTTP and persistence verification

Against the published web port, register a synthetic user with `POST /users`, log in with `POST /users/login`, and use the returned bearer token to create a build with `POST /performance-builds` and retrieve it with `GET /performance-builds/<id>`. Use the existing payload fields and contracts; expect 201, 200, 201 and 200 respectively. Run the existing CRUD/security regression checks as well. Record the surviving resource ID and retain the token privately. Remove and recreate the stack without deleting its volume:

```sh
docker compose --env-file ~/.gti-compose.env down
docker compose --env-file ~/.gti-compose.env up -d --wait
docker compose --env-file ~/.gti-compose.env exec -T web flask --app gti_performance:create_app db upgrade
```

Wait for `/health`, then retrieve the same resource using the original token (or log in again if expired); confirm the same data and owner. The named `postgres_data` volume persists independently of containers. For normal shutdown use `docker compose --env-file ~/.gti-compose.env down`. Do not use `down -v` unless intentionally deleting that project's database. No hosted deployment is included.

## Hosted release readiness

The Docker image runs existing Alembic migrations before Gunicorn starts; a migration failure prevents startup. Use a single web instance for this release. Set APP_CONFIG to production and supply SECRET_KEY, JWT_SECRET, JWT_SECRET_KEY, DATABASE_URL and PORT externally. JWT_ACCESS_TOKEN_EXPIRES_SECONDS is optional. The host supplies PORT; APP_PORT is not used by the Docker entry command. The local Compose database variables and TEST_DATABASE_URI are not required by the hosted web service. For managed PostgreSQL use the provider hostname, the postgresql+psycopg scheme and TLS settings supplied by the provider. Configure /health as the host health-check path. Never commit credentials. The release tag is applied only after deployment verification and release approval.
