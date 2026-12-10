# REST API & Security Test Design Reference

Dense test-design reference unifying HTTP/1.1–3 semantics (RFC 9110, RFC 9111, RFC 9112, RFC 9113, RFC 9114, RFC 5789, RFC 6585) and OWASP API Security Top 10:2023 (API1–API10). On any rule conflict, HTTP protocol semantics override generic API guidelines.

## 1. HTTP Protocol Parsing, Framing & Smuggling Boundaries

| Element / Trigger | Normative Rules & Boundary / Smuggling Test Cases |
|---|---|
| **ABNF, Methods, Splitting & Header Names** | Valid tokens/lengths MUST succeed at >= longest server-generated value; malformed ABNF, control chars (`CRLF` response splitting), or lowercase method (`get`) -> `4xx` / `501` without crash. Header names are case-insensitive (`content-type` == `CONTENT-TYPE`). Proxies forward unrecognized headers unless listed in `Connection` (strip if listed); origins ignore unrecognized headers/trailers. |
| **Header Line, Value & Block Limits** | Exact max header size -> `2xx`; exceed max -> `431` / `4xx` (**MUST NOT** silently ignore due to request smuggling). Client drops/truncates oversized non-framing response headers without corrupting message framing. |
| **`Content-Length` (`1*DIGIT >= 0`)** | `0` valid on empty `POST`; large decimals MUST NOT overflow/lose precision. Negative, non-digit, length mismatch, `Content-Length` + `Transfer-Encoding` conflict (HTTP/1.1), or differing duplicates (`42, 43`) -> MUST reject `400`, close connection (HTTP/1.1; RFC 9112 §6.3), and never forward; identical duplicates (`42, 42`) -> `400` or normalize `42`. |
| **Prohibited `Content-Length` & Bodyless Methods** | `Content-Length` MUST be absent on `1xx`, `204`, and `CONNECT 2xx`. In HTTP/1.1, `Transfer-Encoding` MUST be absent on `1xx`, `204`, and `CONNECT 2xx` (RFC 9112 §6.1); HTTP/2–3 forbid `Transfer-Encoding` (plus `Connection`, `Upgrade`, `Keep-Alive`, `Proxy-Connection`, and non-`trailers` `TE`) in **all** messages (RFC 9113 §8.2.2, RFC 9114 §4.2 — treat as malformed). On `HEAD`/`304`, if `Content-Length` present, MUST match `GET 200` octet count. Known-size non-`TE` responses SHOULD include exact `Content-Length`. Body or `CL > 0` on `TRACE`/`CONNECT` -> MUST reject/close (`400`, zero smuggling); on `GET`/`HEAD`/`DELETE` -> reject/close (`400`) or ignore without altering request semantics (clarify expected behavior per spec; client SHOULD NOT send on `GET`/`HEAD`/`DELETE`, MUST NOT on `TRACE`/`CONNECT`). |
| **`Content-Type` & MIME Sniffing** | Case-insensitive `type/subtype` and `charset`. Missing `Content-Type` -> `application/octet-stream` fallback or user-disableable sniffing; duplicate `Content-Type` -> reject/handle consistently (no parser differential or privilege escalation). |
| **`multipart/*` & `Content-Encoding`** | `multipart/*` requires `boundary` and `CRLF`-only part breaks; HTTP framing (`CL`/chunking) defines length, not boundary. `Content-Encoding` is ordered (decode in reverse); `identity` SHOULD NOT appear; `CL` and `ETag` match compressed bytes; inherently compressed types not double-coded; unsupported coding -> `415` + `Accept-Encoding`. |
| **`Location`, `Retry-After`, `Allow`, `Server`** | `Location`: single `URI-reference` (comma is URI data; duplicate headers MUST fail safely, never comma-merge); relative resolved against target URI; `201` omits fragment, `3xx` inherits request fragment; coexists with `Content-Location`. `Retry-After`: `HTTP-date` or `delay-seconds >= 0` (`503`, `429`, `3xx`, temp `413`). `Allow`: mandatory on `405` (empty `Allow:` valid; proxy untouched). `Server`: omit patch versions, stack traces, subproducts. |
| **Non-Compliant Sender Override** | Recipient follows RFC semantics UNLESS explicitly configured to work around a known-buggy sender (e.g., ignoring `Accept-Encoding` for a broken `User-Agent`). |

---

## 2. HTTP Methods, Idempotency, Caching & Tunnels

### 2.1 Method Semantics Matrix

