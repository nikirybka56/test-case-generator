from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from pathlib import Path

DEFAULT_ID_PATTERN = (
    r"TC[-_][A-Za-z0-9](?:[A-Za-z0-9_-]*[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9_-]*[A-Za-z0-9])?)*"
)
DEFAULT_REQ_PATTERN = r"\bREQ-\d+(?:\.\d+)*\b"
DEFAULT_CUSTOM_ID_PATTERN = (
    r"(?<![\w-])(?:TC|TS|TEST|CASE)[-_](?=[A-Za-z0-9_.-]*\d)"
    r"[A-Za-z0-9](?:[A-Za-z0-9_-]*[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9_-]*[A-Za-z0-9])?)*\b"
)
DEFAULT_CUSTOM_REQ_PATTERN = r"\b(?:REQ|US|FR|NFR|BR|STORY|TR)[-_]?\d+(?:\.\d+)*\b"

VAGUE_PATTERNS: list[tuple[str, str]] = [
    (r"\bworks\s+(?:correctly|properly|as\s+expected)\b", "works correctly/as expected"),
    (r"\bfunctions?\s+(?:correctly|properly|as\s+expected)\b", "functions correctly/as expected"),
    (r"\bbehaves?\s+(?:correctly|properly|as\s+expected)\b", "behaves correctly/as expected"),
    (
        r"\beverything\s+works(?:\s+(?:fine|well|ok|okay))?(?:\s*[.!])?\s*$",
        "everything works (without details)",
    ),
    (
        r"^\s*(?:(?:[-*]|Then|And|But)\s+)?(?:(?:operation|request|action|step|task|process)\s+)?"
        r"(?:successfully\s+(?:executed|completed)|(?:executed|completed)\s+successfully)"
        r"(?:\s*[.!])?\s*$",
        "completed/executed successfully (without details)",
    ),
    (
        r"^\s*(?:(?:[-*]|Then|And|But)\s+)?(?:(?:operation|request|action|step|task|process|system|it)\s+)?"
        r"(?:(?:runs?|executes?|completes?|finishes?|passes?|works?)\s+)?(?:with\s+)?no\s+errors?\s*[.!]?\s*$",
        "no errors (without details)",
    ),
]

FIELD_PATTERNS: list[tuple[str, str, bool]] = [
    # (display_name, regex_name_alternatives, must_be_non_empty)
    ("Traceability", r"Traceability", True),
    ("Technique", r"Techniques?", True),
    ("Priority", r"Priority", True),
    ("Preconditions", r"Preconditions?", False),
    (
        "Steps / Inputs",
        r"(?:Steps(?:\s+to\s+Reproduce)?|Inputs?)",
        True,
    ),
    (
        "Expected Result",
        r"Expected\s+Results?",
        True,
    ),
]

_CORE_FIELD_NAMES_PAT = "|".join(pat for _, pat, _ in FIELD_PATTERNS)
KNOWN_FIELD_LINE_RE = re.compile(
    rf"^\s*(?:[-*]\s+)?\*{{0,2}}(?:{_CORE_FIELD_NAMES_PAT}|"
    r"Objective|Postconditions?|Test\s+Data|Notes?|Comments?|Risk"
    r")(?:\s*\(`?[\d.]+`?\))?\*{0,2}\s*:\*{0,2}",
    re.IGNORECASE,
)

SIBLING_BOLD_FIELD_RE = re.compile(
    r"^\s*(?:[-*]\s+)?\*\*[^*:\n]{1,40}(?::\*\*|\*\*\s*:)"
)

EMPTY_PLACEHOLDERS = {"", "-", "--", "—", "–", "n/a", "none", "tbd"}

TABLE_COLUMN_MATCHERS: list[tuple[str, str]] = [
    ("traceability", r"\btraceability\b"),
    ("traceability", r"\breq(?:uirement)?s?(?:[\s_-]*id)?\b"),
    ("technique", r"\btechniques?\b"),
    ("priority", r"\bpriority\b"),
    ("preconditions", r"\bpre-?conditions?\b"),
    ("steps", r"\b(?:steps?|actions?)\b"),
    ("steps", r"\binputs?\b"),
    ("expected", r"\bexpected\b"),
]

MD_TABLE_SEP_RE = re.compile(
    r"^\s*\|?\s*:?-{1,}:?\s*(?:\|\s*:?-{1,}:?\s*)+\|?\s*$"
)

TC_ID_PRIMARY_RE = re.compile(
    r"\b(?:tc|ts|test[\s_-]*case|test|case|scenario)[\s_-]*(?:id\b|no\b\.?|key\b)",
    re.IGNORECASE,
)

TC_ID_FALLBACK_RE = re.compile(
    r"^(?:id|no\.)(?:\s*\(`?[\d.]+`?\))?$",
    re.IGNORECASE,
)

PROCEDURE_COL_RE = re.compile(
    r"(?:actual\s+results?|test\s+result)",
    re.IGNORECASE,
)

