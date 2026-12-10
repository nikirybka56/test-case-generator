# Test Heuristics, SFDIPOT, Quality Criteria & Defect Taxonomies Reference

> Complementary heuristic reference to [test-design-core.md](./test-design-core.md) for gap analysis, SFDIPOT coverage expansion, quality risk criteria, data attacks, and defect taxonomies (for API heuristics, see [domain-api-security.md](./domain-api-security.md); for Web/Mobile heuristics, see [domain-web-mobile.md](./domain-web-mobile.md)).

---

## 1. Specification Gap Detection & Open Questions Triggers

Audit every specification against the rules below BEFORE generating test cases. Every triggered gap produces a blocking or clarifying item in **Open Questions**.

### 1.1 Watchlist & Requirements Frameworks (`Spec Trigger -> Open Question / Audit Action`)

| Specification Trigger / Gap | Heuristic Source | Required Audit Action / Open Question |
|---|---|---|
| Weasel words (`could`, `should`, `may`, `typically`, `fast`, `user-friendly`) | Specs/Designs Watchlist | Flag as ambiguous modal/non-verifiable requirement; ask for deterministic MUST/MUST NOT behavior and exact measurable thresholds. |
| Deferred placeholders / Fudge (`to be resolved later`, `TBD`, `phase 2` without owner/date) | Specs/Designs Watchlist | Flag unresolved dependency; demand owner, target date, or interim fallback/error behavior. |
| Undefined jargon, obscure acronyms, or inconsistent terminology across sections | Specs/Designs Watchlist; Judgement | Flag terminology mismatch against internal glossary or external domain standards; ask for canonical term definitions. |
| Oversimplified happy-path-only prose or overcomplicated tangled rules | Specs/Designs Watchlist | Decompose via `Users / Functions / Attributes / Constraints` (Gause & Weinberg); ask for missing edge/failure rules. |
| Implicit or conflicting claims across specs, SLAs, EULAs, ads, help text, manuals | Claims Testing (HTSM) | Extract every tacit/explicit claim; ask stakeholders to align conflicting claims and clarify vague assertions. |
| Unspecified **Who / What / When / Where / Why / How** (+ questions raised by **Knowledge & Experience**) | `WWWWWHKE` | Generate targeted Open Questions for missing target persona, trigger schedule, execution environment, business goal, mechanism, and domain-experience risks. |
| Missing `Users`, `Functions`, `Attributes`, or `Constraints` tuple | Gause & Weinberg | Flag incomplete requirement block; request missing actor roles, attribute bounds, or validation constraints. |
| Contradictions or gaps vs. internal specs, external domain standards, or cultural norms | Judgement (Inconsistencies, Absences, Extras) | Flag unexpected extras, missing expected behaviors, or cross-document contradictions (e.g., date/currency/locale conventions). |
| Hidden/unstated variables or undocumented public/private interfaces | Variable Analysis; TouchPoints | Identify all mutable variables (obvious, subtle, hidden) and control/monitoring endpoints; ask for initial/default values and side effects. |
| Spec assumes single homogeneous user profile ("works for me") | Diversity & Inclusion; Combat Bias | Flag missing accessibility, localization, assistive-tech, neurodiversity, or extreme-persona requirements. |
| Missing `Input / Output / Linkage` or `Input / Processing / Output` definition | Observations; Flow | Ask how each input maps through processing to outputs and which downstream systems/entities are linked. |
| Missing operational context, test oracles, testability hooks, or blocking constraints | Project Environment; Testability | Ask for diagnostic logs, test hooks, exact pass/fail oracles, and project constraints; decide whether each constraint must be challenged or accepted with documented residual risk. |

### 1.2 Nouns & Verbs + Clustering Rules

