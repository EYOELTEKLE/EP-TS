# questions.md

## 1. Product Matching & Filtering
**Question:** The prompt specifies quick matching by pinyin/internal code but does not define if it requires fuzzy searching or exact prefix matching.
**Assumption:** A prefix match on a pre-computed column is sufficient for quick retrieval without the overhead of full-text search.
**Solution:** Added a generated/managed pinyin column during product creation/updates and applied a B-Tree index for fast prefix querying.

## 2. Split Payment Lifecycle
**Question:** It is unclear how to handle partially completed split payments if the user abandons the checkout or the 30-minute order timeout is reached.
**Assumption:** Partial payments must be rolled back (e.g., voided in accounting) and the order cancelled when the 30-minute timeout is triggered.
**Solution:** A background task (scheduler) tracks pending orders with partial payments and marks them and the order as 'voided' after 30 minutes, recording this in the audit log.

## 3. Refund Idempotency
**Question:** Idempotency is required for the same refund request, but the mechanism is not specified.
**Assumption:** The client must provide a unique idempotency key (UUID) for each refund attempt, or the hash of the origin order and refund line items act as the key.
**Solution:** Enforced a unique constraint on an `idempotency_key` column in the After-Sales Order table, blocking duplicate processing of the same request.

## 4. Notification Frequency Control
**Question:** Frequency limits are set to once per 10 minutes per event/object, but how are intermediate triggers handled during the cooldown period?
**Assumption:** Intermediate triggers for the same event and object are discarded (debounced) rather than queued for later.
**Solution:** Checked the timestamp of the last dispatched notification for the given event type and object ID; if within 10 minutes, ignored the new trigger.

## 5. PostgreSQL Offline Deployment
**Question:** The requirement specifies single-machine Docker offline operation, but how is database state preserved across restarts?
**Assumption:** Data must survive container redeployments via Docker volumes.
**Solution:** Defined persistent Docker volumes for the PostgreSQL `/var/lib/postgresql/data` directory in the containerized deployment configuration.

## 6. File Fingerprinting
**Question:** File fingerprints are required for integrity verification, but the algorithm and timing of verification are unspecified.
**Assumption:** SHA-256 hashes generated at upload time provide sufficient integrity, verified upon subsequent downloads or audit checks.
**Solution:** Extracted SHA-256 hashes of incoming file streams and stored them in the Attachment model before saving to the local filesystem.

## 7. Field-Level Encryption Implementation
**Question:** Sensitive fields require field-level encryption, but the key management model is absent.
**Assumption:** Application-level encryption using AES-256-GCM with keys injected via environment variables strikes the right balance for an offline single-machine deployment.
**Solution:** Used SQLAlchemy custom types mapped to an encryption utility class to transparently encrypt on write and decrypt on read.

## 8. Immutability of Audit Logs
**Question:** Critical operations are written to an immutable audit table. How is immutability enforced at the database level?
**Assumption:** Application-level restrictions are insufficient; database-level protections are needed to prevent accidental or malicious alterations.
**Solution:** Created PostgreSQL triggers on the audit log table that raise an exception on `UPDATE` or `DELETE` attempts.

## 9. Feature Value Hot/Cold Architecture
**Question:** TTL-based hot/cold layers are required for feature values within a single PostgreSQL database.
**Assumption:** Partitioning by date/time allows efficient dropping or archiving of older data without heavyweight schema migrations.
**Solution:** Built table partitions for feature values, transitioning older partitions to a "cold" schema that is queried less frequently.

## 10. Order Auto-Void Consistency
**Question:** How are orders reliably voided if not settled within 30 minutes, particularly if the application is restarted during that window?
**Assumption:** DB-driven tracking with a periodic scheduler ensures consistency. If the system goes down, the scheduler processes overdue expirations immediately upon restart.
**Solution:** Used a localized scheduler to run a periodic job picking up orders where `created_at < NOW() - 30 minutes` and `status = pending`. On application startup, a catch-up execution is automatically triggered.

## 11. Promotion Calculation Determinism
**Question:** How is the order of execution determined when applying multiple promotion rules, especially when conflicts arise?
**Assumption:** Promotions are grouped by mutually exclusive sets and ordered strictly by an administrative priority field, applying the rule yielding the best customer price if conflicts still occur.
**Solution:** Implemented a Promotion Engine dependency that retrieves active rules, sorts by Priority DESC, tests for mutual exclusivity, and applies discounting cumulatively in a deterministic pipeline.

## 12. RBAC & Permission Enforcement
**Question:** How are permissions mapped from the resource domain down to API endpoints?
**Assumption:** A hierarchical Role-Based Access Control (RBAC) model is used where users map to roles, and roles map to permissions. API endpoints require specific permission scopes.
**Solution:** Injected FastAPI dependencies (`Depends(verify_permission)`) on protected routes that decode the session context, cross-reference the user's role, and validate against the runtime role definitions.

## 13. Refund Amount Constraints
**Question:** How is the constraint enforced that a refund amount cannot exceed the original order amount during partial refund scenarios?
**Assumption:** The sum of all successful after-sales refunds linked to a single order line must be continuously tracked against the original price.
**Solution:** Added a `refunded_amount` tracking cumulative total on the `Order Line` model. Updates are wrapped in SQLAlchemy transactions ensuring `refund_request.amount + current_refunded <= original_amount`.

## 14. Transaction Management
**Question:** What transaction isolation level is necessary to manage concurrent inventory or order updates?
**Assumption:** Given offline retail capabilities and potential checkout race conditions, REPEATABLE READ or SERIALIZABLE is necessary for critical path operations like payments to avoid lost updates.
**Solution:** Configured SQLAlchemy session maker to enforce `REPEATABLE READ` isolation for checkout and after-sales paths, wrapping these entirely within context-managed transactions that auto-rollback on failure.

## 15. Feature Computation Model
**Question:** How are sliding window statistics and frequency calculations computed efficiently for offline processing?
**Assumption:** Real-time calculation over massive rows is too slow, so offline aggregation jobs continuously fold raw events into pre-aggregated time buckets.
**Solution:** Implemented background aggregation jobs that convert raw audit/transaction logs into 5-minute bucketing statistics, which the sliding window query then sums up over the requested time frame.