EXAMINATION_COL_RE = re.compile(
    r"examination\s+of\s+result",
    re.IGNORECASE,
)

NON_TESTCASE_SECTION_RE = re.compile(
    r"^(#{1,4})\s+(?:\d+(?:\.\d+)*[.)]?\s+)?"
    r"(?:Open\s+Questions|"
    r"Extracted\s+Requirements|Requirements|"
    r"Glossary|"
    r"(?:Input\s+)?Specification|"
    r"References|Change\s+History|"
    r"Assumptions(?:\s*&\s*Limitations)?)\b",
    re.IGNORECASE,
)


def _strip_outer_anchors(pattern: str) -> str:
    branches: list[str] = []
    buf: list[str] = []
    paren_depth = 0
    in_char_class = False
    escaped = False

    for ch in pattern:
        if escaped:
            buf.append(ch)
            escaped = False
            continue
        if ch == "\\":
            buf.append(ch)
            escaped = True
            continue
        if in_char_class:
            buf.append(ch)
            if ch == "]":
                in_char_class = False
            continue
        if ch == "[":
            in_char_class = True
            buf.append(ch)
            continue
        if ch == "(":
            paren_depth += 1
            buf.append(ch)
            continue
        if ch == ")":
            paren_depth = max(0, paren_depth - 1)
            buf.append(ch)
            continue
        if ch == "|" and paren_depth == 0:
            branches.append("".join(buf))
            buf = []
            continue
        buf.append(ch)
    branches.append("".join(buf))

    cleaned: list[str] = []
    for branch in branches:
        if branch.startswith("^"):
            branch = branch[1:]
        if branch.endswith("$"):
            bs_count = 0
            idx = len(branch) - 2
            while idx >= 0 and branch[idx] == "\\":
                bs_count += 1
                idx -= 1
            if bs_count % 2 == 0:
                branch = branch[:-1]
        cleaned.append(branch)

    candidate = "|".join(cleaned)
    try:
        re.compile(candidate)
        return candidate
    except re.error:
        return pattern


def check_vague(text: str, scope: str, warnings: list[str]) -> None:
    for pattern, label in VAGUE_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE | re.MULTILINE):
            warnings.append(
                f"[{scope}] Vague phrasing found ('{label}'). Specify an observable expected result."
            )


def iter_lines_with_code_state(lines: list[str]):
    fence_char: str | None = None
    fence_len = 0
    fence_open_re = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")

    for idx, line in enumerate(lines):
        if fence_char is None:
            m = fence_open_re.match(line)
            if m:
                marker = m.group(1)
                info = m.group(2)
                if not (marker[0] == "`" and "`" in info):
                    fence_char = marker[0]
                    fence_len = len(marker)
                    yield idx, line, True
                    continue
            yield idx, line, False
        else:
            yield idx, line, True
            if re.match(rf"^\s*{re.escape(fence_char)}{{{fence_len},}}\s*$", line):
                fence_char = None
                fence_len = 0


def _build_card_heading_re(id_regex: str, heading_levels: str = "3,4") -> re.Pattern[str]:
    norm_id_regex = _strip_outer_anchors(id_regex)
    return re.compile(
        rf"^(#{{{heading_levels}}})\s+[*`\[]{{0,6}}?({norm_id_regex})[*`\]]{{0,6}}(?:\s*[:—–\-].*|\.(?:\s+.*|\s*$)|\s+.*|\s*)$",
        re.IGNORECASE,
    )


def extract_card_cases(text: str, id_regex: str, heading_levels: str = "3,4") -> list[tuple[str, str]]:
    lines = text.splitlines()
    tc_heading_re = _build_card_heading_re(id_regex, heading_levels)
    any_heading_re = re.compile(r"^(#{1,6})\s+")

    cases: list[tuple[str, str]] = []
    current_id: str | None = None
    current_level = 0
    current_lines: list[str] = []

    for _, line, in_code in iter_lines_with_code_state(lines):
        if not in_code:
            m = tc_heading_re.match(line)
            if m:
                if current_id is not None:
                    cases.append((current_id, "\n".join(current_lines)))
                current_level = len(m.group(1))
                current_id = m.group(2).strip()
                current_lines = []
                continue
            if current_id is not None:
                hm = any_heading_re.match(line)
                if hm and len(hm.group(1)) <= current_level:
                    cases.append((current_id, "\n".join(current_lines)))
                    current_id = None
                    current_level = 0
                    current_lines = []
                    continue
        if current_id is not None:
            current_lines.append(line)

    if current_id is not None:
        cases.append((current_id, "\n".join(current_lines)))

    return cases


def _split_md_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", stripped)]


