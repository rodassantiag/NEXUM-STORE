# Electronics Sales and Technical Support System

API-first implementation for the TRD requirement: an integrated system for electronics inventory, sales, technical appointments, role-based access, notifications, reports, and CI-backed quality gates.

## Implemented scope

This repository implements the core backend promised for Entrega 3:

- Modular REST API with FastAPI.
- Role-based authentication using signed bearer tokens.
- Inventory catalog with stock visibility and server-side stock changes.
- Sales workflow with atomic stock validation and rollback-style failure behavior.
- Technical appointment scheduling with technician conflict detection.
- Notification outbox for confirmation events.
- Administrative reports for sales, inventory, appointments, and notification failures.
- Structured logging middleware and health endpoint.
- Behavior-focused unit and API integration tests.
- CI pipeline for linting, tests, coverage threshold, and a secret scan.

See [SCOPE.md](SCOPE.md) for the full traceability matrix and explicit exclusions.

## Architecture

The implementation follows the Design Doc direction: SPA-ready frontend boundary, REST backend, domain services, repositories, and persistence-ready models.

```text
Client / SPA
   -> FastAPI routers
      -> domain services
         -> repository ports/adapters
            -> in-memory store for Entrega 3, PostgreSQL-ready boundary for production
```

The in-memory adapter is intentional for the academic delivery: it keeps tests deterministic while preserving the repository boundary needed to replace it with PostgreSQL.

## Quick start

```bash
python -m venv .venv
. .venv/Scripts/activate  # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
uvicorn electronics_sales.main:create_app --factory --reload
```

Open the API docs at `http://127.0.0.1:8000/docs`.

## Test and quality commands

```bash
ruff check .
pytest
```

CI runs the same checks on every push and pull request. Coverage must stay at or above 85%.

## Demo users

The demo store seeds three users:

| Email | Password | Role |
| --- | --- | --- |
| `admin@example.com` | `admin-pass` | `admin` |
| `seller@example.com` | `seller-pass` | `seller` |
| `tech@example.com` | `tech-pass` | `technician` |
| `customer@example.com` | `customer-pass` | `customer` |

## Defense notes

- Stock consistency is enforced in the sales service, not the client. The UI can never be trusted with inventory truth.
- Appointment conflicts are rejected server-side for the same technician and time window.
- Customer appointment requests are bound to the authenticated customer account; the backend does not trust client-supplied ownership.
- Appointment dates must be in the future.
- Notifications are persisted in an outbox so operational actions do not disappear when an external email provider fails.
- Secrets are read from environment variables. If `APP_SIGNING_SECRET` is missing, local development uses an ephemeral per-process key instead of a committed fixed secret. CI scans for common leaked-secret patterns.
