---
name: test-case-generator
description: Generates or reviews traceable QA test cases, scenarios, and checklists from specs, user stories, or code (ISTQB, ISO 29119-3, RFC 9110, OWASP API Top 10, company rules). Use for QA test design/review, not writing automated test code.
compatibility: Requires Python 3 for helper scripts; optional packages pymupdf (PDF) and python-docx>=1.1 (DOCX) for binary specification extraction.
---

# Test Case Generator

## Rule Hierarchy (Strict Priority)
1. **Company Guidelines Override Default Template:**
   - **Full Custom Format / Layout:** If the user provides a custom file format (e.g., CSV, Gherkin), custom TMS table columns/schema, custom card template, or formatting rules that rename/omit default ISO headings or required fields, strictly follow them, DO NOT read `references/template-iso29119.md`, and validate with `--custom-format`. Use `examples/sample-output.md` ONLY as a reference for atomicity and observable expected results — never for layout.
   - **Partial Company Overrides Only:** If the user provides only an ID scheme (e.g., `PAY-001`), priority scale, or tone/style guide without altering the card/table layout, fields, or Markdown format, read `references/template-iso29119.md` for the base ISO structure, apply those overrides on top, and validate with the default linter passing `--id-pattern` / `--req-pattern` as needed.
   - **No Company Rules:** If no company rules are given in Mode A (including when the user simply asks for a plain Markdown table without custom columns/schema), read `references/template-iso29119.md`.
2. **Specification Is the Single Source of Truth:** Do not invent business rules, field/column names, limits, status codes, or error messages absent from the specification. Log all ambiguities, gaps, or contradictions under `## Open Questions`. When standard protocol defaults (e.g., provisional RFC 9110 HTTP status codes) are needed to keep expected results observable despite spec gaps, mark them explicitly as provisional with a reference to the corresponding `OQ-XX` item (e.g., `HTTP 422 (or 400 — clarify per OQ-04)`).
3. **Standards & Literature Priority (on rule conflict):**
   `ISTQB CTFL > RFC 9110 > ISO/IEC/IEEE 29119-3 > OWASP API Security Top 10 > Lee Copeland > Glenford Myers > Test Heuristics Cheat Sheet > HTSM`.
4. **Fail Gracefully on Missing Input:** If no specification, feature details, or source code are provided (e.g., a vague one-line request), stop and ask for: target scope, user roles, input constraints, and acceptance criteria before generating testware. When only source code is provided without a business specification, treat the code as a valid input for White-Box and defensive testing: list the observed/inferred behaviors under `## Extracted Requirements` with IDs (`REQ-01`, `REQ-02`, ...) explicitly tagged `[Inferred from code — verify per OQ-XX]` (so traceability and automated validation work without presenting inferred behavior as an authoritative business requirement), and log the missing business specification plus behavioral questions under `## Open Questions`, noting that White-Box alone cannot detect defects of omission.

## Context Routing (Progressive Disclosure)
> Resolve all skill paths (`references/...`, `examples/...`) relative to this skill's directory (`<skill_dir>/...`).

Read reference files selectively based on the task:
- **Always read:** `references/test-design-core.md` and `references/heuristics-general.md`.
- **Conditional (Template):** Read `references/template-iso29119.md` ONLY when generating test cases/suites (cards, plain Markdown table, or Exploratory Session Sheet) AND no full custom company format/layout was provided (read it when only partial overrides like an ID scheme or style guide are given per Rule 1).
- **Conditional (API / Backend):** Read `references/domain-api-security.md` ONLY if the spec involves HTTP/REST/GraphQL APIs, endpoints, JSON/XML payloads, status codes, auth tokens, or external integrations.
- **Conditional (UI / Client):** Read `references/domain-web-mobile.md` ONLY if the spec involves a web browser UI, responsive layout, or iOS/Android mobile app.
- **Reference Style:** Read `examples/sample-output.md` to align tone, atomicity, and expected-result precision.

## Execution Workflow
> Resolve script paths relative to this skill's directory (`<skill_dir>/scripts/...`). Use `python3` on macOS/Linux, or `py` / `python` on Windows.

### Mode A: Generate Test Cases / Test Scenarios (Default)
1. **Ingest Specification:** If the user passes a `.pdf` or `.docx` file path (spec or company guidelines), first run:
   `python3 "<skill_dir>/scripts/extract_spec.py" --input "<path_to_file>" --output "_work/<role>_<file_stem>_extracted.md"` (use a role prefix such as `spec_` or `guidelines_` to avoid filename collisions).
   If extraction fails (e.g., missing `pymupdf`/`python-docx` or scanned PDF requiring OCR), report the exact error to the user and stop rather than reading raw binary files. Otherwise read the extracted file in logical sections. After finishing, remove only the temporary `*_extracted.md` file(s) created by this skill (and remove `_work/` only if it was created by this skill and is now empty).