| Method | Safe | Idempotent | Request Body | Response Body | Cacheable | Success Codes | Key Rules & Constraints |
|---|---|---|---|---|---|---|---|
| `GET` | Yes | Yes | `SHOULD NOT` | Yes | Yes (`GET`/`HEAD`) | `200`, `206`, `304` | Supports `Range`; sensitive data `SHOULD NOT` appear in URI query |
| `HEAD` | Yes | Yes | `SHOULD NOT` | `MUST NOT` | Yes (updates `GET`) | `200`, `304` | Same headers as `GET` (`MAY` omit late-computed `Content-Length`/`Vary`) |
| `OPTIONS` | Yes | Yes | If `Content-Type` | Optional | No | `200`, `204` | `*` = server ping; URI = `Allow` + capabilities; `Max-Forwards` hop control |
| `TRACE` | Yes | Yes | `MUST NOT` | `message/http` | No | `200` | Echoes request at origin or `Max-Forwards: 0`; `SHOULD` strip `Authorization`/`Cookie` |
| `POST` | No | No | Yes | Optional | Fresh + `Content-Location`==URI (invalidates URI) | `200`, `201`, `202`, `204`, `303` | Cached response reusable for `GET`/`HEAD` only; NEVER `206`, `304`, `416` |
| `PUT` | No | Yes | Full (`Content-Range` -> `400` unless partial `PUT` explicitly supported) | Optional | No (invalidates URI) | `201` (new), `200`/`204` (upd) | `400` on unsupported `Content-Range` (RFC 9110 §14.5); `409`/`415` constraint mismatch; `3xx` if moved; ignore unrecognized headers |
| `PATCH` | No | No* | Partial diff | Optional | Fresh + `Content-Location`==URI (invalidates URI) | `200`, `201` (new), `202` (async), `204` | RFC 5789 §2 partial update; cached response reusable for `GET`/`HEAD` only; MUST be atomic (all-or-none); `409`/`412` conflict; `415`/`422` invalid patch (*idempotent only if designed so) |
| `DELETE` | No | Yes | `SHOULD NOT` | Optional | No (invalidates URI) | `200`, `202`, `204` | Removes URI-resource binding; storage reclamation optional |
| `CONNECT` | No | No | None in HTTP req (tunnel after `2xx`) | None on `2xx` | No | `2xx` (tunnel) | Target `host:port` mandatory (`400` invalid); `407` proxy auth; port allowlist |

### 2.2 Method, Idempotency, Caching & Tunnel Rules
- **Mandatory & Disallowed Methods:** `GET` and `HEAD` MUST be supported (never `501`); unknown/globally unimplemented methods -> `501` (heuristically cacheable); resource-disallowed methods -> `405` + `Allow` (proxy preserves `Allow`). Safe methods (`GET`/`HEAD`/`OPTIONS`/`TRACE`) carrying action params (`?do=delete`, `?action=update`) MUST NOT mutate state.
- **Retries & Idempotency:** Replay idempotent methods `N >= 2` after transport drop -> final state MUST equal single execution (even if status shifts `201->200/204` or `204->404`). On pre-response drop of `POST`/`CONNECT`, client `SHOULD NOT` auto-retry (unless explicit idempotency/revision guard) nor retry a failed auto-retry; proxy `MUST NOT` auto-retry.
- **`PUT` vs `POST` Semantics:** `PUT` returns `201` if absent, `200`/`204` if replaced (subsequent `GET` matches), `409`/`415` on schema/media conflict, and MUST omit `ETag`/`Last-Modified` if server transforms body before saving (must save verbatim + match new state); ignore unknown headers/trailers; update linked version resources consistently; if target dynamically chosen use `POST` (if `PUT` moved, return `3xx`). `POST` returns `201` + `Location`, or `303` + `Location` for equivalent existing resource.
- **Cache Invalidation & Isolation:** Non-error responses (`2xx`/`3xx`) to unsafe methods (`POST`/`PUT`/`PATCH`/`DELETE`) invalidate cached `GET`/`HEAD` for the target URI (and same-origin `Location`/`Content-Location` per RFC 9111 §4.4); `PUT`/`DELETE` responses are uncached. Origin MUST emit `Vary` with exact selecting headers (`Authorization` not required in `Vary`); mismatch forbids cache reuse without validation. Proxy `MUST NOT` generate `Vary: *`; origin `Vary: *` forces revalidation. Authenticated responses (`Authorization`) MUST NEVER leak to another user via shared cache.
- **`OPTIONS`, `CONNECT` & `TRACE`:** Proxy intercepts `OPTIONS` at `Max-Forwards: 0` (never synthesizes `Max-Forwards`). `CONNECT` rejects missing/non-numeric port (`400`) and restricted ports like `:25` (`403`/`400`), switches immediately on `2xx` without `CL`/`TE` (client ignores if present), and flushes pending peer data on close. `TRACE` reflects `Via` chain and excludes `Authorization`/`Cookie`.