def extract_tc_tables(
    text: str,
    relaxed: bool = False,
    strict_procedure_filter: bool = True,
    id_re: re.Pattern[str] | None = None,
) -> list[tuple[dict[str, int], list[list[str]]]]:
    lines = text.splitlines()
    code_flags = [flag for _, _, flag in iter_lines_with_code_state(lines)]

    candidates: list[tuple[dict[str, int], list[list[str]], bool]] = []
    i = 0
    while i + 1 < len(lines):
        if (
            not code_flags[i]
            and not code_flags[i + 1]
            and "|" in lines[i]
            and MD_TABLE_SEP_RE.match(lines[i + 1])
        ):
            headers = _split_md_row(lines[i])
            col_map: dict[str, int] = {}
            used_cols: set[int] = set()

            # 1st pass: specific test case ID headers (do not match Req ID / Risk ID)
            for idx, header in enumerate(headers):
                if TC_ID_PRIMARY_RE.search(header):
                    col_map["tc_id"] = idx
                    used_cols.add(idx)
                    break
            # 2nd pass: fallback to exact "ID" / "No." header
            if "tc_id" not in col_map:
                for idx, header in enumerate(headers):
                    clean_h = header.strip().strip("`*_").strip()
                    if TC_ID_FALLBACK_RE.match(clean_h):
                        col_map["tc_id"] = idx
                        used_cols.add(idx)
                        break

            for key, pat in TABLE_COLUMN_MATCHERS:
                if key in col_map:
                    continue
                for idx, header in enumerate(headers):
                    if idx in used_cols:
                        continue
                    if re.search(pat, header, re.IGNORECASE):
                        col_map[key] = idx
                        used_cols.add(idx)
                        break

            j = i + 2
            rows: list[list[str]] = []
            while j < len(lines) and not code_flags[j] and "|" in lines[j] and lines[j].strip():
                rows.append(_split_md_row(lines[j]))
                j += 1

            # 3rd pass (custom format): infer TC ID column from matching cell values
            if "tc_id" not in col_map and id_re is not None and rows:
                for idx in range(len(headers)):
                    if idx in used_cols:
                        continue
                    if any(
                        idx < len(r) and id_re.fullmatch(r[idx].strip().strip("`*_").strip())
                        for r in rows
                    ):
                        col_map["tc_id"] = idx
                        used_cols.add(idx)
                        break

            has_procedure_col = any(PROCEDURE_COL_RE.search(h) for h in headers) or (
                "expected" not in col_map and any(EXAMINATION_COL_RE.search(h) for h in headers)
            )

            # Distinguish test case tables from traceability matrices, Coverage Items, and ISO 6.1 test procedures
            tc_signal_cols = sum(
                1 for k in ("preconditions", "steps", "expected", "technique") if k in col_map
            )
            is_procedure_table = (
                has_procedure_col
                if strict_procedure_filter
                else (has_procedure_col and "expected" not in col_map)
            )

            min_signals = 0 if relaxed else 2
            if "tc_id" in col_map and not is_procedure_table and tc_signal_cols >= min_signals and rows:
                candidates.append((col_map, rows, has_procedure_col))
            i = j
        else:
            i += 1

    if not strict_procedure_filter and any(not has_proc for _, _, has_proc in candidates):
        return [(cm, rows) for cm, rows, has_proc in candidates if not has_proc]
    return [(cm, rows) for cm, rows, _ in candidates]


def _is_empty_value(val: str) -> bool:
    cleaned = val.strip().strip("`*_").strip().lower()
    return cleaned in EMPTY_PLACEHOLDERS


def _extract_card_fields(body: str) -> dict[str, str]:
    lines = body.splitlines()
    compiled = [
        (
            field_name,
            re.compile(
                rf"^ {{0,2}}(?:[-*]\s+)?\*{{0,2}}{name_pat}(?:\s*\(`?[\d.]+`?\))?\*{{0,2}}\s*:\*{{0,2}}(.*)$",
                re.IGNORECASE,
            ),
        )
        for field_name, name_pat, _ in FIELD_PATTERNS
    ]

    extracted: dict[str, list[str]] = {}
    card_indent: int | None = None
    active_field: str | None = None
    active_indent = 0
    active_is_bullet = False

    for _, line, in_code in iter_lines_with_code_state(lines):
        if in_code:
            if active_field is not None:
                extracted[active_field].append(line)
            continue

        line_expanded = line.expandtabs(4)
        line_indent = len(line_expanded) - len(line_expanded.lstrip(" "))

        matched_field = False
        for field_name, pattern in compiled:
            m = pattern.match(line)
            if m:
                if card_indent is not None and line_indent > card_indent:
                    break
                if card_indent is None:
                    card_indent = line_indent
                if field_name not in extracted:
                    extracted[field_name] = []
                    active_field = field_name
                    active_indent = line_indent
                    active_is_bullet = bool(re.match(r"^\s*[-*]\s+", line))
                    first_val = m.group(1).strip()
                    if first_val:
                        extracted[field_name].append(first_val)
                else:
                    active_field = None
                matched_field = True
                break
        if matched_field:
            continue

        if active_field is None:
            continue

        stripped = line.strip()
        if not stripped:
            continue
        if re.match(r"^\s*(?:[-*_]\s*){3,}$", line):
            active_field = None
            continue
        if re.match(r"^\s*#{1,6}\s+", line):
            active_field = None
            continue

        line_is_bullet = bool(re.match(r"^\s*[-*]\s+", line))
        if line_indent <= active_indent:
            if KNOWN_FIELD_LINE_RE.match(line):
                active_field = None
                continue
            if extracted[active_field] and SIBLING_BOLD_FIELD_RE.match(line):
                if active_is_bullet == line_is_bullet:
                    active_field = None
                    continue

        extracted[active_field].append(stripped)

    return {k: "\n".join(v) for k, v in extracted.items()}