- `Specification describes entities and workflows in prose -> Parse into:`
  1. **Nouns** (objects/data entities) -> verify lifecycle (`CRUD`), cardinality (`0, 1, Many`), and persistence rules are defined.
  2. **Verbs** (system/user actions) -> verify preconditions, postconditions, and failure paths are defined.
  3. **Adjectives** (attributes: `Visible`, `Identical`, `Verbose`) -> ask for exact visibility, uniqueness, and verbosity rules.
  4. **Adverbs** (execution modifiers: `Quickly`, `Slowly`, `Repeatedly`, `Precisely`, `Randomly`) -> generate concurrency, latency, idempotency, precision, and ordering tests or Open Questions.
- `Module or feature yields a defect during design/testing -> Probe adjacent functionality (Bugs Cluster) and vary sequences, configurations, and data simultaneously.`
- `Specification hides or omits environmental/state variables -> Apply contrary ("break-it") assumptions and test non-standard user behavior rather than assuming typical operator habits.`

---

## 2. SFDIPOT Product Factors Matrix (HTSM v6.3)

Apply every applicable **SFDIPOT** factor to extract hidden test surfaces from the specification.

| Factor | Sub-Factor | Specification Trigger -> Required Test Cases / Coverage Focus |
|---|---|---|
| **S — Structure** | **Code** | Module/routine changes specified -> Verify unit logic, routine contracts, and code-level error handling. |
| | **Hardware** | Dedicated/integral hardware involved -> Test physical hardware states, failure modes, and driver boundaries. |
| | **Service** | Independent background services/daemons/workers -> Test service start/stop, crash restart, health checks, and inter-service unavailability. |
| | **Non-executable files** | Configs, sample data, text/help/template files -> Test missing, malformed, read-only, outdated, and schema-violating files. |
| | **Collateral** | Docs, web pages, packaging, EULAs/license agreements -> Apply Claims Testing to verify product behavior matches every documented statement. |
| **F — Function** | **Business Rules** | Validation rules, conditional logic, bounds -> Derive positive/negative cases for every rule, boundary, and combination. |
| | **Multi-user / Social** | Shared resources, collaboration, concurrent accounts -> Test simultaneous read/write/delete, locking, race conditions, and cross-user visibility. |
| | **Calculation** | Arithmetic, taxes, discounts, totals, aggregations -> Test precision, rounding, overflow/underflow, `0` divisors, negative/scientific inputs, and step-order precedence. |
| | **Security-related** | Role rights, protected data, encryption, auth -> Test role matrix boundaries, encryption in transit/at rest, backend enforcement (bypassing frontend checks), and subsystem vulnerabilities. |
| | **Transformations** | Data/state mutations (formatting, exports, debit/credit) -> Verify exact before/after transformation fidelity and atomic rollback on failure. |
| | **State Transitions** | Lifecycles, modes, context-sensitive UI/workflows -> Verify valid transitions, invalid/blocked transitions, and input sensitivity changes per state. |
| | **Multimedia** | Audio, images, bitmaps, video, charts -> Verify rendering, codec/resolution handling, fallback when asset missing/corrupt, and accessibility equivalents (`Seen and Heard`). |
| | **Error Handling** | Error detection, messages, retries, recovery -> Force every error condition; verify detection, clear user/log message, safe failure, and clean recovery. |
| | **Interactions** | Cross-feature workflows or coupled functions -> Test combined feature execution (e.g., edit while filtering/exporting) for unintended side effects. |
| | **Testability** | Diagnostics, logs, asserts, debug/test menus -> Verify log completeness, diagnostic accuracy, and disabled debug hooks in production builds. |
| **D — Data** | **Input / Output** | Any consumed inputs or produced outputs -> Apply `E/N/U/Z` attacks, EP, and output-domain forcing (`Domain Testing`). |
| | **Preset** | Default values, seed/prefabricated DBs, built-in catalogs -> Test fresh-install defaults, missing/corrupt seed data, and override persistence. |
| | **Persistent** | Saved state, preferences, modes, view settings across sessions -> Verify persistence across logout, restart, upgrade, and multi-session reuse. |
| | **Interdependent / Interacting** | Coupled fields or derived outputs -> Test joint changes, invalid combinations, and cascading updates/deletes (`Dependencies`). |
| | **Sequences / Combinations** | Ordered data, sorting, permutation, execution order -> Test sorted vs. unsorted inputs, inverted order, reversed steps, and permutation pairs. |
| | **Cardinality** | Counts, min/max items, open limits, unique keys -> Test `0`, `1`, `Many`, `max`, `max + 1`, and duplicate unique keys. |
| | **Big / Little** | Data size, payload aggregation, batch volume -> Test minimal (`1 byte` / `1 item`), large payloads, and extreme aggregation sets. |
| | **Invalid / Noise** | Corrupted, out-of-bounds, malformed, uncontrolled inputs -> Inject noise/garbage/truncation; verify rejection without corruption or crash. |
| | **Lifecycle** | Entity progression (`Create -> Read -> Update -> Delete`) -> Execute full `Follow the Data` chains verifying integrity at every stage. |
| **I — Interfaces** | **User Interfaces** | Screens, forms, buttons, CLI, physical controls -> Test layout, input methods (typing, paste, drag/drop), focus, feedback, and error display. |
| | **System Interfaces** | Engineering logs, other programs, filesystem, network -> Test log rotation/permissions, disk full, IPC failures, and network drops. |
| | **API / SDK** | Programmatic endpoints, webhooks, libraries -> Apply `BINMEN`, `POISED`, `VADER` contract, method, auth, payload, and error tests. |
| | **Import / Export** | File/data exchange with external formats/products -> Test round-trip (`Export -> Import -> View`), encoding/delimiter loss, schema mismatch, and partial failures. |
| **P — Platform** | **External Hardware** | Target servers, clients, CPU/RAM, peripherals, Cloud -> Vary hardware specs and peripheral counts (`0, 1, Many` monitors/printers/mice). |
| | **External Software** | Target OS, drivers, fonts, concurrent apps -> Test OS matrix, missing fonts/drivers, and interference from concurrent background apps. |
| | **Embedded Components** | Third-party SDKs, libraries, widgets -> Test component integration boundaries, version upgrades, and third-party failure propagation. |
| | **Product Footprint** | Memory, disk, filehandles, CPU consumed -> Monitor footprint over long runs (`Flow Testing`) to catch leaks and handle exhaustion. |
| **O — Operations** | **Users** | Distinct roles (end user, admin, API consumer, attacker) -> Design separate persona scenarios per role and privilege boundary. |
| | **Environment** | Physical noise, lighting, glare, motion, distractions -> Test usability, contrast, audio fallbacks, and interrupted physical input. |
| | **Common Use** | Everyday high-frequency user workflows -> Cover core happy-path and typical variation scenarios at highest priority. |
| | **Uncommon Use** | Backups, updates, periodic reports, maintenance windows -> Execute scheduled, rare, and maintenance-mode operations explicitly. |
| | **Extreme Use** | Heavy-duty valid usage (max records, rapid power-user entry) -> Test legal extreme loads, huge datasets, and sustained multi-step workflows. |
| | **Disfavored Use** | Ignorant, mistaken, careless, or malicious misuse -> Attack workflows with double-submits, wrong order, interrupted ops, and injection payloads. |
| **T — Time** | **Time-related Data** | Timeouts, time zones, business holidays, terms, warranties, timers -> Test TZ shifts, DST transitions, leap days, holiday calendars, and expired terms. |
| | **Input / Output Timing** | Delays, polling intervals, async arrival order -> Test delayed responses, expired windows, and out-of-order async callbacks. |
| | **Pacing** | Fast/slow inputs, spikes, bursts, hangs, bottlenecks, idle waits -> Test burst floods, throttled input, long idle session expiration, and timeouts. |
| | **Concurrency** | Multi-user, threads, semaphores, shared locks -> Test parallel edits, double logins, queue floods, and lock contention/deadlocks. |

