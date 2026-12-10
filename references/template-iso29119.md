# ISO/IEC/IEEE 29119-3 Default Test Specification & Traceability Reference

> Default test model, coverage item, test case, test suite (procedure), test data, test environment, and traceability templates when the specification or customer defines no custom format. Sources: ISO/IEC/IEEE 29119-3:2021(E) (`5.2`, `8.2–8.6`, `Annexes H–K, T`) and ISTQB CTFL v4.0.1 (`1.4.4 Traceability`).

## 1. Profile Selection, Derivation Pipeline & Spec Triggers

### 1.1 Format & Profile Selection Rules

| Specification / Project Trigger | Required ISO 29119-3 Profile & Outputs |
|---|---|
| Customer or specification defines no custom test case/suite format | Apply the default ISO/IEC/IEEE 29119-3 templates in **Sections 4–7**. |
| Regulated, safety/mission-critical, contractual, or formal waterfall system | Apply **Formal (Traditional) Profile**: Common Metadata Header (`4.1`, including `Extracted Requirements` & `Open Questions`) + Test Model Spec (`4.2`) + Coverage Items (`5.1`) + Individual or Tabular Test Cases (`5.2` / `5.3`) + Formal Test Procedures & Log (`6.1`) + Test Data Reqs (`7.1`) + Environment Reqs (`7.2`). |
| Agile iteration, backlog item, or exploratory testing charter | Apply **Lightweight (Agile) Profile**: `Extracted Requirements` + `Open Questions` (`4.1`) + Living High-Level Test Model (`4.2`) + Minimized Coverage Matrix (`5.1`) + Card Cases (`5.2`), Tabular Cases (`5.3`), OR Exploratory Session Sheet (`6.2`) + Anonymized Data Rules (`7.1`). |
| Environment properties already fully defined in Test Plan or Org Practices | Omit standalone Test Environment section and cite authoritative document (`8.6.1`). |

### 1.2 4-Stage Test Design Pipeline (`Annex T`, `8.2–8.4`)

`Test Basis (Reqs / Risks / Code) -> [1] Test Model (8.2) -> [2] Test Coverage Items (8.3.2) -> [3] Test Cases (8.3.3) -> [4] Test Procedures (8.4) + Data/Env Reqs (8.5–8.6)`

1. **Construct or Reference Test Model (`8.2`, `Annex T`)**: Reuse existing development artifacts (source code, state diagram) or build a cohesive Test Model (equivalence classes, boundary sets, decision table, state-transition diagram, classification tree, CFG). *Do NOT split into redundant 1:1 "test conditions" (`Annex T`); atomic `Extracted Requirements (REQ-XX)` fulfill ISTQB's Test Condition role while `Test Models` group them structurally.*
2. **Extract Test Coverage Items (`8.3.2`)**: Apply test design technique(s) to the Test Model to list discrete coverage items (e.g., partitions, boundaries, rule columns, state transitions `T1..Tn`).
   - `Coverage item count or volatility makes manual unique IDs impractical -> Replace manual IDs with automated tool-based traceability linking test cases directly to the test model (8.3.2.2).`
3. **Derive Test Cases (`8.3.3`)**:
   - `Test Plan defines < 100% coverage target (e.g., 80%) -> Generate only the subset of test cases needed to meet the target coverage percentage (8.3.3.1).`
   - `Coverage item carries high risk -> Generate multiple / deeper test cases per coverage item (8.3.3.1).`
4. **Assemble Ordered Test Procedures & Support Specs (`8.4–8.6`)**: Sequence test cases into executable Test Procedures with start-up, inter-case state setups, procedure dependencies, teardown, Test Data Requirements, and Test Environment Requirements.

### 1.3 Specification Triggers -> Mandatory Test Design Rules