2. **Decompose Requirements:** Extract atomic testable requirements and assign IDs (`REQ-01`, `REQ-02`, ...). If the input specification already uses native IDs (e.g., `FR-01`, `US-104`) and company guidelines do not mandate another ID scheme, either map them as `REQ-01 (FR-01)` or preserve the native IDs and pass `--req-pattern "<regex>"` to `validate_cases.py`. When only source code is provided without a specification, assign `REQ-01`, `REQ-02`, ... to the observed behaviors tagged `[Inferred from code — verify per OQ-XX]` per Rule 4.
3. **Audit Requirements:** Using `references/heuristics-general.md`, list missing constraints, edge cases, and contradictions in `## Open Questions`.
4. **Select Techniques:** Map each `REQ-ID` to explicit techniques from `references/test-design-core.md` (Black-Box: EP, BVA, Decision Table, State Transition, Pairwise, Domain Analysis, Use Case; White-Box if code is provided: Branch/Condition, Basis Path, Data Flow; Experience/Collaboration-based: Error Guessing, Defect Taxonomies, BDD/ATDD) and applicable domain checks.
5. **Draft Test Cases:** Save the generated suite to a file (Markdown `test_cases_<feature>.md` by default, or the format required by company rules; do not silently overwrite an existing file — ask or add a suffix). If the user explicitly requests chat-only output (and it is not an ISO `6.2` Exploratory Session Sheet), write the draft to a temporary file in `_work/` (matching the target extension, e.g., `.md`/`.csv`/`.feature`), run Step 6 validation, remove the temporary file (and remove `_work/` only if it was created by this skill and is now empty), and then output the validated result in chat. Write output in English by default; if the user prompts in another language (or asks for localized prose), match the user's prompt language for descriptive text while keeping default ISO headings (`## Extracted Requirements`, `## Open Questions`), card field labels (`Traceability`, `Technique`, `Priority`, `Preconditions`, `Steps` / `Inputs`, `Expected Result`), and compact table column headers (`TC ID`, `Traceability`, `Technique`, `Priority`, `Preconditions`, `Steps` / `Inputs`, `Expected Result` / `Expected Results`) in English so Step 6 validation works reliably — unless company rules explicitly require localized labels/schemas, in which case follow those rules and validate with `--custom-format`.
6. **Validate Output:** Run the deterministic linter before presenting the result (skip for Exploratory Session Sheets from ISO `6.2`, where no formal `TC-XXX` cards/tables are produced):
   - Default format: `python3 "<skill_dir>/scripts/validate_cases.py" --file "<output_file.md>"` (optionally pass `--req-pattern "<regex>"` and/or `--id-pattern "<regex>"` when preserving native spec IDs like `FR-01` or custom ID patterns)
   - Custom company format: `python3 "<skill_dir>/scripts/validate_cases.py" --file "<output_file>" --custom-format` (optionally pass `--id-pattern "<regex>"` and `--req-pattern "<regex>"` to match company ID schemes)
   Fix all reported errors (and review warnings) and re-run until validation passes.

### Mode B: Generate Checklist
1. Execute Steps 1–4 from Mode A.
2. Save a concise checklist of independently verifiable checks to `checklist_<feature>.md` by default (do not silently overwrite an existing file — ask or add a suffix; or output directly in chat if the user requests chat-only output), grouped by requirement/risk and preserving `REQ-ID` traceability and `## Open Questions`. When generating a feature/API verification checklist as a compact alternative to full test cases, INCLUDE functional, EP/BVA, negative, and security checks from Steps 1–4 (the restriction in `references/test-design-core.md` §6 against automatable checks applies only to ISTQB `4.4.3` experience-based / exploratory checklists). Do NOT run `validate_cases.py`. After finishing, remove only the temporary `*_extracted.md` file(s) created by this skill (and remove `_work/` only if it was created by this skill and is now empty).

### Mode C: Review Existing Test Cases
1. Read the provided test cases together with the specification (if available; run `extract_spec.py` first if either input is `.pdf` or `.docx`, following the same error-handling rules as Mode A Step 1) and applicable reference files.
2. Audit against: requirement coverage & traceability, technique depth (EP/BVA/negative/security/state transitions), atomicity, observable expected results, and specification gaps.
3. Present structured findings (Critical / High / Medium / Low) with concrete rewrite suggestions. Do NOT run `validate_cases.py`. After finishing, remove only the temporary `*_extracted.md` file(s) created by this skill (and remove `_work/` only if it was created by this skill and is now empty).

## Quality Constraints
- Keep each test case atomic: one independent verification goal per case (never combine multiple invalid inputs in one negative case).
- Every test case must include traceability to at least one requirement ID (`REQ-XX` or company ID) and the applied technique tag (unless strict company guidelines or TMS import schemas omit those fields/columns per Rule 1).
- Every expected result must be observable and verifiable (exact status code, UI state, DB/side-effect, or tolerance). Avoid vague phrases like "works correctly", "behaves as expected", or "no errors".