def _extract_req_ids(text: str, req_re: re.Pattern[str]) -> list[str]:
    return [m.group(0) for m in req_re.finditer(text)]


def _looks_like_tc_table_header(line: str) -> bool:
    headers = _split_md_row(line)
    if any(TC_ID_PRIMARY_RE.search(h) for h in headers):
        return True
    has_fallback_id = any(
        TC_ID_FALLBACK_RE.match(h.strip().strip("`*_").strip()) for h in headers
    )
    if not has_fallback_id:
        return False
    signal_keys = {"preconditions", "steps", "expected", "technique"}
    matched_signals: set[str] = set()
    for key, pat in TABLE_COLUMN_MATCHERS:
        if key not in signal_keys or key in matched_signals:
            continue
        if any(re.search(pat, h, re.IGNORECASE) for h in headers):
            matched_signals.add(key)
    return len(matched_signals) >= 2


def _check_requirement_coverage(
    text: str,
    covered_reqs: dict[str, str],
    req_re: re.Pattern[str],
    norm_id_pattern: str,
    warnings: list[str],
) -> None:
    lines = text.splitlines()
    req_section_re = re.compile(
        r"^(#{1,4})\s+(?:\d+(?:\.\d+)*[.)]?\s+)?(?:Extracted\s+Requirements|Requirements)\b",
        re.IGNORECASE,
    )
    tc_heading_re = _build_card_heading_re(norm_id_pattern, heading_levels="3,4")
    tc_section_re = re.compile(
        r"^#{1,6}\s+(?:\d+(?:\.\d+)*[.)]?\s+)?(?:Compact\s+Tabular\s+)?Test\s+(?:Cases?|Suite|Scenarios?)\b",
        re.IGNORECASE,
    )
    any_section_re = re.compile(r"^(#{1,6})\s+")

    req_level: int | None = None
    defined_reqs: dict[str, str] = {}
    for idx, line, in_code in iter_lines_with_code_state(lines):
        if in_code:
            continue
        rm = req_section_re.match(line)
        if rm:
            req_level = len(rm.group(1))
            continue
        if req_level is not None:
            if tc_heading_re.match(line) or tc_section_re.match(line):
                req_level = None
                continue
            if (
                "|" in line
                and idx + 1 < len(lines)
                and MD_TABLE_SEP_RE.match(lines[idx + 1])
                and _looks_like_tc_table_header(line)
            ):
                req_level = None
                continue
            hm = any_section_re.match(line)
            if hm and len(hm.group(1)) <= req_level:
                req_level = None
                continue
            for req_id in _extract_req_ids(line, req_re):
                defined_reqs.setdefault(req_id.upper(), req_id)

    if not defined_reqs:
        return

    uncovered = sorted(v for k, v in defined_reqs.items() if k not in covered_reqs)
    if uncovered:
        warnings.append(
            f"[COVERAGE] Requirements without test cases: {', '.join(uncovered)}."
        )
    unknown = sorted(v for k, v in covered_reqs.items() if k not in defined_reqs)
    if unknown:
        warnings.append(
            f"[COVERAGE] Test cases reference undefined requirements: {', '.join(unknown)}."
        )


