# Example: Specification -> Test Case Suite

> Keep default ISO headings, card field labels (`Traceability`, `Technique`, `Priority`, `Preconditions`, `Steps` / `Inputs`, `Expected Result`), and compact table column headers (`TC ID`, `Traceability`, `Technique`, `Priority`, `Preconditions`, `Steps` / `Inputs`, `Expected Result` / `Expected Results`) in English so automated validation passes; descriptive prose defaults to English and may match the user's prompt language unless company formatting rules dictate otherwise. The 4 representative cases below demonstrate format and atomicity — a full suite covers every boundary and equivalence partition in the specification.

## Input Specification Excerpt
> Endpoint `POST /api/v1/orders/{orderId}/promo` applies a promo code to an order in `DRAFT` status.
> Promo code length: 6–12 Latin letters and digits. Discount cannot exceed 50%. Only the order owner can apply a promo code.

## Extracted Requirements
- **REQ-01:** Applying a valid promo code (6–12 Latin letters/digits) to an order in `DRAFT` status reduces the order total by the discount amount (up to 50%).
- **REQ-02:** Only the order owner can apply a promo code.
- **REQ-03:** A promo code cannot be applied to an order that is not in `DRAFT` status.

## Open Questions
- **OQ-01:** Can an already applied promo code be replaced with another one, or should the API return a conflict error (e.g., `409 Conflict`)?
- **OQ-02:** Are promo codes case-sensitive (`SALE10` vs. `sale10`)?
- **OQ-03:** If a configured promo code discount exceeds 50%, should it be capped at 50% or rejected with an error?
- **OQ-04:** What exact HTTP status codes and JSON request/response schemas are expected on success and on validation/status errors (e.g., `400` vs. `422`, `409` vs. `422`)?
- **OQ-05:** Which HTTP status code should be returned when attempting to access another user's order: `403 Forbidden` or `404 Not Found` (to hide the existence of the resource)?

---

### TC-001: Successfully apply a valid promo code of minimum length (6 characters)
- **Traceability:** REQ-01
- **Technique:** Boundary Value Analysis (BVA) + Equivalence Partitioning (EP)
- **Priority:** High
- **Preconditions:** User A is authenticated; User A has order `#101` in `DRAFT` status with a total of `1000.00`; promo code `SALE10` (6 characters, 10% discount) is active.
- **Steps:**
  1. Send `POST /api/v1/orders/101/promo` with User A's token and a request body containing promo code `SALE10` (clarify body format per OQ-04).
- **Expected Result:** HTTP `200 OK` (clarify exact status and request/response schemas per OQ-04); the total of order `#101` in the response and on subsequent order retrieval is reduced by 10% (`900.00`), and promo code `SALE10` is linked to the order.

### TC-002: Reject a promo code shorter than minimum length (5 characters)
- **Traceability:** REQ-01
- **Technique:** Boundary Value Analysis (BVA - Negative)
- **Priority:** Medium
- **Preconditions:** User A is authenticated; User A has order `#101` in `DRAFT` status with a total of `1000.00`.
- **Steps:**
  1. Send `POST /api/v1/orders/101/promo` with User A's token and promo code `ABC12` (5 characters).
- **Expected Result:** HTTP `422 Unprocessable Content` (or `400 Bad Request` — clarify per OQ-04); the response body contains a promo code length validation error message; order `#101` total remains `1000.00`.

### TC-003: Attempt to apply a promo code to another user's order (IDOR / BOLA)
- **Traceability:** REQ-02
- **Technique:** OWASP API1:2023 (BOLA)
- **Priority:** High
- **Preconditions:** User B is authenticated; order `#101` belongs to User A and is in `DRAFT` status with a total of `1000.00`.
- **Steps:**
  1. Send `POST /api/v1/orders/101/promo` with User B's token and valid promo code `SALE10`.
- **Expected Result:** HTTP `403 Forbidden` (or `404 Not Found` under a resource-existence masking policy — clarify per OQ-05); the promo code is not applied to order `#101`, and the total remains `1000.00`.

### TC-004: Attempt to apply a promo code to an order in an invalid status (`PAID`)
- **Traceability:** REQ-03
- **Technique:** State Transition Testing (Invalid Transition)
- **Priority:** High
- **Preconditions:** User A is authenticated; User A's order `#102` is in `PAID` status with a total of `1000.00`.
- **Steps:**
  1. Send `POST /api/v1/orders/102/promo` with User A's token and valid promo code `SALE10`.
- **Expected Result:** HTTP `409 Conflict` (or `422 Unprocessable Content` — clarify per OQ-04); order `#102` status remains `PAID`, and the total is unchanged (`1000.00`).
