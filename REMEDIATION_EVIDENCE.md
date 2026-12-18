# GTI Performance v1.0.1 Remediation Evidence

## Qualification Date

December 18, 2026

## Assessment Findings

The instructor identified insufficient evidence for
Docker Compose startup and authenticated record ownership.

The repository audit established that the completed v1.0
application was on unit-4/host-deployment while the default
main branch remained at the earlier Unit 1 milestone.

## Remediation

- Reconciled outdated README documentation.
- Added reproducible Docker Compose environment generation.
- Strengthened Git exclusions for local environment files.
- Added a standalone HTTP acceptance verifier.
- Preserved the existing application and migration source.

## Live Qualification Results

Environment: Docker Compose, PostgreSQL 16, Gunicorn.

Database migration: ad0d6664969c (head).

| Verification | Result |
|---|---|
| Docker image build | PASS |
| PostgreSQL container health | PASS |
| Application startup | PASS |
| Health endpoint | HTTP 200 |
| User A registration | HTTP 201 |
| User B registration | HTTP 201 |
| User A login | HTTP 200 |
| User B login | HTTP 200 |
| Authenticated record creation | HTTP 201 |
| Owner record retrieval | HTTP 200 |
| Cross-user record retrieval | HTTP 404 |
| Cross-user JSON error contract | PASS |
| Ownership-scoped collection | PASS |
| Unauthenticated record creation | HTTP 401 |
| Unauthenticated record retrieval | HTTP 401 |
| Client-supplied ownership rejection | HTTP 400 |
| Stored record integrity | PASS |

## Acceptance Summary

35 out of 35 automated assertion checks passed against
the running PostgreSQL-backed application.

The verifier is available at scripts/verify_acceptance.py.

The qualification covers the targeted assessment
requirements and related authorization behavior.
It is not a replacement for a complete application
regression test suite.

## Independent Clean-Clone Qualification

Qualified commit:
482953666d8d48cc39b2842298daba256b3418e8

- Independent Git clone: PASS
- Newly generated environment credentials: PASS
- Docker Compose configuration: PASS
- Uncached Docker dependency installation: PASS
- Documented startup command: PASS
- Fresh PostgreSQL database: PASS
- Alembic migration head: PASS
- Live HTTP acceptance: 35/35
- Clean source verification: PASS

Combined results: 70 successful assertion executions
across two isolated PostgreSQL-backed environments.

The clean-clone qualification was performed against
the committed local remediation branch.