---

## 3. Quality Criteria & General Strategy Heuristics

### 3.1 Quality Criteria Risk Matrix (HTSM v6.3)

`Quality Criterion in Spec (explicit or tacit) -> Required Test Cases / Verification Oracles`

| Category | Sub-Criteria | Specification Trigger -> Required Test Cases |
|---|---|---|
| **Capability** | Sufficiency, Correctness | Core functional scope -> Verify system implements every required capability accurately and rejects disallowed side behavior. |
| **Reliability** | Robustness, Error Handling, Data Integrity, Safety | Long-running, bad-input, persistence, or safety-critical flows -> Test continuous stability without degradation, graceful error recovery, zero data corruption/loss, and hazard containment. |
| **Usability** | Learnability, Operability, Accessibility | User-facing interfaces -> Verify rapid onboarding, minimal effort/clicks, clear error recovery, keyboard-only operation, screen-reader announcements, captions/transcripts (`Seen and Heard`), and 200% zoom/contrast. |
| **Charisma** | Aesthetics, Uniqueness, Entrancement, Image | Brand/consumer-facing UI -> Audit visual polish, layout alignment, brand consistency, and responsive interactive feel. |
| **Security** | Authentication, Authorization, Privacy, Security Holes | Auth flows, PII, multi-role access -> Test identity verification, privilege boundaries (`Selection: None/Some/All`), PII leakage/masking, backend enforcement, and social-engineering/session abuse paths. |
| **Scalability** | Scale Up / Scale Down | Elastic or variable load architectures -> Verify throughput and stability while scaling nodes/concurrency up and down. |
| **Compatibility** | Application, OS, Hardware, Backward Compatibility, Product Footprint | Multi-platform or upgrade specs -> Verify coexistence with external apps, OS/hardware matrix, backward compatibility with prior versions/data schemas, and bounded resource footprint. |
| **Performance** | Speed, Responsiveness | Latency, SLA, or interactive workflows -> Measure response times under normal, burst, and peak loads against SLAs. |
| **Installability** | System Requirements, Configuration, Uninstallation, Upgrades/Patches, Administration | Packaged, mobile, desktop, or self-hosted deliverables -> Test missing/insufficient prerequisites, clean install, config preservation on upgrade/patch, clean uninstall (no orphans), and admin deployment modes. |
| **Development** | Supportability, Testability, Maintainability, Portability, Localizability | Multi-locale, diagnostic, or modular systems -> Verify support diagnostics/logs, test hooks, locale/i18n adaptation (`dd.mm.yyyy`, accents, Asian chars, RTL/text expansion), and environment portability. |

