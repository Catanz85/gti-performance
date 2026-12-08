# GTI Performance - Engineering Evidence

## Application Foundation

The project was initialized from an empty directory.

Python version: 3.13.5

Dependency verification:
No broken requirements found.

The application factory successfully created both
development and testing application instances.

Development:
- Debug: True
- Testing: False
- Database: sqlite:///gti_performance.db

Testing:
- Debug: False
- Testing: True
- Database: sqlite:///gti_performance_testing.db

Both configurations loaded the application secret.

Registered extensions:
- SQLAlchemy
- Flask-Migrate

Registered blueprint:
- performance

Registered model table:
- performance_builds

Registered application endpoint:
- GET /build-summary

Invalid configuration verification:
PASS: Unknown configuration: invalid

Missing secret verification:
PASS: Missing environment variable: SECRET_KEY

## Migration Evidence

Migration initialization:

    python -m flask --app run db init

Migration generation:

    python -m flask --app run db migrate -m "Create MK3 VR6 performance builds table"

Generated migration file:

    migrations/versions/db94bf7635a5_create_mk3_vr6_performance_builds_table.py

Migration application:

    python -m flask --app run db upgrade

Verified current revision:

    db94bf7635a5 (head)

Verified expected revision:

    db94bf7635a5 (head)

Schema drift result:

    No new upgrade operations detected.

## Persistence Evidence

PASS: Performance build stored successfully

Stored record:
- ID: 1
- Build: Project MK3 VR6
- Model year: 1996
- Engine code: AAA
- Displacement: 2.8
- Aspiration: Naturally aspirated
- Horsepower: 172
- Torque: 173
- Total stored builds: 1

PASS: Database persistence verified

## Runtime Evidence

Application startup command:

    python run.py

Endpoint verification:

    curl -s -i http://127.0.0.1:5060/build-summary

Observed response:

    HTTP/1.1 200 OK
    Content-Type: application/json

    {
      "application": "GTI Performance",
      "build_count": 1,
      "configuration": "development",
      "database": "connected",
      "platform": "MK3 GTI VR6",
      "status": "operational"
    }

Observed request timing:

    HTTP status: 200
    Response time: 0.002350 seconds

## Hard-Coded Value Audit

| Value | Current behavior | Decision |
|---|---|---|
| Application name | Fixed response metadata | Retain as application identity |
| MK3 GTI VR6 platform | Fixed project domain | Retain for current scope |
| Default development configuration | Factory fallback | Retain for local development |
| Default port 5060 | Environment-overridable fallback | Retain configurable default |
| Host 127.0.0.1 | Fixed local bind address | Retain for local safety; configurable for deployment |
| Blueprint and route names | Fixed API contract | Retain |
| Database table name | Fixed schema identifier | Retain |
| Column length limits | Model definitions | Retain as schema design decisions |
| Positive-value constraints | Model integrity rules | Retain |
| HTTP status codes | Fixed protocol behavior | Retain |
| Reference vehicle specifications | Local seed data | Future user inputs if CRUD is introduced |
| Database URIs | Environment variables | Already externalized |
| Application secret | Environment variable | Already externalized |
| Debug behavior | Configuration classes | Already configuration-controlled |

## Security Evidence

- Real .env file ignored by Git.
- Local secret randomly generated.
- No secret values included in endpoint responses.
- Environment variable names documented.
- Missing secret causes explicit configuration failure.
- Local database files excluded from version control.
- Debug behavior controlled through configuration.

## Git Milestones

- 2a1f20d: Initialize GTI Performance application with factory, configuration and build model
- 7d2a7d5: Create and verify initial VR6 performance build database migration

The second milestone required removing trailing whitespace
from the generated migration header before Git validation
and commit could succeed.

## Scope Compliance

One Flask application.
One application factory.
One SQLAlchemy model.
One application blueprint.
One custom endpoint.
Separate development and testing configurations.
Migration-managed database schema.

No out-of-scope architecture or advanced features were added.


## Inspected Database Schema

```text
id | INTEGER | Nullable: False
build_name | VARCHAR(100) | Nullable: False
model_year | INTEGER | Nullable: False
engine_code | VARCHAR(10) | Nullable: False
displacement_liters | FLOAT | Nullable: False
aspiration | VARCHAR(30) | Nullable: False
horsepower | INTEGER | Nullable: False
torque_lb_ft | INTEGER | Nullable: False
created_at | DATETIME | Nullable: False
Primary key: {'constrained_columns': ['id'], 'name': None}
ck_build_name_not_empty | length(trim(build_name)) > 0
ck_positive_displacement | displacement_liters > 0
ck_positive_horsepower | horsepower > 0
ck_positive_torque | torque_lb_ft > 0
```

## Engineering Evidence Interpretation

Recorded verification results describe the application state at the
time each check was executed. Historical results should not be treated
as proof that subsequent changes remain correct without re-verification.

Observed results, expected behavior, and implementation limitations
should be distinguished so that readers can accurately evaluate the
strength and scope of the evidence.

## Engineering Milestone Recording

Each engineering milestone should identify the completed objective,
the verification performed, the observed outcome, and any remaining
limitations.

A milestone should be recorded as verified only after its applicable
acceptance checks have been executed successfully. Unverified or
partially completed work should be identified explicitly.
