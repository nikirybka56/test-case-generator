# Core Test Design Reference

> Source precedence: **ISTQB CTFL > ISO/IEC/IEEE 29119-3 > Copeland > Myers**. Random-input testing has the lowest defect-detection yield and MUST NOT be used as a design strategy. Combine Black-Box, Experience/Collaboration-Based, and White-Box techniques.

## 1. Test Process, Traceability & Maintenance

### Work Products & Traceability

| Test Phase Trigger | Mandatory Output Testware |
|---|---|
| Test planning | Test plan, schedule, risk register (likelihood, impact, mitigation), entry criteria, exit criteria |
| Test analysis | Prioritized test conditions (e.g., acceptance criteria); defect reports for test-basis ambiguities/omissions |
| Test design | Prioritized test cases, test charters, coverage items, test data requirements, test environment requirements |
| Test implementation | Test procedures, manual/automated scripts, test suites, test data, execution schedule, stubs/drivers/simulators/service virtualizations |
| Monitoring / completion | Test logs, defect reports, progress/completion reports, control directives, lessons learned, improvement items |

- **Bidirectional Traceability**: Link `Test Basis Element <-> Test Condition <-> Coverage Item <-> Test Case <-> Risk <-> Execution Result <-> Defect` (strictly enforced when requirements fluctuate).
- **Pipeline Alignment (ISTQB vs. ISO 29119-3:2021 Annex T)**: In this skill, atomic `Extracted Requirements (REQ-XX)` fulfill the role of ISTQB `Test Conditions`, while `Test Models (TM-XX)` group them structurally (EP, BVA, Decision Table, State Machine) without creating redundant 1:1 "test condition" layers.
- **Coverage KPI**: `(exercised coverage items / total identified coverage items) * 100%`.
- **Impact & Risk Audits**: On requirement changes or fixes, query traceability for Impact Analysis to select affected regression/confirmation tests; trace results to the risk register to quantify residual risk.
- **Confirmation Testing**: Under tight time/budget, re-run exact reproduction steps and verify failure disappears. Standard/high risk: re-run ALL previously failing tests AND add tests covering every code/logic change introduced by the fix.
- **Regression Testing**: On feature additions, fixes, or environment changes, run Impact Analysis first -> regress modified component, sibling components, connected external systems, target env, and previously resolved bugs (verify old bugs do not reappear and source-to-binary parity); automate early in CI.

## 2. Test Levels, Types & ISO/IEC 25010 Triggers

### Test Level Routing Matrix

Differentiate levels by **Test Object**, **Test Objectives**, **Test Basis**, **Target Defects/Failures**, and **Approach/Responsibilities** to prevent duplicate coverage:

| Specification Scope / Test Object | Target Test Level | Required Test Cases & Environment Rules |
|---|---|---|
| Isolated module, class, or function | **Component (Unit)** | Test internal logic in isolation using unit frameworks, stubs, drivers, or test harnesses. |
| Interfaces & data flow between components | **Component Integration** | Test inter-component contracts/interfaces aligned to integration order (bottom-up, top-down, big-bang). |
| Complete E2E workflows & system qualities | **System** | Test full functional E2E tasks and non-functional qualities in a representative env (subsystems may be simulated). |
| External APIs, 3rd-party services, cross-system feeds | **System Integration** | Test external interfaces and contracts in an env matching production topology. |
| Business readiness, user workflows, SLA/legal sign-off | **Acceptance** | Validate business fitness across **UAT**, **Operational**, **Contractual**, **Regulatory**, **Alpha**, or **Beta**. |

### Test Types & Quality Characteristics

- **Functional** (`"what"`): Verify completeness, correctness, and appropriateness (suitability, accuracy). **Black-Box**: derive strictly from behavioral specs (survives code refactoring if behavior holds). **White-Box**: derive from code, architecture, CFG, or data flows (after design/code exists; **cannot detect defects of omission** — always pair with Black-Box). **Non-Functional** (`"how well"`): attach quality constraints to functional sequences; start early (reviews/unit tests).