| Condition / Trigger in Specification | Required Test Case / Procedure Elements (`ISO 29119-3`) |
|---|---|
| Test item exhibits stateful behavior, event history, or locked/guarded transitions (`H.2`, `I.2`) | Build numbered State-Machine Diagram + complete `States x Events` table explicitly marking `State / Null` cells; generate `1` test case per valid transition AND `1` isolated test case per invalid/null transition (e.g., `6` valid + `14` null = `20` cases). |
| Input actions depend on timing or event ordering (`8.3.3.7`) | Number input actions sequentially inside `Inputs` and specify exact timing/sequencing relationships between events. |
| Spec defines quantitative outputs or non-functional SLAs (e.g., response time) (`8.3.3.8`) | Specify expected behavioral metrics and exact acceptable **tolerances** inside `Expected Results`. |
| Outputs are indirect, asynchronous, or persisted (`8.3.3.8`) | Add explicit **result-examination actions** in `Expected Results` (e.g., inspect inactive form field, wait for batch job/printed report, close and restart system to verify stored DB data). |
| Input data comes from files, tables, DBs, memory, or OS environment (`8.3.3.7`) | Reference data explicitly by literal value OR by named source (constant table, transaction file, DB table, terminal message, memory area, OS-passed value); adjust step detail to executor skill. |
| Test case requires prior system state or active UI screen (`8.3.3.6`) | Define explicit `Preconditions` OR cite prerequisite Test Case IDs whose execution establishes that state; if shared setup is factored into a collective header or Test Plan, keep the `Preconditions` field/column in each test case and reference it (e.g., `See shared preconditions` or `—`). |
| Prior test case in a Test Procedure does NOT leave required state for next case (`8.4.6`) | Insert explicit precondition-setup actions between those test cases inside `Ordered Test Cases`. |
| Execution order across test cases may vary or is strict (`8.4.6`) | Explicitly document allowed execution-order variance in `Ordered Test Cases`. |
| Test suite depends on other test suites/procedures (`8.4.7`) | Declare execution relationships (`must execute before`, `concurrently with`, or `subsequent to` target Procedure IDs). |
| Procedure mutates DB, logs, files, or physical apparatus (`8.4.8`) | Define mandatory `Stop and Wrap Up` teardown actions (stop logging, reset DB, power down hardware, remove samples/spillage). |
| Tests rely on live/production data containing sensitive fields (`K.1`, `K.2`, `8.5.3`) | Mandate anonymization/obfuscation stripping critical PII (credit card numbers, addresses, phone numbers) before test execution and prior to production release. |
| Tests mutate shared/reused test data (`8.5.6`, `8.5.7`) | Specify `Resetting Needs` (owner + restore trigger) and post-test `Archiving (A)` or `Disposal (D)` rules; audit data quality against **ISO/IEC 25012** (`accuracy, completeness, consistency, credibility, currentness, accessibility, compliance, confidentiality, efficiency, precision, traceability, understandability, availability, portability, recoverability`). |
| Testing executed as unscripted / time-boxed exploration (`J.1`) | Generate an Exploratory Session Sheet combining charter, start-up, test ideas with status (`PASSED`, `FAILED`, `NOT YET EXECUTED`), and linked Defect/Backlog IDs. |

---

## 2. Bidirectional Traceability & Coverage Governance (`ISTQB 1.4.4` + `ISO 29119-3`)

### 2.1 Traceability Rules (`Trigger -> Required Traceability Action`)

- **Immutable Identifier Rule (`8.2.2`, `8.3.2.2`, `8.3.3.2`, `8.4.2`)**: Never alter or reuse unique IDs of Test Models, Coverage Items, Test Cases, or Test Procedures during their lifetime.
- **Full Bidirectional Chain (`1.4.4` + `8.2.7`, `8.3.2.5`, `8.3.3.5`)**: Maintain bidirectional links across:
  `Test Basis Element (Req / Story / Risk) <-> Test Model <-> Coverage Item <-> Test Case <-> Test Procedure <-> Test Result / Log <-> Defect`
- `Test basis defines measurable coverage criteria -> Compute coverage KPIs via traceability links: (exercised coverage items / total identified coverage items) * 100%.`
- `Requirement coverage verification required -> Trace Test Cases <-> Requirements to prove every in-scope requirement is covered by >= 1 test case.`
- `Release readiness or risk sign-off required -> Trace Test Results <-> Risk Register entries to quantify residual risk in the test object.`
- `Requirement change, spec edit, or defect fix occurs -> Query traceability matrix to execute Impact Analysis and select affected regression and confirmation test cases.`
- `Formal audit, IT governance, or stakeholder progress/completion reporting required -> Aggregate execution status per Test Basis Element in Progress and Completion Reports to communicate product quality, process capability, and progress vs. business goals.`

### 2.2 Default Bidirectional Traceability Matrix Template

