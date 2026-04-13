# Offline Retail Checkout and Platform API Contract

## Runtime Reality (Important)

- This system runs as a completely localized **FastAPI** web service inside a single-machine Docker configuration.
- It is backed by a native **PostgreSQL** database enforcing strict ACID compliance.
- Runtime persistence is direct I/O via SQLAlchemy ORM, entirely independent of cloud connectivity workloads.
- Background tasks (like the 30-minute auto-void sweeps) use local threading or a specialized worker local to the Docker network.

## Source of Truth Used

- System architecture and repositories defined in `docs/design.md`.
- Strategic boundaries, auto-voids, locks, and logic flow defined in `docs/questions.md`.

## Contract Conventions

- **IDs** are formatted as UUIDv4 strings to maintain uniqueness in standalone environments.
- **Timestamps** follow ISO-8601 formatting (e.g., `2026-04-13T10:00:00Z`).
- **Authorization** utilizes standard `Authorization: Bearer <Token>` headers natively verified by FastAPI Dependency Injection (`Depends()`).
- **Data Validation** boundaries use native Pydantic schema schemas routing HTTP REST statuses:
  - 200 / 201: Success definitions
  - 400: Business logic violation (e.g., refund exceeds limit)
  - 401: Unauthenticated
  - 403: Role forbidden
  - 404: Resource mapping not found
  - 409: Idempotency conflict / Resource lock

## Canonical DTO/Model Types

Shared contract types formulated via FastAPI Pydantic Models:

- **Identity**: `UserLogin`, `AuthToken`, `UserDetailResponse`
- **Retail & POS**: `ProductPrefixQuery`, `ProductMatchResponse`, `PromotionRuleSummary`
- **Orders**: `OrderDraft`, `OrderLineItem`, `OrderDiscountCalculation`, `OrderResponse`
- **Payments**: `SplitPaymentRequest`, `PaymentAcknowledgment`, `RefundSimulation`, `RefundIdempotencyRequest`
- **Projects**: `ProjectSubmissionPayload`, `ProjectVersionDiff`, `ApprovalStateResponse`
- **Notifications**: `NotificationPayload`
- **Admin**: `MetricSlidingWindow`, `AuditLogEntry`

## Explicit Operation Catalog (Endpoint Contracts)

The endpoints detailed here exist inside the FastAPI layer mapping to discrete Domain Services.

### Auth (`/v1/auth`)

Operations:
- `POST /register (input: UserRegistration) -> UserDetailResponse`
- `POST /login (input: UserLogin) -> TokenResponse`
  - Validates Argon2id hashes.
  - Returns 403 if 15-minute 5-attempt lockout is presently engaged.
- `POST /logout -> void`
- `GET /status -> AuthStatusResponse`
  - Visibility into current lockout state and session validity.

### Users & Roles (`/v1/users`)

Operations:
- `POST / -> UserDetailResponse`
  - Admin creation of system users (`cashier`, `manager`, `reviewer`, `admin`).
- `GET / -> List[UserDetailResponse]`
- `PATCH /{id}/role (input: RoleUpdateRequest) -> UserDetailResponse`
  - Enforces hierarchical RBAC permission changes.

### Promotion Rules (`/v1/promotions`)

Operations:
- `POST / -> PromotionRuleResponse`
- `GET / -> List[PromotionRuleResponse]`
- `PUT /{id} -> PromotionRuleResponse`
- `DELETE /{id} -> void`

### POS & Products (`/v1/pos`)

Operations:
- `GET /products/search?q={prefix_or_pinyin} -> List[ProductMatchResponse]`
  - Runs fast B-Tree indexing matches against the inventory state.
- `GET /products/{id} -> ProductMatchResponse`

### Orders & Checkout (`/v1/orders`)

Operations:
- `GET /orders?status=pending&date=... -> List[OrderResponse]`
  - Order listing and filtering.
- `POST /orders -> OrderResponse` (Creates a draft cart)
- `PATCH /orders/{id}/lines -> OrderResponse`
  - Recalculates `PromotionEngine` priority pipelines automatically (buy-and-get, spend-and-save).
