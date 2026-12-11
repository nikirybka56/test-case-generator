# Test Case Generator

![License](https://img.shields.io/badge/license-MIT-blue)
![Format](https://img.shields.io/badge/format-Agent%20Skill-informational)

An AI Agent Skill that designs, structures, and reviews traceable QA test cases, test scenarios, and verification checklists from specifications, user stories, or source code. Suitable for REST/GraphQL APIs, backend services, web applications, mobile apps (iOS/Android), and general software systems—strictly focused on QA test design and review rather than writing automated test code.

## Features

- **Three QA Workflows:**
  - **Mode A — Generate Test Cases / Scenarios (Default):** Extracts atomic requirements, flags specification gaps, applies formal test design techniques, and produces validated test suites.
  - **Mode B — Generate Verification Checklists:** Produces concise, requirement-traced checklists covering functional, EP/BVA, negative, and security checks.
  - **Mode C — Review Existing Test Cases:** Audits existing testware against specifications and QA standards, returning severity-ranked findings (`Critical` / `High` / `Medium` / `Low`) with concrete rewrite suggestions.
- **Company Guidelines Override & Single Source of Truth:** Custom company formatting rules (CSV, Gherkin, custom TMS schemas, or localized templates) override the default ISO template automatically, while partial overrides (ID schemes, priority scales, style guides) layer cleanly on top. Missing limits, rules, or status codes are never invented—ambiguities and contradictions are logged under `## Open Questions`.
- **Progressive Context Loading:** Always loads core test design techniques and general heuristics, then conditionally reads ISO templates, API/security rules, or web/mobile checklists only when relevant to the task—keeping token usage lean.
- **Binary Spec Ingestion & Deterministic Validation:** Bundles Python helper scripts to extract specifications/guidelines from `.pdf`, `.docx`, `.txt`, and `.md` files and lint generated test cases for duplicate IDs, missing fields, requirement traceability, coverage gaps, and vague expected results.
- **Structured, Traceable Output:** Generates atomic ISO/IEC/IEEE 29119-3 test cases (Markdown cards, compact Markdown tables, or Agile Exploratory Session Sheets) by default, or outputs directly in custom formats (`.md`, `.csv`, `.feature`). Supports both specification-driven (Black-Box) and code-only (White-Box + defensive) inputs.

### Standards & Literature Hierarchy

Grounded in industry standards and classic QA literature. On any rule conflict, higher-priority sources take precedence (while company formatting guidelines always override the default template and the specification remains the single source of truth):

1. **ISTQB CTFL Syllabus** (v4.0.1)
2. **RFC 9110** — HTTP Semantics *(alongside companion HTTP/1.1–3 RFCs 9111–9114, 5789, 6585)*
3. **ISO/IEC/IEEE 29119-3** (2021)
4. **OWASP API Security Top 10** (2023)
5. **Lee Copeland** — *A Practitioner's Guide to Software Test Design*
6. **Glenford J. Myers** — *The Art of Software Testing* (3rd ed.)
7. **Test Heuristics Cheat Sheet**
8. **Heuristic Test Strategy Model** (HTSM v6.3)

## Repository Structure

```text
test-case-generator/
├── SKILL.md                          # Core instructions, rule hierarchy, routing, and workflow metadata
├── references/                       # On-demand QA knowledge bases
│   ├── test-design-core.md           # Black-Box, White-Box, collaboration techniques, ISO 25010, pyramid
│   ├── heuristics-general.md         # Spec gap watchlist, SFDIPOT (HTSM), data attacks, defect taxonomies
│   ├── template-iso29119.md          # Default ISO/IEC/IEEE 29119-3 templates and traceability matrices
│   ├── domain-api-security.md        # HTTP/1.1–3 semantics, preconditions, OWASP API Top 10, API heuristics
│   └── domain-web-mobile.md          # 3-tier web testing, browser/A11y checklists, mobile/device testing
├── scripts/                          # Helper Python scripts
│   ├── extract_spec.py               # Extracts .pdf/.docx/.txt/.md specs & guidelines to clean Markdown
│   └── validate_cases.py             # Deterministic linter for ISO and --custom-format test suites
├── examples/                         # Style and precision benchmarks
│   └── sample-output.md              # Reference example of spec -> traceable atomic test cases
├── LICENSE                           # MIT License
└── README.md                         # Project documentation
```

## Installation & Usage

### Prerequisites

- **Python 3** — required for `scripts/extract_spec.py` and `scripts/validate_cases.py` *(invoked automatically by the agent during spec ingestion and output validation; no manual execution needed)*.
- **Optional packages** — needed only if you pass `.pdf` or `.docx` specifications or company guidelines:

```powershell
# Windows
py -m pip install pymupdf "python-docx>=1.1"
```

```bash
# macOS / Linux
python3 -m pip install pymupdf "python-docx>=1.1"
```

### Installation

#### Option 1: Ask Your AI Agent to Install It

Paste a prompt like the following into your agent chat:

```text
Install the test-case-generator skill from https://github.com/nikirybka56/test-case-generator into your skills directory. Copy only SKILL.md and the references/, scripts/, and examples/ folders (omit README.md, LICENSE, .git/, and .gitignore).
```

#### Option 2: Manual Installation

Clone or download this repository, then copy **only** `SKILL.md` and the `references/`, `scripts/`, and `examples/` directories (excluding `README.md`, `LICENSE`, `.git/`, and `.gitignore`) into a `test-case-generator` folder inside your agent's skills directory.

| Agent | Global Scope (Windows) | Global Scope (macOS / Linux) | Project / Workspace Scope |
| :--- | :--- | :--- | :--- |
| **Google Antigravity**¹ | `%USERPROFILE%\.gemini\config\skills\test-case-generator\` | `~/.gemini/config/skills/test-case-generator/` | `<project-root>/.agents/skills/test-case-generator/` |
| **Claude Code** | `%USERPROFILE%\.claude\skills\test-case-generator\` | `~/.claude/skills/test-case-generator/` | `<project-root>/.claude/skills/test-case-generator/` |
| **OpenAI Codex**² | `%USERPROFILE%\.agents\skills\test-case-generator\` | `~/.agents/skills/test-case-generator/` | `<project-root>/.agents/skills/test-case-generator/` |

*¹ Legacy Antigravity IDE global path (`~/.gemini/antigravity/skills/`) and workspace path (`.agent/skills/`) remain supported, though new installs should use the paths above.*  
*² Older Codex CLI setups may also reference `~/.codex/skills/`.*

**PowerShell example (Windows):**

```powershell
git clone https://github.com/nikirybka56/test-case-generator.git

# Pick the target skills directory for your agent:
$target = "$env:USERPROFILE\.gemini\config\skills\test-case-generator"  # Google Antigravity (global)
# $target = "$env:USERPROFILE\.claude\skills\test-case-generator"       # Claude Code (global)
# $target = "$env:USERPROFILE\.agents\skills\test-case-generator"       # OpenAI Codex (global)

New-Item -ItemType Directory -Force -Path $target | Out-Null
Copy-Item -Path `
  ".\test-case-generator\SKILL.md", `
  ".\test-case-generator\references", `
  ".\test-case-generator\scripts", `
  ".\test-case-generator\examples" `
  -Destination $target -Recurse -Force

# Optional: remove the cloned temporary directory
# Remove-Item -Recurse -Force .\test-case-generator
```

<details>
<summary>Bash / Zsh example (macOS / Linux)</summary>

```bash
git clone https://github.com/nikirybka56/test-case-generator.git

# Pick the target skills directory for your agent:
TARGET="$HOME/.gemini/config/skills/test-case-generator"  # Google Antigravity (global)
# TARGET="$HOME/.claude/skills/test-case-generator"       # Claude Code (global)
# TARGET="$HOME/.agents/skills/test-case-generator"       # OpenAI Codex (global)

mkdir -p "$TARGET"
cp -R \
  ./test-case-generator/SKILL.md \
  ./test-case-generator/references \
  ./test-case-generator/scripts \
  ./test-case-generator/examples \
  "$TARGET/"

# Optional: remove the cloned temporary directory
# rm -rf ./test-case-generator
```

</details>

Restart your agent session (or reload skills) if the newly installed skill is not detected immediately.

### Usage

Most agents activate the skill automatically when your request involves QA test case design, checklist creation, or test suite review. You can also invoke it explicitly:

- **Google Antigravity / Claude Code:** `/test-case-generator`
- **OpenAI Codex:** `$test-case-generator`

**Example prompts:**

- **Generate test cases from a spec (Mode A):**
  > Use `test-case-generator` to generate test cases from `docs/checkout-spec.pdf`.
- **Generate test cases with company formatting rules (Mode A + Custom Format):**
  > Use `test-case-generator` to design test cases for `specs/orders-api.md` following our company template in `docs/qa-guidelines.docx` and export them as CSV.
- **Generate a verification checklist (Mode B):**
  > Use `test-case-generator` to create a QA verification checklist for the user profile screen described in `specs/profile.md`.
- **Review existing test cases (Mode C):**
  > Use `test-case-generator` to review `qa/login-tests.md` against `specs/auth-spec.md` and highlight missing edge cases or traceability gaps.

## Example Output

<details>
<summary>Show example generated test suite (from <code>examples/sample-output.md</code>)</summary>

#### Input Specification Excerpt
> Endpoint `POST /api/v1/orders/{orderId}/promo` applies a promo code to an order in `DRAFT` status.
> Promo code length: 6–12 Latin letters and digits. Discount cannot exceed 50%. Only the order owner can apply a promo code.

#### Extracted Requirements
- **REQ-01:** Applying a valid promo code (6–12 Latin letters/digits) to an order in `DRAFT` status reduces the order total by the discount amount (up to 50%).
- **REQ-02:** Only the order owner can apply a promo code.
- **REQ-03:** A promo code cannot be applied to an order that is not in `DRAFT` status.

#### Open Questions
- **OQ-01:** Can an already applied promo code be replaced with another one, or should the API return a conflict error (e.g., `409 Conflict`)?
- **OQ-02:** Are promo codes case-sensitive (`SALE10` vs. `sale10`)?
- **OQ-03:** If a configured promo code discount exceeds 50%, should it be capped at 50% or rejected with an error?
- **OQ-04:** What exact HTTP status codes and JSON request/response schemas are expected on success and on validation/status errors (e.g., `400` vs. `422`, `409` vs. `422`)?
- **OQ-05:** Which HTTP status code should be returned when attempting to access another user's order: `403 Forbidden` or `404 Not Found` (to hide the existence of the resource)?

---

#### TC-001: Successfully apply a valid promo code of minimum length (6 characters)
- **Traceability:** REQ-01
- **Technique:** Boundary Value Analysis (BVA) + Equivalence Partitioning (EP)
- **Priority:** High
- **Preconditions:** User A is authenticated; User A has order `#101` in `DRAFT` status with a total of `1000.00`; promo code `SALE10` (6 characters, 10% discount) is active.
- **Steps:**
  1. Send `POST /api/v1/orders/101/promo` with User A's token and a request body containing promo code `SALE10` (clarify body format per OQ-04).
- **Expected Result:** HTTP `200 OK` (clarify exact status and request/response schemas per OQ-04); the total of order `#101` in the response and on subsequent order retrieval is reduced by 10% (`900.00`), and promo code `SALE10` is linked to the order.

#### TC-002: Reject a promo code shorter than minimum length (5 characters)
- **Traceability:** REQ-01
- **Technique:** Boundary Value Analysis (BVA - Negative)
- **Priority:** Medium
- **Preconditions:** User A is authenticated; User A has order `#101` in `DRAFT` status with a total of `1000.00`.
- **Steps:**
  1. Send `POST /api/v1/orders/101/promo` with User A's token and promo code `ABC12` (5 characters).
- **Expected Result:** HTTP `422 Unprocessable Content` (or `400 Bad Request` — clarify per OQ-04); the response body contains a promo code length validation error message; order `#101` total remains `1000.00`.

#### TC-003: Attempt to apply a promo code to another user's order (IDOR / BOLA)
- **Traceability:** REQ-02
- **Technique:** OWASP API1:2023 (BOLA)
- **Priority:** High
- **Preconditions:** User B is authenticated; order `#101` belongs to User A and is in `DRAFT` status with a total of `1000.00`.
- **Steps:**
  1. Send `POST /api/v1/orders/101/promo` with User B's token and valid promo code `SALE10`.
- **Expected Result:** HTTP `403 Forbidden` (or `404 Not Found` under a resource-existence masking policy — clarify per OQ-05); the promo code is not applied to order `#101`, and the total remains `1000.00`.

#### TC-004: Attempt to apply a promo code to an order in an invalid status (`PAID`)
- **Traceability:** REQ-03
- **Technique:** State Transition Testing (Invalid Transition)
- **Priority:** High
- **Preconditions:** User A is authenticated; User A's order `#102` is in `PAID` status with a total of `1000.00`.
- **Steps:**
  1. Send `POST /api/v1/orders/102/promo` with User A's token and valid promo code `SALE10`.
- **Expected Result:** HTTP `409 Conflict` (or `422 Unprocessable Content` — clarify per OQ-04); order `#102` status remains `PAID`, and the total is unchanged (`1000.00`).

</details>

See [`examples/sample-output.md`](./examples/sample-output.md) for the full reference file. Compact ISO Markdown tables and custom company output formats (CSV, Gherkin, custom TMS schemas) are also supported.

## License

This project is licensed under the MIT License — see the [`LICENSE`](./LICENSE) file for details.