---

## 3. Content Negotiation & Conditional Preconditions

### 3.1 Content Negotiation Algorithms (`Accept*`)
- **Algorithm 1 (`Accept` Media-Range Precedence):** Parse `media-range`, media params, and `q` (`0.000..1.000`, default `1.0`, valid in any param position). Match each candidate representation `R` using single highest-precedence tier (do NOT average/max lower tiers): (1) `type/subtype` + matching params -> (2) `type/subtype` -> (3) `type/*` -> (4) `*/*`. Drop `q=0`, pick highest `q`, or return `406` (with alternatives). *Test vector:* `Accept: text/*;q=0.3, text/plain;q=0.7, text/plain;format=flowed, text/plain;format=fixed;q=0.4, */*;q=0.5` yields `text/plain;format=flowed`=1.0, `text/plain`=0.7, `text/plain;format=fixed`=0.4, `text/html`=0.3, `image/jpeg`=0.5.
- **Algorithm 2 (`Accept-Encoding`):** (1) Absent -> any coding acceptable. (2) Uncoded (`identity`) -> acceptable unless `identity;q=0` or `*;q=0` (without specific non-zero `identity`). (3) Coding `C` -> acceptable if `C` `q>0`, or `*` `q>0` and `C` not `q=0`. (4) Pick highest non-zero `q`. (5) Empty header (`Accept-Encoding:`) -> `identity` only. (6) No match -> fallback to `identity` unless excluded. Unsupported request `Content-Encoding` -> `415` WITH `Accept-Encoding`; unsupported request `Content-Type` -> `415` WITHOUT `Accept-Encoding`.
- **`Accept-Language` & `Accept-Charset`:** Explicit `q` governs priority (equal `q` order unreliable); `*` matches unlisted charsets on deprecated `Accept-Charset`. *Privacy:* user agent without user language preference MUST NOT send `Accept-Language`.

### 3.2 Validators (`ETag`, `Last-Modified`) & Comparison Table
- **ETag Rules (`[ "W/" ] DQUOTE *etagc DQUOTE`):** Strong ETag MUST change on every observable `GET 200` content or metadata change (e.g., `gzip` vs unencoded MUST have distinct strong ETags). Weak tags MUST use exact uppercase `W/` (never `w/`). Servers SHOULD avoid backslashes inside tag (syntax-valid per `etagc`, though legacy parsers may unescape); `ETag: ""` is valid; header preferred over trailer.
- **`Last-Modified` Clamping & Strong Deduction:** If raw mtime `> Date`, clamp `Last-Modified` to `Date`; clockless servers MUST NOT emit it unless externally assigned. Treated as **weak** UNLESS origin guarantees no 2nd change in that 1s window OR client/intermediary cache `Date >= Last-Modified + 1s`.

| ETag 1 | ETag 2 | Strong Comparison (`If-Match`, `If-Range`) | Weak Comparison (`If-None-Match`) |
|---|---|---|---|
| `W/"1"` | `W/"1"` | No match | Match |
| `W/"1"` | `W/"2"` | No match | No match |
| `W/"1"` | `"1"` | No match | Match |
| `"1"` | `"1"` | Match | Match |