def validate_default_format(
    text: str, id_pattern: str = DEFAULT_ID_PATTERN, req_pattern: str = DEFAULT_REQ_PATTERN
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    covered_reqs: dict[str, str] = {}

    norm_id_pattern = _strip_outer_anchors(id_pattern)
    norm_req_pattern = _strip_outer_anchors(req_pattern)
    id_re = re.compile(norm_id_pattern, re.IGNORECASE)
    req_re = re.compile(norm_req_pattern, re.IGNORECASE)
    req_hint = "REQ-XX" if req_pattern == DEFAULT_REQ_PATTERN else f"pattern '{req_pattern}'"

    cards = extract_card_cases(text, norm_id_pattern, heading_levels="3,4")
    if cards:
        seen_ids: set[str] = set()
        for tc_id, body in cards:
            norm_id = tc_id.upper()
            if norm_id in seen_ids:
                errors.append(f"[{tc_id}] Duplicate test case ID.")
            seen_ids.add(norm_id)

            field_values = _extract_card_fields(body)
            for field_name, _, must_have_val in FIELD_PATTERNS:
                if field_name not in field_values:
                    errors.append(f"[{tc_id}] Missing required field: {field_name}.")
                    continue
                if must_have_val and _is_empty_value(field_values[field_name]):
                    errors.append(f"[{tc_id}] Field '{field_name}' is empty.")

            trace_val = field_values.get("Traceability", "")
            reqs = _extract_req_ids(trace_val, req_re)
            if "Traceability" in field_values and not _is_empty_value(trace_val) and not reqs:
                errors.append(f"[{tc_id}] Traceability field is missing a reference to {req_hint}.")
            else:
                for r in reqs:
                    covered_reqs.setdefault(r.upper(), r)

            check_vague(field_values.get("Expected Result", body), tc_id, warnings)

        _check_requirement_coverage(text, covered_reqs, req_re, norm_id_pattern, warnings)
        return errors, warnings

    tables = extract_tc_tables(text, strict_procedure_filter=True)
    if tables:
        seen_ids = set()
        required_cols = ("traceability", "technique", "priority", "preconditions", "steps", "expected")
        for col_map, rows in tables:
            missing_cols = [c for c in required_cols if c not in col_map]
            if missing_cols:
                errors.append(
                    f"[TABLE] Test case table is missing required columns: {', '.join(missing_cols)}."
                )

            for row_idx, row in enumerate(rows, start=1):
                def cell(key: str) -> str:
                    idx = col_map.get(key)
                    if idx is None or idx >= len(row):
                        return ""
                    return row[idx].strip()

                raw_id = cell("tc_id").strip().strip("`*_").strip()
                if not id_re.fullmatch(raw_id):
                    errors.append(
                        f"[TABLE row {row_idx}] Invalid test case ID: '{raw_id or '(empty)'}'."
                    )
                    continue

                norm_id = raw_id.upper()
                if norm_id in seen_ids:
                    errors.append(f"[{raw_id}] Duplicate test case ID.")
                seen_ids.add(norm_id)

                if "traceability" in col_map:
                    reqs = _extract_req_ids(cell("traceability"), req_re)
                    if not reqs:
                        errors.append(f"[{raw_id}] Missing traceability (reference to {req_hint}).")
                    else:
                        for r in reqs:
                            covered_reqs.setdefault(r.upper(), r)

                for col_key, label in (
                    ("technique", "Technique"),
                    ("priority", "Priority"),
                    ("steps", "Steps / Inputs"),
                    ("expected", "Expected Result"),
                ):
                    if col_key in col_map and _is_empty_value(cell(col_key)):
                        errors.append(f"[{raw_id}] Empty required field: {label}.")

                check_vague(cell("expected"), raw_id, warnings)

        _check_requirement_coverage(text, covered_reqs, req_re, norm_id_pattern, warnings)
        return errors, warnings

    errors.append(
        "No test cases found in card format ('### TC-XXX: ...') "
        "or compact ISO test case table format."
    )
    return errors, warnings


def _check_duplicate_ids(ids: list[str], errors: list[str]) -> None:
    seen: set[str] = set()
    for tc_id in ids:
        norm_id = tc_id.upper()
        if norm_id in seen:
            errors.append(f"[{tc_id}] Duplicate test case ID.")
        seen.add(norm_id)


def _detect_csv_delimiter(text: str) -> tuple[str, str]:
    lines = text.splitlines()
    non_empty_idx = next((idx for idx, ln in enumerate(lines) if ln.strip()), None)
    body = text
    if non_empty_idx is not None:
        sep_match = re.match(r"^\s*sep\s*=\s*(,|;|\t)\s*$", lines[non_empty_idx], re.IGNORECASE)
        if sep_match:
            body = "\n".join(lines[non_empty_idx + 1 :])
            return sep_match.group(1), body

    sample_lines = [ln for ln in lines if ln.strip()][:50]
    for sample in ("\n".join(sample_lines), body):
        if not sample:
            continue
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
            return dialect.delimiter, body
        except csv.Error:
            continue

    first_line = sample_lines[0] if sample_lines else ""
    if "\t" in first_line and "," not in first_line and ";" not in first_line:
        return "\t", body
    if ";" in first_line and "," not in first_line:
        return ";", body
    return ",", body


def _validate_custom_csv(
    text: str,
    file_name: str,
    id_re: re.Pattern[str],
    errors: list[str],
    warnings: list[str],
) -> None:
    delimiter, csv_body = _detect_csv_delimiter(text)
    try:
        rows = [
            row
            for row in csv.reader(io.StringIO(csv_body), delimiter=delimiter)
            if any(c.strip() for c in row)
        ]
    except csv.Error as exc:
        errors.append(f"[CSV] Failed to parse CSV: {exc}")
        return

    if len(rows) < 2:
        errors.append("[CSV] File contains no test case rows (other than the header).")
        return

    headers = rows[0]
    id_col: int | None = None
    for idx, h in enumerate(headers):
        if TC_ID_PRIMARY_RE.search(h) or TC_ID_FALLBACK_RE.match(h.strip().strip("`*_").strip()):
            id_col = idx
            break
    if id_col is None:
        for idx in range(len(headers)):
            if any(idx < len(r) and id_re.fullmatch(r[idx].strip()) for r in rows[1:]):
                id_col = idx
                break

    expected_col: int | None = None
    expected_pat = next(pat for key, pat in TABLE_COLUMN_MATCHERS if key == "expected")
    for idx, h in enumerate(headers):
        if re.search(expected_pat, h, re.IGNORECASE):
            expected_col = idx
            break

    title_col: int | None = None
    title_pat = re.compile(
        r"^(?:title|summary|objective|name|test[\s_-]*case[\s_-]*(?:title|summary|name))$",
        re.IGNORECASE,
    )
    for idx, h in enumerate(headers):
        if idx == id_col or idx == expected_col:
            continue
        clean_h = h.strip().strip("`*_").strip()
        if title_pat.match(clean_h):
            title_col = idx
            break

    current_tc_id: str | None = None
    if id_col is None:
        warnings.append("[CSV] Test case ID column was not detected automatically.")
    else:
        seen_ids: set[str] = set()
        reported_dups: set[str] = set()
        prev_norm_id: str | None = None
        prev_title: str | None = None
        for r in rows[1:]:
            raw = r[id_col].strip() if id_col < len(r) else ""
            cur_title = r[title_col].strip() if (title_col is not None and title_col < len(r)) else ""
            if not raw:
                if cur_title and (not prev_title or cur_title.casefold() != prev_title.casefold()):
                    prev_norm_id = None
                    prev_title = None
                continue
            norm_id = raw.upper()
            if norm_id == prev_norm_id:
                # Allow consecutive repeated IDs for multi-row TMS steps unless distinct non-empty titles conflict
                if (
                    title_col is not None
                    and prev_title
                    and cur_title
                    and cur_title.casefold() != prev_title.casefold()
                    and norm_id not in reported_dups
                ):
                    errors.append(f"[{raw}] Duplicate test case ID.")
                    reported_dups.add(norm_id)
                elif cur_title and not prev_title:
                    prev_title = cur_title
            else:
                if norm_id in seen_ids and norm_id not in reported_dups:
                    errors.append(f"[{raw}] Duplicate test case ID.")
                    reported_dups.add(norm_id)
                seen_ids.add(norm_id)
                prev_norm_id = norm_id
                prev_title = cur_title or None

    for r in rows[1:]:
        raw_id = r[id_col].strip() if (id_col is not None and id_col < len(r)) else ""
        cur_title = r[title_col].strip() if (title_col is not None and title_col < len(r)) else ""
        if raw_id:
            current_tc_id = raw_id
            row_id = raw_id
        elif current_tc_id and not cur_title:
            row_id = current_tc_id
        else:
            row_id = file_name
        if expected_col is not None:
            if expected_col < len(r):
                check_vague(r[expected_col], row_id, warnings)
        else:
            check_vague(" ".join(c for c in r if c.strip()), row_id, warnings)


def _pick_gherkin_tag_id(
    tags: list[str], id_re: re.Pattern[str], is_default_id_pattern: bool
) -> str | None:
    candidates: list[str] = []
    for tag in tags:
        tag_body = tag.lstrip("@")
        m = id_re.search(tag_body)
        if not m:
            continue
        matched = m.group(0)
        if is_default_id_pattern and re.match(r"^(?:TEST|CASE)[-_]", matched, re.IGNORECASE):
            if not re.search(r"\d", matched):
                continue
        candidates.append(matched)
    if not candidates:
        return None
    return next((c for c in candidates if re.search(r"\d", c)), candidates[0])


def _validate_custom_gherkin(
    text: str,
    file_name: str,
    id_re: re.Pattern[str],
    is_default_id_pattern: bool,
    errors: list[str],
    warnings: list[str],
) -> None:
    scenario_line_re = re.compile(
        r"^\s*(?:Scenario(?:\s+(?:Outline|Template))?|Example)\s*:(.*)$",
        re.IGNORECASE,
    )
    non_scenario_kw_re = re.compile(
        r"^\s*(?:Feature|Rule|Background)\s*:",
        re.IGNORECASE,
    )
    examples_kw_re = re.compile(
        r"^\s*(?:Examples|Scenarios)\s*:",
        re.IGNORECASE,
    )
    background_re = re.compile(r"^\s*Background\s*:", re.IGNORECASE)

    lang_code: str | None = None
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("#"):
            lang_m = re.match(r"^#\s*language\s*:\s*([A-Za-z0-9_-]+)\s*$", s, re.IGNORECASE)
            if lang_m:
                lang_code = lang_m.group(1).lower()
            continue
        break
    is_non_english_gherkin = bool(lang_code and not lang_code.startswith("en"))

    scenario_count = 0
    ids: list[str] = []
    pending_tags: list[str] = []
    tag_block_ids: list[str] = []
    in_docstring: str | None = None
    in_scenario_or_bg = False
    in_pre_or_step = False
    current_scope = file_name
    scoped_lines: dict[str, list[str]] = {}
    non_comment_lines: list[str] = []

    for line in text.splitlines():
        stripped = line.strip()
        if in_docstring is not None:
            if in_scenario_or_bg and not in_pre_or_step:
                scoped_lines.setdefault(current_scope, []).append(line)
            if stripped.startswith(in_docstring):
                in_docstring = None
            continue

        if stripped.startswith('"""'):
            in_docstring = '"""'
            if in_scenario_or_bg and not in_pre_or_step:
                scoped_lines.setdefault(current_scope, []).append(line)
            continue
        if stripped.startswith("```"):
            in_docstring = "```"
            if in_scenario_or_bg and not in_pre_or_step:
                scoped_lines.setdefault(current_scope, []).append(line)
            continue

        if not stripped or stripped.startswith("#"):
            continue

        if stripped.startswith("@"):
            line_tags = re.findall(r"@[^\s@#]+", stripped)
            pending_tags.extend(line_tags)
            continue

        if pending_tags:
            tag_id = _pick_gherkin_tag_id(pending_tags, id_re, is_default_id_pattern)
            if tag_id:
                tag_block_ids.append(tag_id)
        non_comment_lines.append(line)

        sm = scenario_line_re.match(line)
        if sm:
            scenario_count += 1
            title = sm.group(1)
            id_m = id_re.search(title)
            matched_id = id_m.group(0) if id_m else _pick_gherkin_tag_id(
                pending_tags, id_re, is_default_id_pattern
            )
            pending_tags = []
            in_scenario_or_bg = True
            in_pre_or_step = False
            if matched_id:
                ids.append(matched_id)
                current_scope = matched_id
            else:
                current_scope = file_name
            scoped_lines.setdefault(current_scope, []).append(title)
            continue

        if examples_kw_re.match(line):
            pending_tags = []
            in_pre_or_step = False
            continue

        if non_scenario_kw_re.match(line):
            pending_tags = []
            in_scenario_or_bg = bool(background_re.match(line))
            in_pre_or_step = False
            current_scope = file_name
            continue

        pending_tags = []
        if in_scenario_or_bg:
            if re.match(r"^\s*(?:Given|When)(?:\s+|$)", line, re.IGNORECASE):
                in_pre_or_step = True
            elif re.match(r"^\s*Then(?:\s+|$)", line, re.IGNORECASE):
                in_pre_or_step = False
            if not in_pre_or_step:
                scoped_lines.setdefault(current_scope, []).append(line)

    if scenario_count == 0:
        colon_headers = [
            m for ln in non_comment_lines
            if (m := re.match(r"^\s*[^@|\s\"`#][^:]*:(.*)$", ln))
        ]
        if is_non_english_gherkin and len(non_comment_lines) >= 2 and len(colon_headers) >= 2:
            warnings.append(
                f"[GHERKIN] Localized Gherkin ('# language: {lang_code}') detected; non-English "
                "scenario keywords are not strictly parsed. Verify scenario structure compliance manually."
            )
            fallback_ids = list(tag_block_ids)
            if not fallback_ids:
                for hm in colon_headers[1:]:
                    id_m = id_re.search(hm.group(1))
                    if id_m:
                        fallback_ids.append(id_m.group(0))
            if fallback_ids:
                _check_duplicate_ids(fallback_ids, errors)
            else:
                warnings.append(
                    "[GHERKIN] No IDs matching the configured pattern were found in scenario titles or tags "
                    "(acceptable if company formatting rules do not require IDs in Scenario)."
                )
            check_vague("\n".join(non_comment_lines), file_name, warnings)
            return
        errors.append("[GHERKIN] No scenarios found (Scenario / Example).")
        return

    if ids:
        _check_duplicate_ids(ids, errors)
    else:
        warnings.append(
            "[GHERKIN] No IDs matching the configured pattern were found in scenario titles or tags "
            "(acceptable if company formatting rules do not require IDs in Scenario)."
        )

    for scope_name, lines_buf in scoped_lines.items():
        check_vague("\n".join(lines_buf), scope_name, warnings)


def _strip_non_testcase_sections(text: str) -> str:
    lines = text.splitlines()
    any_heading_re = re.compile(r"^(#{1,6})\s+")
    kept: list[str] = []
    skip_level: int | None = None

    for _, line, in_code in iter_lines_with_code_state(lines):
        if in_code:
            continue
        sm = NON_TESTCASE_SECTION_RE.match(line)
        if sm:
            skip_level = len(sm.group(1))
            continue
        if skip_level is not None:
            hm = any_heading_re.match(line)
            if hm and len(hm.group(1)) <= skip_level:
                skip_level = None
            else:
                continue
        kept.append(line)

    return "\n".join(kept)


def validate_custom_format(
    text: str,
    file_path: Path,
    id_pattern: str,
    req_pattern: str,
    is_default_id_pattern: bool = False,
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    if not text.strip():
        errors.append("File is empty.")
        return errors, warnings

    norm_id_pattern = _strip_outer_anchors(id_pattern)
    norm_req_pattern = _strip_outer_anchors(req_pattern)
    id_re = re.compile(norm_id_pattern, re.IGNORECASE)
    suffix = file_path.suffix.lower()

    if suffix == ".csv":
        _validate_custom_csv(text, file_path.name, id_re, errors, warnings)
    elif suffix == ".feature":
        _validate_custom_gherkin(
            text, file_path.name, id_re, is_default_id_pattern, errors, warnings
        )
    elif suffix in {".md", ".markdown"}:
        cards = extract_card_cases(text, norm_id_pattern, heading_levels="2,4")
        primary_ids: list[str] = [tc_id for tc_id, _ in cards]
        tables: list[tuple[dict[str, int], list[list[str]]]] = []

        if not primary_ids:
            tables = extract_tc_tables(
                text, relaxed=False, strict_procedure_filter=False, id_re=id_re
            )
            if not tables:
                tables = [
                    (cm, rows)
                    for cm, rows in extract_tc_tables(
                        text, relaxed=True, strict_procedure_filter=False, id_re=id_re
                    )
                    if cm["tc_id"] == 0
                ]
            for col_map, rows in tables:
                id_idx = col_map["tc_id"]
                for row in rows:
                    if id_idx < len(row):
                        raw = row[id_idx].strip().strip("`*_").strip()
                        if raw and id_re.fullmatch(raw):
                            primary_ids.append(raw)

        if not primary_ids:
            warnings.append(
                f"[CUSTOM] No standard headers/tables found with IDs matching '{id_pattern}'. "
                "Verify compliance with company formatting rules manually."
            )
        else:
            _check_duplicate_ids(primary_ids, errors)

        if cards:
            for tc_id, body in cards:
                field_values = _extract_card_fields(body)
                check_vague(field_values.get("Expected Result", body), tc_id, warnings)
        elif tables:
            for col_map, rows in tables:
                id_idx = col_map["tc_id"]
                exp_idx = col_map.get("expected")
                for row in rows:
                    row_id = (
                        row[id_idx].strip().strip("`*_").strip()
                        if id_idx < len(row) and row[id_idx].strip()
                        else "DOCUMENT"
                    )
                    if exp_idx is not None:
                        if exp_idx < len(row):
                            check_vague(row[exp_idx], row_id, warnings)
                    else:
                        check_vague(" ".join(c for c in row if c.strip()), row_id, warnings)
        else:
            check_vague(_strip_non_testcase_sections(text), "DOCUMENT", warnings)
    else:
        check_vague(_strip_non_testcase_sections(text), file_path.name, warnings)

    if not re.search(norm_req_pattern, text, re.IGNORECASE):
        warnings.append(
            f"[CUSTOM] No traceability references found matching pattern '{req_pattern}'. "
            "Ensure traceability is formatted per company rules."
        )

    return errors, warnings


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Validate generated test cases.")
    parser.add_argument("--file", required=True, help="Path to generated test cases file")
    parser.add_argument(
        "--custom-format",
        action="store_true",
        help="Use relaxed checks when company formatting rules override the default ISO template",
    )
    parser.add_argument(
        "--id-pattern",
        default=None,
        help="Custom regex for test case IDs (works in both default and --custom-format modes)",
    )
    parser.add_argument(
        "--req-pattern",
        default=None,
        help="Custom regex for requirement IDs (works in both default and --custom-format modes)",
    )
    args = parser.parse_args()

    is_default_id = args.id_pattern is None
    if args.custom_format:
        id_pattern = args.id_pattern if args.id_pattern is not None else DEFAULT_CUSTOM_ID_PATTERN
        req_pattern = args.req_pattern if args.req_pattern is not None else DEFAULT_CUSTOM_REQ_PATTERN
    else:
        id_pattern = args.id_pattern if args.id_pattern is not None else DEFAULT_ID_PATTERN
        req_pattern = args.req_pattern if args.req_pattern is not None else DEFAULT_REQ_PATTERN

    for flag_name, pattern in (("--id-pattern", id_pattern), ("--req-pattern", req_pattern)):
        try:
            re.compile(pattern)
        except re.error as exc:
            print(f"[ERROR] Invalid regular expression in {flag_name}: {exc}", file=sys.stderr)
            sys.exit(1)

    file_path = Path(args.file)
    if not file_path.exists():
        print(f"[ERROR] File not found: {file_path}", file=sys.stderr)
        sys.exit(1)

    try:
        text = file_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"[ERROR] Failed to read file '{file_path}': {exc}", file=sys.stderr)
        sys.exit(1)

    if args.custom_format:
        errors, warnings = validate_custom_format(
            text, file_path, id_pattern, req_pattern, is_default_id_pattern=is_default_id
        )
    else:
        errors, warnings = validate_default_format(text, id_pattern, req_pattern)

    for w in warnings:
        print(f"[WARN] {w}")
    for e in errors:
        print(f"[FAIL] {e}")

    if errors:
        print(f"\nValidation failed: {len(errors)} error(s), {len(warnings)} warning(s).")
        sys.exit(1)

    print(f"[PASS] Validation passed ({len(warnings)} warning(s)).")


if __name__ == "__main__":
    main()