### 3.2 HTSM General Test Techniques (`Trigger -> Execution Algorithm`)

1. `Function defined in specification -> Apply Function Testing:` (1) Identify functions and subfunctions -> (2) Determine how to verify capability -> (3) Test each function one at a time -> (4) Verify each does what it is supposed to do AND NOT what it is not supposed to do.
2. `Tacit or explicit claims in specs, SLAs, EULAs, ads, help text, or manuals -> Apply Claims Testing:` (1) Identify all reference materials with claims -> (2) Analyze individual claims and clarify vague claims -> (3) Test every claim -> (4) Expect explicit specifications and product behavior to align.
3. `Product processes input/output data -> Apply Domain Testing:` (1) Identify all processed outputs and inputs -> (2) Select boundary, typical, convenient, invalid, and best-representative data -> (3) Test data combinations -> (4) Use inputs forcing the whole range of possible outputs.
4. `Multiple user roles or stakeholder personas exist -> Apply User Testing:` (1) Identify user categories and roles -> (2) Map use cases, workflows, and values per role -> (3) Obtain real user data, logs, or users -> (4) Systematically simulate diverse users (avoid self-bias; apply `Seven Dwarfs`: `Grumpy, Happy, Sleepy, Bashful, Sneezy, Dopey, Doc`; `Extreme Personalities`; `Soap Operas`) -> (5) Involve multiple user roles, never just one.
5. `Subsystem or function is vulnerable to overload or resource limits -> Apply Stress Testing:` (1) Identify vulnerable subsystems/functions -> (2) Identify related data and resources -> (3) Test with challenging data or resource constraints (large/complex structures, high loads, long test runs, many test cases, low-memory conditions).
6. `High-risk failure modes or past defects exist -> Apply Risk Testing:` (1) Brainstorm potential product problems -> (2) Focus on problems that matter most -> (3) Define failure detection oracles -> (4) Design tests targeting those problems using experts, design docs, past bug reports, and risk heuristics.
7. `Sequential or stateful multi-step activities exist -> Apply Flow Testing:` (1) Perform connected end-to-end activities (e.g., tours through a state model) -> (2) **Do NOT reset the system between actions** -> (3) Vary timing, sequencing, and parallel threads.
8. `High-volume test actions, coverage, or oracles needed -> Apply Tool-Supported Testing:` Deploy tools to (1) execute many actions and checks, (2) partially automate coverage, (3) partially automate oracles, (4) run automatic change detectors, and (5) generate test data automatically.
9. `Meaningful end-to-end actor interactions exist -> Apply Scenario Testing:` (1) Analyze everything happening around the product -> (2) Design meaningful, complex interactions -> (3) Construct a compelling story of how an important actor accomplishes an important goal.