### 3.3 Precondition Gate (§13.2.1) & Precedence Algorithm (§13.2.2)
- **Evaluation Gate:** Run AFTER syntax, routing, auth, and method allowance checks, BEFORE reading body or mutating state: (1) Non-origin/non-cache proxy MUST forward preconditions untouched; (2) `CONNECT`/`OPTIONS`/`TRACE` MUST ignore preconditions; (3) If non-conditional response would be anything other than `2xx`/`412` (`400`, `401`, `403`, `404`, `405`, `301`), MUST ignore preconditions and return that status (e.g., stale `If-Match` + bad auth -> `401`/`403`, never `412`; `If-None-Match` on missing/redirect URI -> `404`/`301`, never `304`).
- **6-Step Precedence Algorithm:**
  1. **`If-Match`** (origin only): `*` true iff `>=1` rep exists; tag list true iff Strong Comparison matches. True -> Step 3 (skip `If-Unmodified-Since`); False -> abort, return `412` (or `2xx` only if already applied; strictly `412` for semaphores).
  2. **`If-Unmodified-Since`** (origin only, `If-Match` absent): ignore (-> Step 3) if `If-Match` present, invalid/list `HTTP-date`, or no `Last-Modified`. `Last-Modified <= header` -> Step 3; else -> `412`.
  3. **`If-None-Match`**: `*` false iff `>=1` rep exists; tag list false iff Weak Comparison matches; else true. True -> Step 5 (skip `If-Modified-Since`); False -> `304` on `GET`/`HEAD`, `412` on all other methods.
  4. **`If-Modified-Since`** (`GET`/`HEAD` & `If-None-Match` absent): ignore (-> Step 5) if invalid/multi-member date, non-`GET`/`HEAD`, or no `Last-Modified`. `Last-Modified <= header` -> `304`; `>` -> Step 5.
  5. **`If-Range`** (`GET` + both `Range` & `If-Range` + `Range` supported): client MUST NOT emit `W/` or weak date. Detect type via first 3 chars (`DQUOTE` = ETag -> Strong Comparison; else date -> Strong validator AND exact `== Last-Modified`). True + satisfiable -> `206`; False -> ignore `Range`, return full `200`.
  6. **Execute Method.**
- **Boundary Cases:** Lost-update prevention (`If-Match: "<etag>"` concurrent writes -> `200`/`204` then `412`; `If-None-Match: *` create -> `201` then `412`); invalid wildcard lists (`If-Match: *, "x"`, `If-None-Match: *, *`) -> `400` or non-match; `W/"1"` in `If-Match`/`If-Range` -> `412`/`200`; `If-Match`(T)+`If-Unmodified-Since`(F) -> `200`; `If-Match`(F)+`If-None-Match`(F) -> `412` (not `304`); `If-None-Match`(T)+`If-Modified-Since`(F) -> `200` (not `304`); `If-Range` 1s later than `Last-Modified` -> `200` full body (unlike `If-Unmodified-Since <=`, which evaluates true).

---

## 4. HTTP Status Code Matrix (`1xx`–`5xx`)

Valid bounds: `100..599` (unrecognized `xNN` treated as `x00`; `<100` or `600..999` treated as `5xx`). One request yields `0..N` interim `1xx` + `1` final response. **Heuristically cacheable codes:** `200`, `203`, `204`, `206`, `300`, `301`, `308`, `404`, `405`, `410`, `414`, `501`. Except on `HEAD`, `4xx`/`5xx` SHOULD explain error and temporary/permanent state.