| Test Basis / Req ID | Risk ID / Level | Test Model ID (`8.2.7`) | Coverage Item ID (`8.3.2.5`) | Test Case ID (`8.3.3.5`) | Test Procedure ID (`8.4.2`) | Execution Result | Defect ID |
|---|---|---|---|---|---|---|---|
| `REQ-01` | `RISK-01 (High)` | `TM-001` | `CI-001` | `TC-001` | `TP-001` | `PASS / FAIL / BLOCKED` | `DEF-xxx` / `--` |

---

## 3. Step-by-Step State-Transition Derivation Algorithm (`Annex H.2` & `I.2`)

Use when specifications define device controls, workflows, or entities with discrete states and valid/invalid transitions (`All Transitions` coverage):

1. **Assign Numbered States, Events & Guards (`H.2`)**:
   - Enumerate all states (`S1, S2, ..., Sn`), input/trigger events (e.g., `P 'Lock'`, `P 'Open'`, `P 'Forward'`, `P 'Stop'`, `P 'Backward'`), sensor/guard invariants, and resulting outputs/actions.
2. **Tabulate Valid Transition Coverage Items (`I.2`)**:
   - Assign one Coverage Item ID (`T1..Tk`) per valid transition:
     `| Coverage Item | Starting State | Input | Expected Output | End State |`
3. **Build Complete `States x Events` Matrix to Expose Null Transitions (`I.2`)**:
   - Rows = all states (`S1..Sn`); Columns = all events (`E1..Em`).
   - Populate valid intersections with `End State / Output`.
   - Populate every remaining intersection with `Current State / Null` (invalid/no-op transition).
4. **Generate Isolated Valid & Null Test Cases (`I.2`)**:
   - Create `1` test case per valid transition (`T1..Tk`).
   - Create `1` separate test case per `State / Null` cell (exercising **only one** invalid transition per test case to prevent defect masking).
   - Total test cases = `|valid transitions| + |null cells|` (e.g., `6` valid + `14` null = `20` test cases in the `Lid Operation Model`).

---

## 4. Document Metadata & Test Model Templates (`Clauses 5.2 & 8.2`)

### 4.1 Common Information Elements Header (`Clause 5.2`)

Use at the top of a full ISO 29119-3 test specification package:

```markdown
# Test Specification: <System / Feature Name>

- **Unique Identifier**: `<DOC-ID>` | **Version**: `<vX.Y>` | **Issue Date**: `<YYYY-MM-DD>` | **Doc Status**: `<draft | reviewed | corrected | final>`
- **Lifecycle Status**: `<not yet started | in design | in review | approved>`
- **Issuing Organization & Authors**: `<Org / Team — Author Name(s)>`
- **Approval Authority**: `<Approver Name(s) / Role(s), Reviewers, Managers>`

## Introduction
<Context and structure of this test specification.>

## Scope
- **Inclusions**: <Covered subsystems, features, test levels, test types>
- **Exclusions**: <Explicitly out-of-scope items>
- **Assumptions & Limitations**: <Constraints, dependencies, environment limits>

## Change History
| Version | Unique ID | Description of Changes | Author & Role | Reason for Change |
|---|---|---|---|---|
| `0.1` | `<DOC-ID-0.1>` | Initial draft | `<Name (QA)>` | Baseline specification |

## References
- **Internal References**: <Test Plan, Policies, Procedures, Repos, Source Data>
- **External References**: <Customer Specs, Regulations, Standards>

## Glossary
| Term / Acronym | Definition |
|---|---|
| `<TERM>` | `<Concise canonical definition or link to org glossary>` |

## Extracted Requirements
- **REQ-01:** `<Atomic testable requirement from specification>`
- **REQ-02:** `<Atomic testable requirement from specification>`

## Open Questions
- **OQ-01:** `<Ambiguity, missing bound/status code, or contradiction logged from specification>`
```
(Keep `## Extracted Requirements` and `## Open Questions` in English for default ISO validation unless custom company rules apply.)

### 4.2 Test Model Specification Template (`Clause 8.2` & `Annex H`)

```markdown
## Test Model: <TM-ID> — <Model Name>
- **Unique Identifier**: `<TM-ID>`
- **Maps to Requirement / Artifact (`Traceability`)**: `<REQ-IDs / Source Module / User Story IDs>`
- **Priority**: `<1..N / High|Medium|Low>`
- **Objective**: `<Particular behavioral/coverage focus of this model>`
- **Test Strategy Extract**:
  - **Technique**: `<EP | BVA | Decision Table | State Transition | Pairwise | Classification Tree | CFG>`
  - **Completion Criterion**: `<e.g., 100% Valid Transitions | 100% All Transitions | 80% EP>`
  - **Execution Mode**: `<Manual | Automated | Manual & Automated>`

### Model Definition
<Insert State Diagram / State Table / Decision Table / Classification Tree / Equivalence Partition Table / Code Ref>
```