### 3.3 Oracle & Automation Audit Checklists (`Trigger -> Audit Rule`)

- `Defect or error path verified -> Apply FAILURE oracle:` verify **F**unctional outcome, **A**ppropriate message, **I**mpact containment, **L**og entry, **U**I state, **R**ecovery path, and user **E**motions (impact/experience).
- `Automated test cases designed or reviewed -> Enforce SACRED / TRIMS:` **S**tate Management, **A**ctions, **C**odified Oracle, **R**eporting, **E**xecution, **D**eterministic (**T**argeted, **R**eliable, **I**nformative, **M**aintainable, **S**peedy).

---

## 4. E/N/U/Z Data Checklist & Behavioral Heuristics

### 4.1 E/N/U/Z Quick-Attack Axis (`Input / Field Trigger -> Attack Dimension`)

- **E (Empty & Whitespace):** blank (`""`), omitted field/key, `" "`, `"   "`, leading/trailing spaces (`" abc "`), `0`-byte file, empty `[]`/`{}`.
- **N (Null, Non-Existent & Numeric Extremes):** `null`/`nil`, non-existent ID/path, locked/corrupt resource, negative/overflow/precision extremes (see `4.2 Numbers`).
- **U (Unicode, Unusual Chars & Injection):** multibyte/CJK/RTL/emojis, ASCII quotes/delimiters, SQLi/XSS payloads, overlong strings, invalid domain syntax, duplicate unique keys (see `4.2 Strings`).
- **Z (Zero, Bounds & Starvation):** `0` input/divisor/forced output, `Count: 0, 1, Many`, `Selection: None`, `0` free disk space, `Too Small / Just Right / Too Big` (`Goldilocks`), `100%` CPU/RAM/Disk (`Starvation`), queue `Flood`.

### 4.2 Data Type Attacks (`Domain Trigger -> Specific Attack Payloads`)