| Code | Trigger / Condition | Normative Headers, Body & Test Assertions |
|---|---|---|
| `1xx` | Interim response | MUST NOT send to HTTP/1.0; MUST NOT have body, trailers, `Content-Length`, or `Transfer-Encoding`; proxy forwards unless proxy originated trigger |
| `100` | `Expect: 100-continue` | Server sends `100` before body stream or rejects immediately (`4xx`/`417`); client discards `100` and streams body |
| `101` | `Upgrade` accepted | In HTTP/1.1, server MUST include `Upgrade` (+ `Connection: Upgrade`) identifying active post-switch protocol(s); HTTP/2–3 forbid `101`/`Upgrade` (RFC 9113 §8.2.2, RFC 9114 §4.2/§4.5) |
| `200` | Standard success | Method-dependent body (`HEAD` none, `CONNECT` none/tunnel); `GET`/`HEAD` SHOULD emit validators; heuristically cacheable |
| `201` | Resource created (`POST`, `PUT`) | Primary resource in `Location` (or target URI); body links/describes created resource(s); validators match stored rep |
| `202` | Async / deferred action | Noncommittal; body links status monitor; verify eventual failure tracking via monitor |
| `203` | Transforming proxy | Proxy altered `200` representation; heuristically cacheable; verify conditional revalidation along proxy path |
| `204` | Success, empty body | MUST NOT contain body, trailers, `Content-Length`, or `Transfer-Encoding`; headers apply to updated target; heuristically cacheable |
| `205` | Reset UI view | Server MUST NOT generate content AND (unlike `204`) MUST explicitly frame zero length (`Content-Length: 0`, zero-length chunked encoding, or connection close in HTTP/1.1); client resets input view to initial state |
| `206` | Valid `Range` on `GET` | Emit `Date`, `Cache-Control`, `ETag`, `Expires`, `Content-Location`, `Vary` if `200` would (`If-Range` SHOULD NOT send extra metadata); single range -> top-level `Content-Range` (no multipart); multi -> `multipart/byteranges` (no top-level `Content-Range`); heuristically cacheable |
| `300` | Multiple representations | SHOULD emit `Location` (if preferred) + alternatives list (except `HEAD`); heuristically cacheable |
| `301` | Permanent move | SHOULD emit `Location`; `POST` MAY convert to `GET` (use `308` to preserve); heuristically cacheable |
| `302` | Temporary move | SHOULD emit `Location`; retain original URI; `POST` MAY convert to `GET` (use `307` to preserve) |
| `303` | Indirect URI / post-`POST` | `Location` -> descriptive resource; client redirects with `GET`/`HEAD`; body SHOULD link `Location` |
| `304` | Conditional cache match | Emit `200` `Content-Location`/`Date`/`ETag`/`Vary`/`Cache-Control`/`Expires` (SHOULD omit other metadata except `Last-Modified` if no `ETag`); NO body/trailers; `CL` optional if exact `200` length; proxy forwards to caching client |
| `305`/`306` | Deprecated / Reserved | `305` (Use Proxy) & `306` (Unused) MUST NEVER be generated |
| `307` | Temp method-preserving redirect | SHOULD emit `Location`; client MUST preserve method + body (`POST`->`POST`); retain original URI |
| `308` | Perm method-preserving redirect | SHOULD emit `Location`; client MUST preserve method + body; heuristically cacheable |
| `400` | Syntax / framing error | Broken request line, invalid/conflicting/mismatched `Content-Length`, body on bodyless method, bad `CONNECT host:port`, bad `If-*` wildcard list |
| `401` | Missing/invalid origin auth | MUST include `WWW-Authenticate` challenge; retry with `Authorization`; repeated identical challenge displays diagnostic body |
| `402` | Payment Required | Reserved for future use |
| `403` | Valid auth lacks permission | Client SHOULD NOT auto-retry with same creds; verify `404` resource-existence masking option where required |
| `404` | Missing or hidden resource | Non-existent path or hidden forbidden resource; heuristically cacheable |
| `405` | Disallowed method on URI | MUST include `Allow` header (or empty `Allow:`); heuristically cacheable |
| `406` | `Accept*` mismatch | SHOULD return list of available representations and resource identifiers |
| `407` | Missing/invalid proxy auth | Proxy MUST include `Proxy-Authenticate`; client retries with `Proxy-Authorization` |
| `408` | Request wait timeout | Client MAY retry; in HTTP/1.1 MUST open a fresh connection |
| `409` | Resource state conflict | Version/constraint conflict on `PUT`/state transition; SHOULD return resolution details |
| `410` | Permanently removed | Prefer over `404` when permanent; heuristically cacheable |
| `411` | `Content-Length` required | Omit `CL` on body -> `411`; retry with valid `CL` -> succeeds |
| `412` | Precondition failed | `If-Match`, `If-Unmodified-Since`, or non-`GET`/`HEAD` `If-None-Match` false -> zero state mutation |
| `413` | Content too large | May close connection; if temporary, SHOULD include `Retry-After` |
| `414` | URI too long | Target URI exceeds limit (`POST`->`GET` bloat / redirect loop); heuristically cacheable |
| `415` | Unsupported media/coding | Unsupported coding -> SHOULD send `Accept-Encoding`; unsupported `Content-Type` -> MAY send `Accept` and MUST NOT send `Accept-Encoding` |
| `416` | Range not satisfiable | Unsatisfiable or excessive tiny/overlapping ranges (DoS); SHOULD emit `Content-Range: bytes */<total>` (or ignore `Range` -> `200`) |
| `417` | Expectation failed | Unsupported `Expect` directive |
| `418` | Unused | IANA reserved; MUST NOT be assigned |
| `421` | Misdirected request | Origin/gateway mismatch with URI/connection; proxy MUST NOT generate; client MAY retry (even non-idempotent) on fresh connection |
| `422` | Semantic payload error | Valid `Content-Type` and well-formed JSON/XML failing business/semantic validation -> `422` (preferred over `400` unless spec mandates `400`; never `415`) |
| `426` | Upgrade required | In HTTP/1.1, MUST emit `Upgrade` + `Connection: Upgrade` listing required protocol(s); HTTP/2–3 forbid `Upgrade`, `Connection`, and other connection-specific headers entirely (RFC 9113 §8.2.2, RFC 9114 §4.2/§4.5 — treat message as malformed; use Extended `CONNECT` per RFC 8441/9220 where supported) |
| `428` | Precondition required (RFC 6585 §3) | Missing required conditional header (e.g., `If-Match` for lost-update protection) -> reject `428` with zero state mutation (distinct from `412` when precondition fails); MUST NOT be cached; body SHOULD explain how to resubmit |
| `429` | Rate limit exceeded (RFC 6585) | Throttled client/user/IP; SHOULD include `Retry-After` / quota headers; verify no bypass via batching or spoofed `X-Forwarded-For` |
| `431` | Request headers too large (RFC 6585) | Single header or total header block exceeds limit -> reject `431` (never silently drop) |
| `500` | Unexpected server error | Unhandled exception/fault injection -> `500`, no stack trace leak, not cacheable |
| `501` | Unimplemented method | Unknown or globally unsupported method (distinct from `405`); heuristically cacheable |
| `502` | Bad gateway | Invalid/malformed response from upstream -> proxy returns `502` |
| `503` | Overload / maintenance | Verify `503` (or refused conn) + `Retry-After` client backoff |
| `504` | Gateway timeout | Slow/hung upstream -> proxy returns `504` |
| `505` | Unsupported HTTP version | Unsupported major version; body explains reason and lists supported versions |