---

## 5. Default Test Case & Coverage Item Templates (`Clause 8.3` & `Annex I`)

### 5.1 Test Coverage Items Table (`Clause 8.3.2` & `Annex I.2`)

| Coverage Item ID (`8.3.2.2`) | Parent Test Model (`8.3.2.5`) | Description (`8.3.2.3`) | Partition / Transition Type | Priority (`8.3.2.4`) |
|---|---|---|---|---|
| `CI-001` (`T1`) | `TM-001` | `S1 --[P 'Lock']--> S2 / Lid locked` | `Valid transition` | `1` |
| `CI-007` (`N1`) | `TM-001` | `S1 --[P 'Forward']--> S1 / Null` | `Invalid (null) transition` | `2` |

**Minimized Coverage Matrix (`Annex I.1` — Agile / Classification Tree)**: Map test cases (`rows`) against coverage items (`columns`, marked `X`) using a minimized set matching test-plan risk coverage:

| Test Case ID | `CI-001` (Plan A) | `CI-002` (Plan B) | `CI-003` (Term 12m) | `CI-004` (No Discount) | `CI-005` (Full Discount) |
|---|---|---|---|---|---|
| `TC-001` | `X` | | `X` | `X` | |
| `TC-002` | | `X` | `X` | | `X` |

### 5.2 Detailed Test Case Template (`Clause 8.3.3` & `Annex I.2`) — Default Card Format

Primary default format for generated test cases (omit ISO clause numbers from field labels in actual output):

```markdown
### <TC-ID>: <Objective / Title>
- **Traceability:** `<REQ-IDs>` (optional: `| Model: <TM-ID> | Coverage Item: <CI-IDs> | Risk: <RISK-ID>`)
- **Technique:** `<Applied test design technique(s)>`
- **Priority:** `<Critical | High | Medium | Low | P1..P4>`
- **Preconditions:** `<Required system/env state, seed data ref, active screen, OR prerequisite TC-IDs>`
- **Steps:** (or **Inputs:** per ISO `8.3.3.7`)
  1. `<Action / Event 1 + literal value or named data ref + timing/order constraint>`
  2. `<Action / Event 2 ...>`
- **Expected Result:** (or **Expected Results:** per ISO `8.3.3.8`)
  - `<Exact observable outputs/behavior with ±tolerances & SLA bounds; include indirect verification actions if outputs are async/persisted>`
```

### 5.3 Compact Tabular Test Case Suite Template (`Clause 8.3.1 NOTE`)

Use for Agile/bulk suites or when the user explicitly requests a Markdown table (omit ISO clause numbers from column headers in actual output, and keep column headers in English for default validation unless custom company rules apply):

| TC ID (`8.3.3.2`) | Priority (`8.3.3.4`) | Traceability (`8.3.3.5`) | Technique | Objective (`8.3.3.3`) | Preconditions (`8.3.3.6`) | Inputs & Timing (`8.3.3.7`) | Expected Results, Tolerances & Examination (`8.3.3.8`) |
|---|---|---|---|---|---|---|---|
| `TC-001` | `P1` | `REQ-01 / TM-01 / T1` | `State Transition (Valid)` | Verify valid state transition on lock | Apparatus stopped; lid open | `1.` Press `Lock` within `<2s` idle | Lid locks (`state=S2`); conveyor remains stopped; status LED green |
| `TC-002` | `P2` | `REQ-01 / TM-01 / N1` | `State Transition (Invalid)` | Reject forward start while lid unlocked | Apparatus stopped; lid open | `1.` Press `Forward` | Transition blocked (`Null`); state stays `S1`; conveyor stationary |

---

## 6. Default Test Suite / Test Procedure Templates (`Clause 8.4` & `Annex J`)

### 6.1 Formal Test Procedure & Execution Log (`Clause 8.4` & `Annex J.2`)

