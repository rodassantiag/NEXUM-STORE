# Entrega 3 Scope Declaration

This file declares exactly what is implemented, what is excluded, and why. Ambiguity counts as omission in the evaluation guide, so this document is intentionally explicit.

## Implemented TRD requirements

| TRD / Design Doc area | Status | Evidence |
| --- | --- | --- |
| Backend REST API | Implemented | `src/electronics_sales/main.py`, `src/electronics_sales/api/routes.py` |
| Authentication | Implemented | Login endpoint and signed bearer tokens in `security.py` |
| Authorization by role | Implemented | `require_roles(...)` dependencies protect sales, appointment, and report routes |
| Inventory and catalog | Implemented | Product listing and inventory repository state |
| Sales and stock update | Implemented | `SalesService.create_sale` validates stock and decrements atomically; English and TRD-style Spanish route aliases are exposed |
| No overselling | Implemented | Lock-backed transaction boundary and tests for insufficient stock/concurrency |
| Technical appointments | Implemented | Customer/seller/admin/technician scheduling endpoint validates technician availability, binds customer requests to the authenticated account, and rejects past slots |
| Notifications | Implemented | In-process notification outbox for sale and appointment confirmations |
| Reports / dashboard data | Implemented | Admin reports endpoint with sales, stock, appointments, and notification metrics |
| Observability | Implemented | JSON request logging middleware and health endpoint |
| Testing | Implemented | Unit and API integration tests under `tests/` |
| CI as code | Implemented | `.github/workflows/ci.yml` |
| Security basics | Implemented | No committed secrets, env-based signing key, role checks, CI secret scan |

## Excluded or deferred requirements

| Requirement | Decision | Justification |
| --- | --- | --- |
| Native mobile apps | Excluded | The TRD excludes native iOS/Android for version 1. |
| External e-commerce integrations | Excluded | The TRD excludes Mercado Libre/Amazon style integrations. |
| Payment gateways | Excluded | The TRD excludes online payment gateways for version 1. |
| Electronic invoicing integration | Excluded | Out of scope in the TRD. |
| Multi-store operation | Excluded | The TRD states single-store scope. |
| Live chat/video support | Excluded | Explicitly outside TRD scope. |
| Production PostgreSQL adapter | Deferred | Repository boundaries are PostgreSQL-ready, but Entrega 3 focuses on code, tests, and CI. Deterministic tests use an in-memory adapter. |
| Full SPA frontend | Deferred | The backend exposes a SPA-ready REST contract; UI implementation is intentionally outside this code delivery slice. |
| Real email/SMS provider | Deferred | The outbox proves behavior without committing credentials or relying on external services. |
| Performance test suite | Documented omission | The current MVP has no production load profile. Performance testing should be added once traffic assumptions and deployment resources are defined. |

## Test strategy alignment

- Unit tests cover business behavior: stock validation, stock decrement, notification outbox, appointment conflict detection, and authorization utilities.
- API integration tests cover login, protected routes, sales flow, appointments, reports, and forbidden access.
- CI enforces linting, automated tests, minimum coverage, and a basic secret scan.

## Design Doc deviations

- Persistence uses an in-memory repository for Entrega 3 instead of PostgreSQL. The deviation is documented and isolated behind repository classes.
- The frontend is represented by REST contracts and OpenAPI documentation, not a built SPA. This keeps the delivery focused on testable backend behavior and CI quality gates.