---

## 5. Authentication & Access Control (`AuthN`, `BOLA`, `BFLA`, `BOPLA`)

### 5.1 HTTP Challenge-Response & Authentication Hardening (RFC 9110 §11 & OWASP API2)
- **Challenge-Response Protocol:** Missing/invalid/partial credentials -> `401` + `WWW-Authenticate` (proxy: `407` + `Proxy-Authenticate`); scheme token matched case-insensitively (`basic` == `Basic`). Accept `token` and `quoted-string` params (`realm` MUST be `quoted-string`); reject/sanitize duplicate challenge params (`realm="a", realm="b"`); `token68` matches `[A-Za-z0-9\-._~+/]+=*` without whitespace. On multiple challenges/headers, client selects strongest understood scheme without failing on unknown schemes.
- **Protection Space & Proxy Integrity:** Credentials scoped to `(origin, realm)` MUST NOT leak to other origins/realms. Proxies MUST NOT modify `WWW-Authenticate`, `Authorization`, `Proxy-*`, or `Authentication-Info` (including trailers).
- **Transport, Replay & Session Lifecycle:** Enforce TLS for all credential exchanges; verify replay protection; idle timeout or logout MUST purge cached client credentials and force re-prompt. Never pass tokens/passwords in URLs, `TRACE`, `Referer`, or logs.
- **Token, Flow & Brute-Force Hardening:** Cover ALL auth surfaces (web, mobile, deep links/one-click, microservices); treat forgot/reset password identically to login for rate-limiting, lockout, and CAPTCHA. Test credential stuffing, single-account brute force, and **GraphQL query batching arrays** bypassing per-request login rate limits. Require current password / re-authentication before email, password, or 2FA mutations (`PUT /account`). Validate JWT signatures and `exp` claims; reject `{"alg":"none"}`, plaintext/weakly hashed passwords, weak encryption keys, predictable tokens, and unauthenticated microservice calls. Enforce weak-password checks. API keys authenticate API clients only (not end users); OAuth alone is not user AuthN.

### 5.2 Object, Property & Function Authorization Matrix (API1, API3, API5)

| Vulnerability Class | Target & Trigger | Required Attack Vectors, Boundary Checks & Assertions |
|---|---|---|
| **BOLA / IDOR** (API1) | Endpoint accepts object ID (int, UUID, VIN, string key) in path, query, headers, or body/GraphQL vars | User legitimately accesses endpoint -> swap ID to another user's/tenant's object across read, update, delete, and action calls (e.g., `/shops/{shop}/revenue`, `deleteReports`, VIN commands). Assert `403`/`404` (never `401`). Verify policy/hierarchy checks on every DB query (JWT user-ID equality alone is insufficient; unpredictable GUIDs mitigate enumeration only, never replace authZ). |
| **BFLA** (API5) | Admin, privileged, or cross-group functions | Access admin endpoints anonymously or as regular/wrong-group user; test **HTTP method tampering** (`GET /invites/{id}` -> `POST /invites/new` w/ `"role":"admin"`), URL guessing (`/api/v1/users/export_all`, `/api/admin/...`), and **admin functions inside regular controllers** (`/api/users/...`). Enforce deny-by-default role/group checks and consistent abstract controller inheritance. |
| **BOPLA: Excessive Data Exposure** (API3 Read) | REST/GraphQL endpoints returning object models | Inspect responses and request extra GraphQL fields (`fullName`, `recentLocation`, tokens, PII) on objects owned by others. Assert strict property cherry-picking (no raw `to_json()`/`to_string()`) and schema-based response validation returning bare minimum fields. |
| **BOPLA: Mass Assignment** (API3 Write) | `POST`/`PUT`/`PATCH` JSON/form inputs bound to models | Replay legitimate payloads injecting privileged/internal properties (`total_stay_price`, `blocked: false`, `role: "admin"`, `isVerified: true`). Check both response and **side effects** (when field is omitted from response). Assert allowlist property binding only. |