| Data Type | Specification Trigger | Exact Payloads & Boundary Cases to Generate |
|---|---|---|
| **Paths / Files** | File upload, path, export target, or filesystem storage | Long name (`>255` chars); special chars (`space * ? / \ \| < > , . ( ) [ ] { } ; : ' " ! @ # $ % ^ &`); traversal (`../`); non-existent path; already exists; no/minimal disk space; write-protected; locked by another process; remote path; `0`-byte or corrupted content. |
| **Time & Date** | Dates, times, timers, or scheduling | Timeouts; clock skew across nodes; crossing time zones; leap days (`Feb 29` leap vs non-leap); always-invalid dates (`Feb 30`, `Sept 31`); mixed formats (`2026-06-05`, `06/05/2026`, `dd.mm.yyyy` vs `mm/dd/yyyy`); `am/pm` vs `24-hour`; DST transitions; clock reset backward/forward. |
| **Numbers** | Numeric/currency fields or arithmetic calculations | `0`, `-1`; `32767/32768 (2^15)`, `65535/65536 (2^16)`, `2147483647/2147483648 (2^31)`, `4294967295/4294967296 (2^32)`, `9007199254740991/9007199254740992 (2^53 JS safe int)`, `9223372036854775807 (2^63 - 1)`; scientific (`1E-16`); decimals (`0.0001`, `0.1 + 0.2`); formatted (`1,234,567`, `1.234.567,89`); **execute inside calculations** (totals, taxes, conversions). |
| **Strings** | Text input, search queries, or updates across any action | Lengths (`0`, `255`, `256`, `257`, `1000`, `1024`, `2048`+, `>5000` in textareas); accented (`àáâãäåçèéêëìíîðñòôõö`), CJK, RTL, emojis; ASCII quotes/delimiters (``" ' ` \| / \ , ; : & < > ^ * ? Tab``); whitespace (`" "`, `"   "`, leading/trailing, `\r\n`); SQLi (`' OR '1'='1`, `'; SELECT * FROM customer--`); XSS (`<script>alert(1)</script>`); **combine with ALL actions** (Enter, Search, Update, Delete, Export). |
| **General Domain** | Format patterns or uniqueness rules | Violate syntax/semantics (IP `999.999.999.999`, email missing `@`, negative age `-1`); violate uniqueness constraints (duplicate ID, email, username, key). |

### 4.3 Behavioral, Concurrency & Structural Data Heuristics (`Trigger -> Test Cases`)

- `Any parameter can vary (obvious, subtle, or hidden) -> Apply Variable Analysis: enumerate every variable and vary values systematically; combine Configurations + Sequences + Data rather than testing variables in isolation.`
- `Bounded input/output range or capacity -> Apply Boundaries (approaching boundary: almost too big/small; at boundary) + Goldilocks (Too Big, Too Small, Just Right).`
- `Entity supports persistence -> Apply CRUD (Create, Read, Update, Delete) AND Follow the Data E2E chain: Enter -> Search -> Report -> Export -> Import -> Update -> View, verifying data integrity after every transition.`
- `Parent-child / "has-a" relationships exist (e.g., Customer -> Invoice -> Line Items) -> Apply Dependencies x CRUD x Count x Position x Selection:`
  - Count: Customer with `0, 1, Many` Invoices; Invoice with `0, 1, Many` Line Items.
  - Position: Edit/update/delete at **Beginning** (1st item/start of line), **Middle**, and **End** (last item/end of line); e.g., delete last Line Item then Read; update first Line Item.
  - Selection: **None, Some, All** (e.g., None/Some/All Line Items taxable; None/Some/All permissions granted).
  - Cascading delete: Delete parent with `0, 1, Many` children.
- `Cross-field dependencies or required constraints exist -> Apply Constraints + Input Method: leave required fields blank, enter invalid combinations in dependent fields, enter duplicate IDs/names across ALL input methods (Typing, Copy/Paste, Import, Drag/Drop, GUI vs. API).`
- `Multi-step workflow or operation sequence exists -> Apply Sequences: vary order of operations, Undo/Redo, Reverse, Combine, Invert, and execute Simultaneously.`
- `UI/API supports sorting or pagination -> Apply Sorting: test alphabetical vs. numeric sort (e.g., "10" vs "2"), ascending/descending, and sort stability across multiple pages.`
- `System/workflow maintains state -> Apply State Analysis (map states & events into table/diagram, combine with Sequences & Interruptions) AND Map Making (start at base/home state, take 1 step in each direction, return to base, repeat).`
- `Concurrent users, sessions, or queued actions supported -> Apply Multi-User (simultaneous CRUD from 2 accounts AND same account logged in twice) AND Flood (repeatedly trigger submit/requests simultaneously to flood queue).`
- `Long-running, async, or external-resource operation -> Apply Interruptions (Log Off, Shut Down, Reboot, Kill Process, Disconnect, Hibernate, Timeout, Cancel mid-operation) AND Starvation (exhaust CPU, Memory, Network, Disk to 100% capacity) AND Configurations (vary screen resolution, network speed/latency/signal strength, memory, disk, and 0/1/Many peripherals).`

---

## 5. Typical Defects & Fault Taxonomies (Copeland / Specific Fault Model)

### 5.1 Fault-Model Selection & Prioritization Rules

- `Requirements are clear, low-risk, and well-scoped -> Use Non-Specific Fault Model (spec-derived EP, BVA, Decision Table, State-Transition, Use Case).`
- `System is high-risk, legacy, modified/repaired, or exhibits complex failure modes -> Apply Specific Fault Model: generate targeted fault attacks from the taxonomies below.`
- `Regression / change-impact scope exists -> Apply RCRCRC triggers:`
  - **R**ecent (new code areas) -> create focused functional + integration tests.
  - **C**ore (essential features) -> keep mandatory smoke/regression coverage.
  - **R**isky (inherently fragile/complex areas) -> apply maximum depth + fault attacks.
  - **C**onfiguration Sensitive -> test across environment/config matrix.
  - **R**epaired (defect-fix areas) -> run Confirmation Testing + regression for fix side-effects.
  - **C**hronic (historically recurring bug areas) -> retain permanent regression assertions.
- `Time/budget blocks exhaustive taxonomy coverage -> Prioritize by (Defect Probability) x (Customer/Business Impact); drop low-probability, low-impact items first.`

### 5.2 Project Risk Strategy Triggers (SEI)

- **SEI Risk Domains**: `Product Engineering` (Requirements, Design, Code & Unit Test, Integration & Test, Engineering Specialties); `Development Environment` (Development Process, Development System, Management Process/Methods, Work Environment); `Program Constraints` (Resources, Contract, Program Interfaces).
- For product quality characteristics, follow **ISO/IEC 25010** in [test-design-core.md](./test-design-core.md) (Section 2).

| Risk Trigger in Spec or Project | Required Test Technique / Focus |
|---|---|
| Unstable / frequently changing requirements | Maintain formal bidirectional requirement-to-test traceability matrix |
| Incomplete requirements | Exploratory testing |
| Imprecise / ambiguous written requirements | Decision Tables and/or State-Transition Diagrams |
| High difficulty realizing design | White-box Control Flow (Basis Path) testing |
| System performance concerns | Performance / load testing |
| Lack of unit testing | Allocate extra unit/integration test depth |
| Usability concerns | Usability testing |

### 5.3 Software Defect Taxonomies (`Domain Trigger -> Fault Classes to Probe`)

#### Beizer's Bug Taxonomy (`1xxx`–`8xxx`)

| Code | Category | Subcategories to Probe |
|---|---|---|
| `1xxx` | Requirements | `11xx` Incorrect; `12xx` Logic; `13xx` Completeness; `14xx` Verifiability; `15xx` Presentation/docs; `16xx` Changes |
| `2xxx` | Features & Functionality | `21xx` Correctness; `22xx` Feature completeness; `23xx` Functional case completeness; `24xx` Domain bugs; `25xx` User messages/diagnostics; `26xx` Exception conditions mishandled |
| `3xxx` | Structural Bugs | `31xx` Control flow & sequencing; `32xx` Processing |
| `4xxx` | Data | `41xx` Data definition & structure; `42xx` Data access & handling |
| `5xxx` | Implementation & Coding | `51xx` Coding & typographical; `52xx` Style/standards; `53xx` Documentation |
| `6xxx` | Integration | `61xx` Internal interfaces; `62xx` External interfaces, timing, throughput |
| `7xxx` | System & Architecture | `71xx` OS call/use; `72xx` Software architecture; `73xx` Recovery & accountability; `74xx` Performance; `75xx` Incorrect diagnostics/exceptions; `76xx` Partitions/overlays; `77xx` Sysgen/environment |
| `8xxx` | Test Definition & Execution | `81xx` Test design bugs; `82xx` Test execution bugs; `83xx` Test docs; `84xx` Test case completeness |

#### Domain & Language-Specific Defect Triggers (`Surface -> Faults to Test`)

- **UI (Kaner, Falk & Nguyen)** -> Missing commands, command structure errors, unclear output/communication, UI lag.
- **Error Handling (Kaner, Falk & Nguyen)** -> Failure in error prevention, detection, or recovery.
- **Boundaries (Kaner, Falk & Nguyen)** -> Numeric, space, time, and loop boundaries.
- **Calculations (Kaner, Falk & Nguyen)** -> Outdated constants, wrong operator precedence/order, arithmetic overflow/underflow.
- **Initial & Later States (Kaner, Falk & Nguyen)** -> Uninitialized `0` / loop counters, uncleared strings, failure to reinitialize on 2nd and subsequent runs.
- **Control Flow (Kaner, Falk & Nguyen)** -> Infinite/runaway loops, premature termination, flipped `IF/THEN/ELSE` branches.
- **Data Handling (Kaner, Falk & Nguyen)** -> Type errors, out-of-order/missing parameter lists, stale data copies, wrong table lookup, wrong bitmask, assuming async event B always finishes after A.
- **Race Conditions (Kaner, Falk & Nguyen)** -> Input arriving during forbidden window; task starting before prerequisites complete.
- **Load & Hardware (Kaner, Falk & Nguyen)** -> Resource exhaustion, memory leaks (unreturned memory), device unavailable, unexpected EOF.
- **Version Control & Regressions (Kaner, Falk & Nguyen)** -> Re-test previously resolved bugs (old bugs reappearing), verify source-to-binary parity, check missing documentation.
- **OO Method Scope (Binder)** -> Omitted requirements, low cohesion, missing feature override or feature delete, naked access / `friend` overuse, wrong algorithm, class invariant violation, uncaught exceptions.
- **OO Class Scope (Binder)** -> Missing/wrong associations, inheritance loops, wrong feature inherited, broken multiple inheritance, non-method public interface access, implicit class-to-class coupling, unused objects, oversized method interfaces, broken constructors.
- **Stateful Web / eCommerce Workflows (Vijayaraghavan)** -> Probe all 18 failure areas: Performance, Reliability, Software upgrades, UI usability, Maintainability, Conformance, Stability, Operability, Fault tolerance, Accuracy, Internationalization, Recoverability, Capacity planning, Third-party service failures, Memory leaks, Cross-browser quirks, System security, Client privacy.

### 5.4 Whittaker's Targeted Fault Attacks (`Surface -> Mandatory Attack Tests`)

| System Surface Trigger | Mandatory Fault Attacks to Generate |
|---|---|
| **Inputs & Outputs** | Force **every** defined error message to trigger; force fallback to default values; overflow input buffers. |
| **Data & Computation** | Force data structures to store **too few** (`0`/empty) and **too many** (`capacity + 1`) items; force calculation results to overflow (too large) and underflow (too small). |
| **File System Interface** | Fill filesystem to `100%` capacity during writes; corrupt/damage storage media or input files. |
| **Software / API Interfaces** | Force **every** error-handling branch to execute; force **every** declared exception to fire. |
