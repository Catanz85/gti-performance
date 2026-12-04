# GTI Performance

## Project Overview

GTI Performance is a standalone Flask application focused
on managing MK3 Volkswagen GTI VR6 performance build data.

The initial reference vehicle is a 1996 MK3 GTI with a
2.8-liter 12-valve AAA VR6 engine.

This project demonstrates greenfield application development,
configuration management, SQLAlchemy modeling, database
migrations, blueprint registration, and runtime verification.

## Technology Stack

- Python 3.13.5
- Flask
- Flask-SQLAlchemy
- Flask-Migrate
- Alembic
- SQLite
- python-dotenv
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

From the project directory:

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt

## Environment Configuration

Create a local environment file:

    cp .env.example .env

Replace the example secret with a randomly generated value.

The environment variables are:

- APP_CONFIG
- SECRET_KEY
- DEV_DATABASE_URI
- TEST_DATABASE_URI
- APP_PORT

The real .env file is ignored by Git.
No real secret values are committed.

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

Development:

- Debug enabled
- Testing disabled
- Development SQLite database

Testing:

- Debug disabled
- Testing enabled
- Separate testing SQLite database

Select development configuration:

    export APP_CONFIG=development

Select testing configuration:

    export APP_CONFIG=testing

The testing configuration is verified through factory creation.
Its database must be migrated separately before database-backed
operations can be performed.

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

The initial migration was generated using:

    python -m flask --app run db init
    python -m flask --app run db migrate -m "Create MK3 VR6 performance builds table"

For a fresh checkout, use the existing committed migration:

    python -m flask --app run db upgrade

Inspect migration state:

    python -m flask --app run db current
    python -m flask --app run db heads
    python -m flask --app run db history
    python -m flask --app run db check

Initial migration revision:

    db94bf7635a5

Database tables are created through migrations rather than
manual table creation or db.create_all().

## Application Startup

    export APP_CONFIG=development
    python run.py

Default local address:

    http://127.0.0.1:5060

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

This is intentionally a small development application.

The project does not implement:

- Authentication or JWTs
- Multiple services
- Gateway architecture
- Relationships or foreign keys
- Advanced CRUD workflows
- Async processing
- Caching or rate limiting
- External API integrations
- Automated test suites
- Production deployment infrastructure

SQLite does not enforce VARCHAR length limits solely
through the declared column type. Additional input validation
would be appropriate if write endpoints were introduced.

These larger features are outside the current lesson scope.