---

## 6. Resource Limits, Partial Content & Sensitive Business Flows

### 6.1 Payload, Rate, Cost & Business Flow Matrix (RFC 9110, API4, API6)

| Category | Trigger / Mechanism | Boundary Checks & Required Controls |
|---|---|---|
| **Protocol & Payload Limits** | URI, headers, body, streams, compression | Exceed URI cap -> `414`; exceed body cap -> `413` (+ `Retry-After` if temporary); excessive tiny/overlapping `Range`s -> `416`; slow-stream DoS -> bounded timeouts. Test max string lengths, max array elements, max upload size (local & cloud). |
| **Runtime, Batching & Pagination** (API4) | GraphQL/bulk ops, list endpoints, server compute | Batch array ops (e.g., `uploadPic` x999 -> OOM) -> cap max ops per request; pagination params (`limit`/`pageSize`) -> strict server-side upper bound; enforce execution timeouts, max memory, CPU, FDs, and processes. |
| **3rd-Party Cost & Cache Cliffs** (API4) | Paid APIs (SMS/email/OTP/biometrics), CDN/object cache | Script repeated calls (`initiate_forgot_password` -> paid SMS, OTP spam) -> strict per-user/client operation throttling, provider spending caps & billing alerts. Oversized object exceeding CDN/cache cap (e.g. >15GB -> origin egress spike) -> size caps & cost alerts. |
| **Sensitive Business Flows** (API6) | High-value workflows (checkout, booking, posts, referrals) | Simulate distributed-IP scalping, bulk seat reservation + fee-free cancellation, automated spam, and fake referral signups. Verify device fingerprinting (block headless browsers), CAPTCHA/biometrics, non-human timing detection (`<1s` add-to-cart->buy), Tor/proxy IP blocks, and machine/B2B API protections. |

### 6.2 Partial Content (`206`) Coalescing & Combining (§15.3.7)
- **Server Selection:** Single range MUST return single-part `206` with top-level `Content-Range` (never multipart). Multi-range MAY coalesce overlapping ranges or gaps `< ~80B` multipart overhead; SHOULD preserve `Range` order; if 1 range remains after coalescing, MAY send 1-part `multipart/byteranges`. Clients unable to parse `multipart/byteranges` MUST NOT request multi-ranges.
- **Client Combining:** Combine stored `200`/`206` parts ONLY if all share the **identical strong validator** (never weak). Header priority: newest incomplete `200` > newest stored `200` > newest `206` (replacing non-`Content-Range` headers present in the new response). Full union -> treat as complete `200 OK` with full `Content-Length`.

---

## 7. Redirect Rewriting, SSRF & Upstream API Security

### 7.1 Automatic Redirect Request-Rewriting (§15.4) & Redirect Hardening
When a compliant HTTP client follows `3xx` + `Location`: (1) Resolve `Location` against target URI (inherit request fragment if omitted); (2) Strip connection/hop-by-hop headers, proxy config (`Proxy-Authorization`), origin headers (`Host`), cache validators (`If-None-Match`, `If-Modified-Since`), and resource headers (`Referer`, `Origin`, `Authorization`, `Cookie`); (3) Evaluate & strip caller-supplied `Authorization`/`Cookie` on cross-origin redirects; (4) Update method (`307`/`308` MUST preserve; `303` -> `GET`/`HEAD`; `301`/`302` safe preserved or `POST`->`GET`); (5) If converted to `GET`/`HEAD`, strip body and `Content-*`/`Digest`/`Last-Modified`; (6) Track hops/visited URLs and abort loops (note legacy 5-hop cap).
- **SSRF & Upstream Override (API7, API10):** Server-side resource fetchers MUST **disable HTTP redirects**; 3rd-party API integrations MUST validate redirects against a strict destination allowlist (prevents compromised upstream returning `308` to replay sensitive `POST` data to an attacker host).