```markdown
## Test Procedure: <TP-ID> — <Objective>
- **Unique Identifier (`8.4.2`)**: `<TP-ID>` | **Priority (`8.4.4`)**: `<1..N>` | **Est. Duration**: `<e.g., 20 min>`
- **Objective (`8.4.3`)**: `<Focus and scope of this execution sequence>`
- **Relationships to Other Procedures (`8.4.7`)**: `<None | Run after TP-x | Concurrent with TP-y | Before TP-z>`
- **Order Variance (`8.4.6`)**: `<Strict sequential | Independent cases may reorder>`
- **Start Up (`8.4.5`)**: `<Initial environment/hardware/DB setup establishing preconditions for step 1>`

### Test Log Header
- **Date**: `<YYYY-MM-DD>` | **Tester Initials**: `<__>` | **Test Item / Build**: `<vX.Y.Z>` | **Overall**: `<OK / Not OK>` | **Comments**: `<__>`

### Ordered Test Cases (`8.4.6`)
| Seq | Test Case ID | Intermediate Precondition Setup | Activities (Inputs) | Examination of Result | Actual Results | Test Result |
|---|---|---|---|---|---|---|
| `1` | `TC-001` | `--` (covered by Start Up) | `<Execute TC-001 steps>` | `<Inspect display / log / DB>` | `<Recorded actual>` | `PASS / FAIL` |
| `2` | `TC-002` | `<Reset state if TC-001 mutated it>` | `<Execute TC-002 steps>` | `<Inspect display / log / DB>` | `<Recorded actual>` | `PASS / FAIL` |

### Stop and Wrap Up (`8.4.8`)
- `<Stop execution logging; reset test database to baseline; power down apparatus / clean up artifacts>`
```

### 6.2 Lightweight Agile Exploratory Session Sheet (`Annex J.1`)

```markdown
## Exploratory Session Sheet: <SES-ID>
- **Session Sheet ID**: `<SES-ID>` | **Priority**: `<1..N>` | **Tester Name**: `<Name>`
- **Backlog Item #**: `<BI-ID>` | **Sprint #**: `<N>` | **Date**: `<YYYY-MM-DD>` | **Duration**: `<e.g., 90 min>` | **Build #**: `<X.Y.Z>`
- **Charter**: `<Test <feature/flow> from persona <role>; all fields & controls in scope must be operational>`
- **Start-up Steps**: `<Login / seed preconditions>`

### Test Ideas & Execution Results
1. `<Test idea / partition / boundary / combo>` — `<PASSED | FAILED (see Defects) | NOT YET EXECUTED (deferred)>`
2. `<Cancellation / abort mid-flow>` — `<PASSED | FAILED | NOT YET EXECUTED>`
3. `<Positive & negative BVA + EP values across all fields>` — `<PASSED | FAILED | NOT YET EXECUTED>`
4. `<Repeated actions / reliability / design conformance>` — `<PASSED | FAILED | NOT YET EXECUTED>`

### Defects
- `<DEF-ID / Backlog comment ref + short symptom>`
```

---

## 7. Test Data & Test Environment Templates (`Clauses 8.5–8.6` & `Annex K`)

### 7.1 Test Data Requirements Table (`Clause 8.5` & `Annex K.2`)

| Data Req ID (`8.5.2`) | Description, Values & Anonymization (`8.5.3`) | Responsibility (`8.5.4`) | Period Needed (`8.5.5`) | Resetting Needs (`8.5.6`) | Archive (`A`) / Dispose (`D`) (`8.5.7`) |
|---|---|---|---|---|---|
| `DBR-01` | Full prod DB migration with all PII (credit cards, addresses, phones) obfuscated/scrambled (`K.1`, `K.2`) | `IT / QA Ops` | `<Single or multiple windows>` | `Yes (restore baseline on request)` | `A` |
| `DBR-02` | `>= 10` customer records with complete mandatory attributes; boundary sample IDs (`"1"`, `"314"`) | `QA / Data Owner` | `<Single or multiple windows>` | `N/A` | `D` |

### 7.2 Test Environment Requirements (`Clause 8.6`)

`Env fully defined in Test Plan or Org Practices -> Reference external source and omit table.` Otherwise populate:

| Env Req ID | Component / Layer | Required Configuration / Version / Capacity | Period Needed (`8.6.6`) | Virtualization / Stubs / Owner |
|---|---|---|---|---|
| `ENV-01` | `<App Server / DB / Browser / Device / Network>` | `<Exact OS, runtime, DB engine, latency/bandwidth profile>` | `<Single or multiple windows>` | `<Live / Stub / Simulator — Owner>` |
