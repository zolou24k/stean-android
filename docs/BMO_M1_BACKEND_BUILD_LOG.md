# BMO M1 Backend Build Log

Date: 2026-12-29
Branch: bmo-command-center-foundation

## Implemented in this source milestone

- Added isolated `agency-backend/` Python FastAPI service.
- Added SQLAlchemy relational models for prospects, agency jobs, and audit events.
- Added authenticated API routes for prospect creation/listing and job queue/listing.
- Added basic normalized-name duplicate prevention.
- Added idempotency-key handling for queued jobs.
- Added constrained job-type validation and missing-prospect checks.
- Added environment-based API bearer token; no secret is bundled in Android source.
- Added local SQLite default and PostgreSQL URL configuration path.
- Added mock/in-memory API tests and setup/limitations documentation.

## Not implemented

No live business search, independent-source verification engine, AI qualification, website generation, browser test runner, public demo hosting, email sending, background worker, production database migration, production identity provider, or Android backend connection.

## Verification status

Source and test suite added. CI test execution and local dependency installation have not yet been confirmed. Do not mark tests passed until an actual test run is reported.