### 7.2 SSRF, Injection & Attack Surface Matrix (API7, API10 & RFC 9110 §17)

| Attack Surface | Trigger / Context | Security Test Vectors & Mandatory Defenses |
|---|---|---|
| **Basic & Blind SSRF** (API7) | Webhooks (`send_test_req`), `picture_url`, URL previews, custom SSO | Target `http://127.0.0.1:8080` (infer open ports via timing/errors), internal LAN, Kubernetes/Docker HTTP APIs, and cloud metadata (`http://169.254.169.254/latest/meta-data/iam/security-credentials/...`). Verify fetcher network isolation, strict allowlists (origins, schemes, ports, media types), maintained URL parser (no parser-differential bypass), redirect disablement, and zero raw response reflection. |
| **Unsafe Upstream APIs** (API10) | Integrations fetching 3rd-party data | Verify TLS on all outbound API calls; inject SQLi/XSS payloads via upstream data sources (e.g., enriched address or git repo name `'; drop db;--`) -> verify strict validation/sanitization before DB/HTML sink; enforce timeouts, response size limits, and redirect allowlists. |
| **Path Traversal & Special Files** | URI/params mapped to filesystem/storage | Inject `..`, OS special device names (`COM1`), unexpected delimiters, case variants, and decomposed/recomposed Unicode -> assert `400`/`403`/`404`, no config/source leak, no device hang. |
| **Command, Code, SQL & Log Injection** | Method, URI/query, headers (`Host`, `Referer`), body | Inject SQL, OS command, and script payloads across all HTTP fields; verify allowlists/parameterization/encoding and test **stored injection** in logs, monitors, and rendered data formats. |
| **BREACH Compression Oracle** | Compressed encrypted responses w/ secrets + user input | Reflect attacker input alongside confidential tokens in compressed response -> verify compression disabled on secrets or separated from attacker-controlled compression dictionary. |
| **Info Disclosure & Fingerprinting** | Diagnostics, headers, client preferences | Sensitive PII/creds forbidden in `GET` queries, `Referer`, `Server`, `TRACE`, and logs (strip PII, query strings, IPs; prevent re-identification via trace correlation). Clients avoid deprecated `Accept-Charset` and MUST NOT send `Accept-Language` without user config. |
| **Security Misconfiguration** (API8) | CORS, TLS, headers, error pages, HTTP verbs | Test overly permissive CORS (`Access-Control-Allow-Origin: *` or reflected `Origin` + `Allow-Credentials: true`), missing security headers (`HSTS`, `X-Content-Type-Options: nosniff`), verbose stack traces/debug endpoints, unnecessary HTTP verbs, and unencrypted HTTP fallback. |
| **Improper Inventory Management** (API9) | API versions, legacy/beta/shadow endpoints | Probe deprecated/unpatched API versions (`/api/v1/` alongside `/api/v2/`), staging/debug routes (`/debug`, `/swagger`, `/graphql` introspection in prod), and unauthenticated legacy endpoints bypassing current rate limits or authZ. |

---

## 8. API Heuristic Checklists (`BINMEN`, `POISED`, `VADER` & `TaTTa`)

Apply alongside protocol/security rules above; separate **Testing the API** (contract, HTTP semantics, schemas) from **Testing Through the API** (end-to-end business rules — `TaTTa`):

| Mnemonic | Dimension | Required API Test Cases |
|---|---|---|
| **BINMEN** | **B**oundary, **I**nvalid Entries, **N**ULL, **M**ethod, **E**mpty, **N**egative | Numeric/length/count boundaries; malformed/wrong-type payloads; explicit `null` & omitted keys; allowed vs disallowed methods; empty strings/arrays/bodies; negative values & invalid flows. |
| **POISED** | **P**arameters, **O**utput, **I**nterop, **S**ecurity, **E**rrors, **D**ata | Valid/missing/extra/interacting params; output schema/accuracy/formatting; cross-version/consumer interop; injection/tampering/auth; error codes & handling; data integrity (`E/N/U/Z`). |
| **VADER** | **V**erbs, **A**uthN/AuthZ, **D**ata, **E**rrors, **R**esponsiveness | Endpoint verb semantics; identity & role/object permissions; valid/boundary/attack data; `4xx`/`5xx` error handling; latency, pacing, and load SLAs. |
