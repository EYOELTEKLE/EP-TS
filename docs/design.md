# design.md

## 1. System Overview

The Offline Retail Checkout and Entrepreneurship Project Incubation Operation Middle Platform API is a unified backend service providing resource domain capabilities designed to run in a localized, single-machine offline setting via Docker.

Primary roles:
* Cashier
* Store Manager
* Project Applicant
* Reviewer
* Operation Administrator

Core capabilities:
* Product and POS Retrieval (fast matching via pinyin/barcode)
* Order Domain (complex discount schemas, split payments, receipt templating)
* After-Sales Domain (returns, reverse settlement, limit validation)
* Project Lifecycle Incubation (submissions, reviews, diff-resubmissions)
* Notification Center (event triggers, debounce, read receipts)
* Operation Analysis (sliding window statistics, hot/cold data)

The application leverages FastAPI for hosting resource-level interfaces with robust domain boundaries, SQLAlchemy for handling stringent transaction consistencies, and PostgreSQL for local storage persistence resilient to offline constraints.

---

## 2. Design Goals

* Zero-dependency operation in offline, single-machine dockerized environments.
* High availability and ACID consistency for critical financial and inventory paths.
* Deterministic promotion/discount calculations prioritizing atomic accuracy.
* Strict security modeling including field-level database encryption, hashing, and immutability.
* Hot/cold data management protecting system performance over long periods without archiving servers.
* Flexible API structure to manage both low-latency retail workflows and lifecycle-driven incubation workflows.

---

## 3. High-Level Architecture

The system follows a domain-driven architectural layering:

```text
FastAPI Endpoints / Auth & RBAC Dependencies
        ↓
Domain Services / Business Processors
        ↓
SQLAlchemy Repository / Unit of Work
        ↓
PostgreSQL Engine
```

Supporting runtime layers:
* Localized Event/Notification Dispatcher
* Offline Scheduler (Auto-void sweeps)
* Crypto/Encryption Utility Layer
* Analytics / Feature Aggregator
* Rollout / Rollback Feature Controller

### Architecture principle
The API boundary only manages transport, validation, and permissions. All workflow and consistency rules live in the service/repository layers. Critical financial writes strictly operate in REPEATABLE READ / SERIALIZABLE bounds.

---

## 4. Repository Abstraction

To govern offline transaction consistency, the system introduces a repository with a Unit of Work (UoW) abstraction layer.

Each domain module defines:
* A SQLAlchemy-backed repository handling raw object retrieval and saving.
* Explicit session injection to allow multiple repository calls to fall under the same rollback bounds.

Current flow:
FastAPI Route → Depends(UoW Session) → Domain Service → Domain Repository → PostgreSQL Transaction

This ensures:
* Complex cross-domain modifications (e.g., Returns decrementing revenue, updating order flags, logging to audit) succeed or fail atomically.

---

## 5. API Architecture

### 5.1 Framework
* FastAPI
* Uvicorn / Gunicorn
* Python 3
* OpenAPI / Swagger Documentation

### 5.2 API Domains
* `/v1/auth`
* `/v1/pos`
* `/v1/orders`
* `/v1/payments`
* `/v1/after-sales`
* `/v1/projects`
* `/v1/notifications`
* `/v1/features`
* `/v1/admin`

### 5.3 Request Lifecycle
Routes evaluate JWT authentication or local session headers, invoke the corresponding domain service, construct atomic responses, and systematically insert access/event logs.

---

## 6. Application Services Layer

Business logic is strictly isolated in backend domain services.

### 6.1 AuthService
Responsibilities:
* Strong password hashing (Argon2id).
* Failed-attempt 15-minute lockout logic.
* Role-based token generation and verification.

### 6.2 PosService
Responsibilities:
* Fetch product listings efficiently.
* Perform fast B-Tree indexed pinyin/barcode/internal-code prefix queries.

### 6.3 OrderService & PromotionEngine
Responsibilities:
* Draft order creation and cart processing.
* Apply cascading promo rules (spend-and-save, tiered pricing, limits).

* Enforce 30-minute expiration rules.