| ISO/IEC 25010:2023 Non-Functional Characteristic *(Functional suitability covered above; 9 total)* | Specification Trigger -> Non-Functional Test Focus |
|---|---|
| **Performance efficiency** | Latency, throughput, or resource SLAs -> Measure time behavior, resource utilization, and capacity under target load. |
| **Compatibility** | Multi-browser/OS/hardware/co-existing apps -> Verify coexistence and interoperability across target matrix. |
| **Interaction capability (Usability)** | User-facing UI/UX or accessibility -> Test appropriateness recognizability, learnability, operability, user error protection, user engagement, inclusivity, user assistance, and self-descriptiveness (e.g., WCAG / Nielsen's 10 heuristics). |
| **Reliability** | Uptime, error recovery, fault tolerance SLAs -> Test faultlessness, availability, fault tolerance, and crash/outage recoverability. |
| **Security** | AuthN, AuthZ, encryption, untrusted inputs -> Test confidentiality, integrity, non-repudiation, accountability, authenticity, and resistance across access boundaries and abuse paths. |
| **Maintainability** | Modularity, configurability, diagnostics -> Verify modularity, reusability, analysability, modifiability, and testability. |
| **Flexibility (Portability)** | Multi-platform deploy, scaling, install/upgrade, migration -> Verify adaptability, scalability, installability, and replaceability. |
| **Safety** | Mission/safety-critical hazards -> Enforce strictest coverage (e.g., 100% All Transitions), operational constraint, risk identification, fail-safe, hazard warning, and safe integration. |

## 3. Master Strategy & Technique Selection

Apply **Black-Box** techniques first per spec structure, add **Experience-Based** / **Collaboration-Based** tests, then audit code with **White-Box** logic coverage. When specs define interacting input conditions, follow **Myers 5-Step Sequence**: (1) Cause-Effect Graphing -> Decision Table; (2) Input & Output BVA (blended into step 1 cases); (3) EP partition audit; (4) Error Guessing; (5) White-Box Logic Audit.

| Specification Context / Trigger | Primary Technique(s) | Secondary / Complementary |
|---|---|---|
| Single input ranges, discrete counts, or fixed sets | **Equivalence Partitioning (EP)** | BVA |
| Numeric/length limits, precision steps, or computed min/max bounds | **Boundary Value Analysis (BVA)** | EP |
| Stateless business rules with simultaneous condition combinations | **Decision Table** / **Cause-Effect Graphing** | BVA (range conditions / blending) |
| `>= 3` independent multi-value variables (combinatorial explosion) | **Pairwise Testing** (OA / Allpairs) | Manual high-risk / catastrophic `3+`-way |
| Stateful entity behavior, event sequencing, timers, or lifecycles | **State-Transition Testing** | Decision Table (complex guards) |
| Multiple interacting variables with coupled inequalities | **Domain Analysis (`1x1`)** | EP / BVA |
| Actor-driven E2E transactions (main flow, extensions, SLAs) | **Use Case Testing** | EP, BVA, Domain Matrix, Fault Injection |
| Source code branches, compound predicates, or loops (white-box) | **Control Flow / Basis Path** (Statement, Branch, Multiple-Condition) | Bounded Loop Testing |
| Variable lifecycles, scopes, pointers, or uninitialized paths | **Data Flow Testing** | Control Flow Testing |
| Missing/vague spec, time pressure, or high defect history | **Error Guessing**, **Exploratory**, **Checklists**, **Defect Taxonomies** | Spec-driven techniques above |
| Agile user stories / collaborative requirements refinement | **3 C's / INVEST**, **BDD/Rule AC**, **ATDD** | EP, BVA |

## 4. Black-Box & Combinatorial Techniques

### 4.1 Equivalence Partitioning (EP)

- **Scope (ISTQB baseline + Copeland interface scoping)**: Partition inputs, outputs, and config/time/interface params into non-overlapping, non-empty sets processed identically. Identify **BOTH valid and invalid partitions** (rejected, ignored, or undefined). `100% EP Coverage = (exercised valid + invalid partitions / total identified partitions) * 100%`. Omit invalid-input execution only at internal module boundaries governed by explicit **Design-by-Contract** preconditions (test invalid inputs at public/defensive boundaries; flag unspecified interfaces as high-risk).
- **Combination & Output Rules**: Multi-parameter minimum = **Each Choice** (`>= 1` time per partition per set). Pack uncovered valid classes greedily into minimal multi-field tests. **Strict Invalid Isolation**: NEVER combine multiple invalid values in one test case (errors mask/cancel); pair `1` invalid class with valid values for all other fields. Partition outputs too, and create separate tests for every disjoint input class yielding the same output. Split valid classes whenever sub-ranges or implicit defaults alter internal processing.

| Specification Condition / Trigger | Required Partitions & Test Cases |
|---|---|
| Continuous numeric range `[min, max]` | `1` valid (`min <= x <= max`); `1` invalid below (`< min`); `1` invalid above (`> max`). |
| Discrete integer range `[min..max]` | `1` valid int (`min..max`); `< min`; `> max`; `1` non-integer (e.g., `2.5`, `3.14159`); `1` non-numeric/special string (if defensive). |
| Count / cardinality `[min_n..max_n]` | `1` valid (`min_n..max_n`); `2` invalid (`< min_n` e.g. `0`, `> max_n`). |
| Single fixed value or "must-be" constraint | `1` valid (satisfies rule); `>= 1` invalid (violates rule). |
| Small enum (`<= 10`) OR distinct handling per member | `k` valid cases (`1` per member `v1..vk`); `>= 1` invalid non-member. |
| Large homogeneous enum (`> 10`, e.g., 50 states) | Risk-based sample across structural patterns (1-, 2-, 3-, 4-, 5-char items); `>= 1` invalid non-member. |
| Input constrained by UI widget (radio, dropdown) | Valid selections via UI; test invalid values at backend/API boundary bypassing UI. |
| Free-text expecting keywords (`"Buy"`/`"Sell"`) | Valid tokens, invalid tokens, case-sensitivity variants (`"buy"`, `"bUy"`, `"BUY"` — flag undefined spec). |

### 4.2 Boundary Value Analysis (BVA)

- **Precondition & Pre-Design Audit**: Apply BVA **ONLY to ordered partitions** (where all elements between two members belong to the partition). Flag overlapping adjacent bounds (`0–16`, `16–18`) as spec defects; flag omitted outer bounds (`< 0`, `> max`) without guessing; deduplicate points shared across adjacent partitions. Target relational defects (`>` vs `>=`, `<` vs `<=`).
- **2-Value vs. 3-Value BVA (ISTQB CTFL v4.0.1)**: Standard/low-risk bound -> **2-Value BVA**: per boundary value, test `{boundary, closest neighbor in adjacent partition}` (e.g., partition edge `x <= 10 | x >= 11` has boundaries `10` & `11` -> `{10, 11}`); `Coverage = (exercised unique 2-value items / total unique 2-value items) * 100%`. High-risk / strict relational bound -> **3-Value BVA**: per boundary value, test `{boundary - u, boundary, boundary + u}` (e.g., single boundary `10` -> `{9, 10, 11}`; full partition edge `x <= 10 | x >= 11` has boundaries `10` & `11` -> `{9, 10, 11} U {10, 11, 12} = {9, 10, 11, 12}`) to catch equality mutations (`x == 10` vs `x <= 10`); `Coverage = (exercised unique 3-value items / total unique 3-value items) * 100%`.
- **Multi-Field Boundary Strategy**: For `n <= 3` independent bounded fields `[min_i, max_i]`, you may generate `2^n` valid corners and single-off-boundary invalid cases. For `n > 3` (to avoid exponential explosion), hold non-target fields at nominal valid (`In`) values (`4n + 1` or `6n + 1` strategy) or combine boundary values via Pairwise testing.

| Boundary Domain / Trigger | Unit (`u`) / Rule | Required Boundary Test Points |
|---|---|---|
| Integer / decimal / step `[min..max]` | `u = 1`, `0.01`, or step `s` | **2-Value**: `{min - u, min, max, max + u}`. **3-Value (ISTQB CTFL v4.0.1)** around both adjacent partition bounds: `{min - 2u, min - u, min, min + u}` and `{max - u, max, max + u, max + 2u}` (deduplicated). |
| String / field length `[L_min..L_max]` | `u = 1` char | **2-Value**: `{0, L_min - 1 (if L_min > 1), L_min, L_max, L_max + 1}`. **3-Value (ISTQB CTFL v4.0.1, deduplicated & `>= 0`)**: `{0, 1, L_min - 2, L_min - 1, L_min, L_min + 1, L_max - 1, L_max, L_max + 1, L_max + 2}`. |
| Character class (`0–9`, `A–Z`) | Codepoint step | Valid bounds (`'0'`, `'9'`), adjacent invalid (`'/'`, `':'`), negative sign, alpha/special/nonprinting chars. |
| Dynamic / computed bound `M` | `u = 1` (or type step) | Compute `M` from current state (e.g., `sharesOwned`), test `{M - u, M, M + u}`. |
| Composite formatted ID (e.g., ZIP) | Length + catalog | Structural length/charset bounds (`0, L-1, L, L+1`) AND semantic catalog min/max values. |
| Output range `[out_min, out_max]` | Inverse input design | Engineer inputs forcing exact `{out_min, out_max}`, AND probing `< out_min` and `> out_max`. |
| Output / record / page count | `u = 1` item/line | Output `{0, 1, out_max}` + attempt `out_max + 1`; records `{1, k, k + 1, max}`; page capacity & `+1` overflow. |
| Ordered set / sorted report | First / last element | Place target/corrupt/mismatched records at **1st** and **last** positions; lowest/highest sort keys. |
| Relational inequality (`A + B > C`) | Equality edge | Exact degenerate equality (e.g., `1-2-3` triangle) to catch `>=` vs `>`. |
| Cross-section count (header vs body) | `±1` mismatch | Exact match, `1` too few, `1` too many body records (positioned at 1st and last entries). |
| Aggregate / statistical outputs | Edge distributions | `0` items (div-by-0), all identical (`std dev = 0`), all distinct, partial ties, extreme `0/100` split, empty file, `1`/`max`-char strings. |

### 4.3 Decision Tables & Cause-Effect Graphing

- **Notation & Constraints**: Limited-entry (`T/F`, `-` irrelevant, `N/A` infeasible; `X`/blank actions) or Extended-entry (ranges, EPs, enums). **Cause-Effect Symbols**: `1`/`0`, `Identity`, `NOT (~)`, `OR (V)`, `AND (^)`; Constraints: `E` (at most 1), `I` (at least 1), `O` (exactly 1), `R` (`a=1 => b=1`), `M` (`effect a=1 => effect b=0`).
- **Unified Algorithm (ISTQB > Copeland > Myers)**:
  1. Decompose spec; list Conditions (`C1..Cm` / Causes) and Actions (`A1..An` / Effects & DB transformations). For Cause-Effect, build constrained graph and trace backward from each `Effect = 1`, recording `1`/`0` states of all other Effects.
  2. Enumerate **full un-collapsed columns** (`2^m` for binary) — **always expand pre-collapsed `DC` ("Don't Care") spec rules** first to uncover missing checks/branches.
  3. Audit gaps/contradictions with stakeholders: delete truly infeasible `N/A` columns (ISTQB); for contradictory user-submittable combos (e.g., `Modify` + `Delete`), assign explicit no-op + error diagnostic (Copeland).
  4. **Budget-Only Minimization**: Default = `>= 1` test per remaining feasible column (`100% DT Coverage = exercised feasible / total feasible * 100%`). ONLY if `2^n` exceeds budget: merge `-` columns that do not alter actions or apply risk filtering (ISTQB), or apply Cause-Effect traceback rules (Myers): (a) `OR=1`: never set `>1` input to `1`; (b) `AND=0` (mixed): enumerate ONLY ONE combo for the `1` inputs; (c) `AND=0` (all `0`): enumerate ONLY ONE all-`0` combo.
  5. Transpose `Conditions -> Inputs`, `Actions -> Expected`, `Rule -> Test Case`. **BVA Blending**: never split boundaries inside Cause-Effect graphs; inject BVA values into unconstrained operands, and cover **both low and high ends** of range conditions inside Decision Table rules.

### 4.4 Pairwise Testing (OA & Allpairs)

- **Trigger & Risks**: `>= 3` multi-value parameters where Cartesian product is infeasible. Enforce mutual-exclusion constraints (or convert to negative tests); append manual `3+`-way cases for high-frequency or catastrophic combos.
- **Algorithm A — Orthogonal Arrays (`L_R(V1^C1 V2^C2 ...)`, where `R`=rows, `Vi`=levels, `Ci`=columns)**: (1) List `k` params and cardinalities `v_i`; (2) Select OA with `cols >= k` and capacities `>= v_i` (next larger if exact doesn't exist, e.g., `L4(2^3)`, `L9(3^4)`, `L18(2^1 3^7)`, `L64(8^2 4^3)`); (3) Map choices consistently to `1..v_i` per column; (4) Delete extra columns `> k`; (5) **NEVER delete rows** with unused levels `> v_i` (breaks orthogonality/drops pairs) — replace excess cells with a valid choice (fixed or random); (6) Build `1` test per row.
- **Algorithm B — Allpairs (Greedy Unbalanced)**: (1) Tabulate variables/choices; (2) Enumerate all valid 2-way `(P_i, P_j)` pairs; (3) Greedily add rows maximizing newly covered pairs until 100% covered; (4) Resolve don't-care (`~`) slots via fewest-paired value (default) or high-risk/frequency value.

| Property | Orthogonal Arrays (OA) | Allpairs Algorithm |
|---|---|---|
| Balance & Suite Size | Balanced; larger (e.g., `64` rows for `8*3*6*3*3`; `101` for `100` binary vars) | Unbalanced (`>= 1` per pair); smaller (e.g., `48` rows; `10` for `100` binary vars) |
| Constraints & Tools | Hard manually; requires tools (e.g., `rdExpert`) | Native constraint handling (`Allpairs`, `AETG`) |
| Preferred Trigger | Uniform domain distribution; small/medium parameter counts | Many low-cardinality parameters; tight execution budget |

### 4.5 State-Transition Testing

- **Modeling Rules**: Use Mealy diagrams (`event [guard condition] / action`, instantaneous transitions, black-dot entry, bulls-eye exit; events cover external inputs, internal timers/conditions, or parameterized triggers). **Create a SEPARATE state machine per interacting entity**. Populate `Current State | Event | [Guard] | Action | Next State` across all `States x Events`, explicitly marking invalid/no-op cells (`Action = --`, `Next State = Current` or error), and audit ignored cells for missing reqs. Test cases traverse sequential valid transitions; **Anti-Masking Rule**: exercise **ONLY ONE invalid transition per test case**.

| Coverage Criterion (ISTQB CTFL + Copeland) | Strength | Formula & Required Test Cases |
|---|---|---|
| **All States** | Weakest | `(exercised states / total states) * 100%`; sequences visiting every state `>= 1` time. |
| **All Events** | Weak | Sequences triggering every event `>= 1` time. |
| **Valid Transitions (0-Switch)** | **Standard** | `(exercised valid / total valid) * 100%`; cover every valid transition + True/False `[Guard]` outcomes (*guarantees All States*). |
| **All Transitions** | **Strongest (0-switch; Min for safety-critical)** | `(exercised valid + attempted invalid / total valid + invalid) * 100%`; all valid + attempt every invalid/empty cell (*guarantees All States + Valid Transitions*). |
| **All Paths** | Strongest (valid sequences, acyclic only) | Execute every distinct entry-to-exit valid transition sequence (*does NOT cover invalid transitions*). |
| **Bounded Loop Cycles** | High (`A <-> B` loops) | Execute `1, 2, n` loop repetitions (detect calculation drift, memory leaks, unreleased locks). |

### 4.6 Domain Analysis (`1x1`)

Triggered by coupled multi-variable constraints (e.g., `10*GPA + ACT >= 71, ACT <= 36, GPA <= 4.0`). Targets **Shifted**, **Tilted**, **Missing**, and **Extra** boundary faults.

| Boundary Type | Operators | `On` Point | `Off` Point (`±u`) | `In` / `Out` Points |
|---|---|---|---|---|
| **Closed** | `<=`, `>=`, `=` | Inside (Valid) | Outside (Invalid) | `In` = interior valid; `Out` = exterior invalid |
| **Open** | `<`, `>` | Outside (Invalid) | Inside (Valid) | `In` = interior valid; `Out` = exterior invalid |

- **Algorithm**: (1) Formalize inequalities/equations (`ax + by = c` for `On`, shifted `ax + by = c ± u` for `Off` inside all other bounds); (2) Per relational constraint, test `1 On` + `1 Off` while holding other vars at `In` points; (3) Per strict equality `= target`, test `1 On` (`= target`) + `2 Off` (`target - u`, `target + u`) with others at `In`; (4) Deduplicate overlapping adjacent domain points; (5) Record in Domain Test Matrix (`TC ID | Target Condition | Point Type | X1..Xn | Expected`).

### 4.7 Use Case Testing

Triggered by Cockburn specs (Actors, Preconditions, Trigger, Main Success Scenario, Extensions, Sub-Variations, End Conditions, Response Time SLA). Budget `30–40%` effort to derive omitted inputs via EP/BVA/Domain Matrix. Create `>= 1` test per Main Success Scenario (Success End Conditions), `>= 1` per Extension (Failed End Conditions / unchanged state), `>= 1` per Sub-Variation/channel, and SLA latency assertion. **High-Risk Expansions**: violate bypassable preconditions; run steps out-of-order / bottom-up; execute longest multi-iteration extension loops; always test rare catastrophic flows; inject runtime/environment faults (fault injection proxies, chaos tools, or mock error returns: low memory, disk full, I/O errors, network disconnect, corrupted payload, timeouts, forced API/service errors).

## 5. White-Box Testing (Control Flow & Data Flow)

- **Baseline & Complement Rules**: Apply after design/code exists (or via CFG dry runs in static review). White-box **cannot detect defects of omission** or some data sensitivity (`a / b` when `b == 0`; `y = 2*x` vs `x^2` on `0, 2`) -> always cross-check with Black-Box. Require `Branch Coverage + entry points/exception handlers` for single-condition decisions, and `Multiple-Condition Coverage + entry points/exception handlers` for `>= 2`-condition decisions. When upstream statements modify tested vars (`X = X / A`), back-propagate target conditions to compute initial inputs.

| Level | Criterion | Coverage Rule, Formula & Blind Spots |
|---|---|---|
| `0` | Partial / ad-hoc | Unacceptable; never stop here. |
| `1` | **100% Statement** | `(exercised executable statements / total) * 100%` (use fault injection for handlers). Misses operators (`&&`/`\|\|`), off-by-one bounds, skipped branches, div-by-zero. |
| `2` | **100% Branch** *(ISTQB CTFL v4.0.1; supersedes Decision)* | `(exercised conditional + unconditional branches / total branches) * 100%` (`if/else` T/F, `switch/case` arms, loop entry/exit, unconditional transfers) + every entry point/exception handler. **Subsumes Level 1 (Statement) and Decision Coverage** *(standalone Decision Coverage does NOT subsume Statement Coverage in decision-free code)*. Misses 0-vs-multiple loop iteration bugs, compound sub-condition masking, and unmodified-variable paths. |
| `3` | **100% Condition** | Every atomic boolean sub-expression T/F `>= 1` time + entry points/exception handlers. Does NOT guarantee Branch/Decision (`IF (A & B)` with `(T,F),(F,T)`). |
| `4` | **100% Branch / Condition** *(Decision/Condition)* | Satisfies Level 2 + Level 3. Fails under compiler short-circuit masking (`A && B` with `A=false`, `A \|\| B` with `A=true`). |
| `5` | **100% Multiple Condition** | All feasible atomic condition combos per predicate (accounting for short-circuiting) + entry points/exception handlers. Subsumes Levels 1–4 (when unconditional branches/entry points are covered); misses multi-`if` paths/loops. |
| `6` | **Bounded Loop** | For max loop iterations `m`, execute `0, 1, typical n, m - 1, m, m + 1` times. |
| `7` | **100% Path** | Every complete entry-to-exit path (feasible only for acyclic modules). |

- **McCabe Basis Path Algorithm**: Build CFG (Process Blocks, Decision Points, Junction Points) -> compute Cyclomatic Complexity `C = E - N + 2` (or `p + 1` for binary predicates) -> pick typical non-exception Baseline Path -> iteratively flip 1st, 2nd, ... decisions along Baseline and derived paths to isolate `C` linearly independent paths -> sensitize inputs (guarantees Level 1 + Level 2).
- **Data Flow Lifecycle**: `~` (not exist/out of scope), `d` (defined), `u` (computational or predicate use), `k` (killed/freed/scope exit).
  - **Static Anomaly Matrix**: Valid (`~d, du, ud, uu, uk, kd`); **CRITICAL DEFECT** (`~u` uninitialized read, `ku` use after kill/out-of-scope); **Suspicious/Probable Defect** (`dd` dead store, `dk` defined never used, `~k`/`kk` kill before create/double kill).
  - **Dynamic Data Flow** (`arr[j]`, infeasible paths, or interrupt/multi-priority handlers): (1) Annotate CFG `d/u/k`; (2) Enumerate paths; (3) Cover every reachable `d-u` pair without intermediate redefinition/kill; (4) Audit `switch` missing `default` and arithmetic denominators (`foo / bar` where `bar == 0`).

## 6. Collaboration, Experience-Based & Defect Taxonomies

- **Collaboration-Based**: Audit User Stories via **3 C's** (Card, Conversation, Confirmation) and **INVEST** (Independent, Negotiable, Valuable, Estimable, Small, Testable); halt before design on testability gaps. Acceptance Criteria (`Given / When / Then` BDD or rule lists/tables) must cover positive and negative cases. **ATDD Workflow**: (1) Spec workshop; (2) Derive tests strictly in order **1st Positive -> 2nd Negative -> 3rd Non-functional**; (3) Express as `Preconditions -> Inputs -> Postconditions`; (4) Cover all story characteristics, never exceed scope, never duplicate two tests checking the exact same characteristic.
- **Exploratory (Session-Based)** & **Checklists**: Run fixed time box + Test Charter -> simultaneous design/execution/evaluation -> Test Session Sheets -> debrief. Keep ISTQB `4.4.3` experience-based checklists short with independently verifiable questions; NEVER include automatable checks, entry/exit criteria, or generic items in pure experience-based checklists (exception: when generating a **Mode B Feature/API Verification Checklist** as a compact replacement for formal test cases, DO include functional, EP/BVA, negative, and security checks derived in `Sections 4–5`); prune stale rules and add high-severity defect lessons.
- **Error Guessing & Fault Heuristics**: Probe **6 defect surfaces** (**Input**: valid rejected/wrong/missing params; **Output**: wrong format/result; **Logic**: missing cases/wrong operator; **Computation**: wrong operand/formula; **Interfaces**: param/type mismatch; **Data**: wrong init/type) plus heuristics: numeric `0` input/output, negative count/size; lists `0`, `1`, identical, pre-sorted; binary search/power-of-2 sizes `{1, 2^k - 1, 2^k, 2^k + 1}`; odd vs even parity (median); parser/CLI edge tokens (`100-`, `100.`, `100-10A 42`, `000-0000FF`, blanks, duplicates, misplaced record types); unstated spec assumptions/defaults.
- **Specific Fault Model & Defect Taxonomies (High-Risk / Legacy Systems):** Apply targeted fault attacks (Beizer `1xxx–8xxx`, Kaner/Falk/Nguyen, Binder OO, Vijayaraghavan, Whittaker) and SEI risk triggers from [heuristics-general.md](./heuristics-general.md) (Section 5), prioritizing by `Defect Probability x Business Impact`.

## 7. Prioritization & Test Pyramid Allocation

| Priority Driver | Strategy | Execution Ordering Rule |
|---|---|---|
| Risk register / impact analysis | **Risk-based** | Order highest `(likelihood x impact)` test cases first. |
| Code or model coverage target | **Coverage-based** | Execute test case with highest absolute coverage first. |
| Fast incremental coverage gain | **Additional coverage** | Run highest-coverage test first; pick each next case by max **newly covered** items. |
| Stakeholder feature priority | **Requirements-based** | Trace requirements to test cases; execute highest-priority requirements first. |

- **Overrides**: **Hard Dependency** (`TC_A` requires prerequisite state from lower-priority `TC_B` -> schedule `TC_B` before `TC_A`). **Resource Availability** (align order with restricted tool, environment, or specialist slots).

| Pyramid Layer | Granularity & Isolation | Speed & Volume Allocation |
|---|---|---|
| **Bottom: Unit / Component** | Small scope, high isolation | Fastest; **largest volume** (logic, EP, BVA, branch/condition coverage). |
| **Middle: Service / Integration** | Medium scope, moderate isolation | Moderate speed; test component interactions, API contracts, business rules. |
| **Top: UI / End-to-End** | Coarse scope, low isolation | Slowest; **smallest volume** covering critical E2E user journeys. |