- `GET /orders/{id} -> OrderResponse`
- `GET /orders/{id}/history -> OrderHistoryResponse`
  - Visibility into order state transitions and audit links.
- `POST /orders/{id}/void -> OrderResponse`
  - Explicit cancellation endpoint, identical to the background scheduler's automated 30-minute auto-void logic.

### Payments (`/v1/payments`)

Operations:
- `POST /orders/{id}/payments -> PaymentAcknowledgment`
  - Marks an offline accounting sum (cash, bank card, stored value).
  - Verifies under `REPEATABLE READ` bounds.
- `POST /orders/{id}/finalize -> OrderResponse`
  - Completes transaction shifting status to `settled`.

### After-Sales (`/v1/after-sales`)

Operations:
- `POST /refunds -> RefundResponse`
  - Requires `origin_order_id`, `idempotency_key` (UUID), `refund_lines`.
  - Blocks submissions past the 7th day.
  - Throws HTTP 400 if strictly calculated `$refunded > $original`.
- `GET /refunds/{id} -> RefundResponse`
- `POST /exchanges -> ExchangeResponse`
- `POST /reverse-settlements -> ReverseSettlementResponse`

### Project Incubation (`/v1/projects`)

Operations:
- `POST /projects -> ProjectResponse`
- `PUT /projects/{id} -> ProjectResponse`
  - Bumps version incrementally.
  - Automatically maintains version history constraints in PostgreSQL.
- `POST /projects/{id}/submit -> ProjectResponse`
- `PATCH /projects/{id}/status -> ProjectResponse`
  - Admin/Reviewer roles only. Approve, Reject, Deactivate functionality.

### Attachments (`/v1/attachments`)

Operations:
- `POST / -> AttachmentResponse`
  - Uploads physical file. Enforces PDF/JPG/PNG only, maximum 20MB constraints.
  - Automatically generates and saves SHA-256 file fingerprint for integrity.
- `GET /{id} -> FileStreamResponse`
  - Validates and returns the intact file payload.

### Notifications (`/v1/notifications`)

Operations:
- `POST /emit -> NotificationReceipt`
  - Event publishing across process and site queues.
- `POST /subscribe -> SubscriptionResponse`
  - Registers subscriptions to specific event streams (e.g., pending approvals).
- `GET /notifications?unread_only=true -> List[NotificationPayload]`
  - Emits in-site events bypassing those throttled under the 10-minute frequency control boundary.


### Features & Admin Operations (`/v1/features` & `/v1/admin`)

Operations:
- `POST /features/values -> FeatureValueResponse`
  - Write path pushing feature signals into the library computation grid.
- `GET /features/metrics?type={activity|dispute}&window=5m -> MetricSlidingWindow`
  - Queries hot/cold feature value partitions for fast sliding-window views.
- `GET /features/lineage -> FeatureLineageResponse`
  - Visual/Data dependency tracing for pre-aggregated values.

- `GET /admin/audit-logs -> List[AuditLogEntry]`
  - System trace lookup verifying the immutable operational data trail.
- `GET /admin/metrics/export -> CSVExportResponse`
  - Dumps operational conversion rates, volumes, etc., cleanly formatted.

## Persistence Contract Baseline (SQLAlchemy Layer)

Table mapping defined natively strictly via SQLAlchemy schema constructs mapping directly to Postgres constraints representations. 
Included special components:
- Application-level encryption injection mapping TypeDecorators to `users.sensitive_details` wrapping AES-256-GCM configurations locally before committing bytes to the database.
- Immutability maintained physically by PostgreSQL explicit exception triggers on `audit_logs`.
- Partition layouts established statically for `feature_values` based on sliding retention metrics.

## Integration Note

As a localized ecosystem isolated on a standalone Docker environment, API request lifecycle latency behaves practically instantly, averting common problems with external multi-tenant cloud APIs. All interactions route toward localhost/intranet networks, serving as the bedrock standard of truth for terminal deployments and administration endpoints.