### 6.4 PaymentService
Responsibilities:
* Register offline accounting records.
* Maintain split-payment progressive states.
* Finalize transaction state updates upon payment completion.

### 6.5 AfterSalesService
Responsibilities:
* Validate return limits (within 7 days).
* Bound refund amounts mathematically to original sums.
* Enforce idempotency using dedicated tracking to prevent double-refunds.

### 6.6 ProjectService
Responsibilities:
* Create, edit, and deactivate incubation projects.
* Process state machine reviews (submitted -> approved/rejected).
* Safely increment versions and manage submission histories.

### 6.7 NotificationService
Responsibilities:
* Evaluate business process subscriptions (e.g., contract expirations).
* Throttle dispatches identically capped to 1 per 10 minutes.


### 6.8 Feature & Config Service
Responsibilities:
* Generate hot/cold partitioned tracking for metrics (activity/disputes).


---

## 7. Data Persistence Design

### 7.1 Primary Storage
Standard PostgreSQL deployment wrapped in Docker volumes for local persistence.

### 7.2 Database Entities/Schemas
Planned tables:
* users
* products
* orders
* order_lines
* promotion_rules
* payment_records
* after_sales_orders
* projects
* project_versions
* attachments
* notifications
* feature_definitions
* feature_values
* operation_configs
* audit_logs

### 7.3 Immutability Principle
The `audit_logs` table utilizes PostgreSQL triggers natively raising exceptions if an `UPDATE` or `DELETE` is attempted, locking critical operational traces structurally.

---

## 8. Domain Model Overview

### 8.1 User
* id, username, password_hash
* role, failed_login_count, lockout_until, created_at

### 8.2 Order & OrderLine
* id, cashier_id, status, subtotal, discount, total
* refunded_amount, created_at, hold_expires_at

### 8.3 PromotionRule
* id, type, criteria_json, payout_json, priority, mutually_exclusive

### 8.4 AfterSalesOrder
* id, origin_order_id, idempotency_key, refund_amount, status, created_at

### 8.5 Project & ProjectVersion
* id, applicant_id, status
* version, payload_json, submitted_at

### 8.6 Attachment
* id, relation_type, relation_id
* filename, mime_type, size_bytes, sha256_fingerprint, created_at

### 8.7 FeatureValue (Hot/Cold)
* id, definition_id, metric, computed_value, ttl_expires_at

---

## 9. Authentication and Security Design

### 9.1 Authentication Model
* Offline hashed password validation.
* Unique constraint guarantees regarding usernames.

### 9.2 Encryption and Decryption Scope
* ID numbers, contact information, and select configurations are protected by AES-256-GCM.
* Implemented as a SQLAlchemy Type Decorator to perform transparent encryption between Python logic and SQL queries.

### 9.3 Lockout Handling
* 5 sequential failures flag a temporary lock mapped against local timestamp thresholds.

### 9.4 Role Guardrails
* JWTs (or equivalent payload context) carry definitive roles mapped across dependency checks.

---

## 10. Core Workflows and Integrations

### 10.1 Auto-Void Synchronization
Orders lacking final settlement past 30 minutes are reaped continuously via a localized task runner identifying `created_at` thresholds.

### 10.2 Conflict Detection (Promotions/Payments)
Orders are locked during modifications via database isolation to avert race conditions where split payments or returns overwrite sequential modifications.

### 10.3 Hot & Cold Feature Storage
Since metrics expand quickly online/offline, Time-based partition schemas transition feature value rows into offline/cold views as TTLS expire.

---

## 11. Immutability and Audit Logging

Every critical mutation inserts a row into `audit_logs` capturing:
* Initiator ID / Route
* Target Resource ID
* Action Definition (Return, Config Rollout, Shift Re-balance)
* Timestamp

---

## 12. File Storage Constraints
* Accepted types: PDF, JPG, PNG only.
* 20MB upper constraint enforced logically and functionally within the HTTP ingestion layer.
* Cryptographic signature checks (SHA-256 fingerprints) guarantee data-on-disk hasn't shifted organically over time.

---

