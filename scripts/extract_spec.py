from __future__ import annotations

import argparse
import locale
import re
import sys
from pathlib import Path


def _rejoin_hyphenated_word(
    match: re.Match[str], keep_hyphenated: set[str] | None = None
) -> str:
    left, right = match.group(1), match.group(2)
    if keep_hyphenated and f"{left}-{right}".casefold() in keep_hyphenated:
        return f"{left}-{right}"
    if left.isalpha() and right.isalpha() and right.islower():
        return f"{left}{right}"
    return match.group(0)


def clean_pdf_text(raw: str, keep_hyphenated: set[str] | None = None) -> str:
    text = raw.replace("\u00ad", "").replace("\r\n", "\n").replace("\r", "\n")
    # Rejoin only ordinary word hyphenations across line breaks, preserving URLs, paths, kebab-case, domains, and quoted/backticked names
    text = re.sub(
        r"(?<![/\w.`'\"-])([^\W\d_]{3,})-[ \t]*\n([^\W\d_]{2,})(?![\w\-/'\"`]|\.\w)",
        lambda m: _rejoin_hyphenated_word(m, keep_hyphenated),
        text,
    )
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def clean_plain_text(raw: str) -> str:
    text = raw.replace("\u00ad", "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pdf(path: Path) -> str:
    try:
        import pymupdf
    except ImportError:
        try:
            import fitz as pymupdf
        except ImportError as exc:
            raise RuntimeError(
                "To read .pdf files, install the package: python3 -m pip install pymupdf"
            ) from exc

    sections = []
    encrypted = False
    try:
        with pymupdf.open(path) as doc:
            if getattr(doc, "needs_pass", False):
                encrypted = True
            else:
                raw_pages = [page.get_text("text") for page in doc]
                intact_compounds = {
                    m.group(0).casefold()
                    for raw_page in raw_pages
                    for m in re.finditer(
                        r"\b[^\W\d_]{3,}-[^\W\d_]{2,}\b", raw_page.replace("\u00ad", "")
                    )
                }
                for idx, raw_page in enumerate(raw_pages, start=1):
                    page_text = clean_pdf_text(raw_page, keep_hyphenated=intact_compounds)
                    if page_text:
                        sections.append(f"<!-- Page {idx} -->\n\n{page_text}")
    except Exception as exc:
        raise RuntimeError(f"Failed to read PDF '{path.name}': {exc}") from exc

    if encrypted:
        raise RuntimeError(
            f"Could not extract text from '{path.name}': PDF is password-protected/encrypted."
        )

    if not sections:
        raise RuntimeError(
            f"Could not extract text from '{path.name}': the PDF may contain scanned images only (OCR required)."
        )
    return "\n\n---\n\n".join(sections)


def _local_name(el) -> str:
    tag = getattr(el, "tag", None)
    if not isinstance(tag, str):
        return ""
    return tag.rsplit("}", 1)[-1]


def _xml_paragraph_text(p_el) -> str:
    chunks: list[str] = []
    skip_tags = {
        "pPr",
        "rPr",
        "del",
        "moveFrom",
        "Fallback",
        "drawing",
        "pict",
        "object",
        "txbxContent",
        "instrText",
        "delText",
        "fldChar",
        "softHyphen",
    }

    def _walk(el) -> None:
        for child in el:
            name = _local_name(child)
            if not name or name in skip_tags:
                continue
            if name == "AlternateContent":
                for sub in child:
                    if _local_name(sub) == "Choice":
                        _walk(sub)
                continue
            if name == "sdt":
                for sub in child:
                    if _local_name(sub) == "sdtContent":
                        _walk(sub)
                continue
            if name == "t":
                if child.text:
                    chunks.append(child.text)
                continue
            if name == "tab":
                chunks.append("\t")
                continue
            if name in {"br", "cr"}:
                chunks.append("\n")
                continue
            if name == "noBreakHyphen":
                chunks.append("-")
                continue
            _walk(child)

    _walk(p_el)
    return "".join(chunks)


def _extract_cell_paragraphs(tc_el) -> list[str]:
    paras: list[str] = []

    def _collect(container) -> None:
        for child in container:
            name = _local_name(child)
            if not name or name in {"Fallback", "del", "moveFrom", "tbl", "tcPr"}:
                continue
            if name == "p":
                p_text = _xml_paragraph_text(child).strip()
                if p_text:
                    paras.append(p_text)
            elif name == "sdt":
                for sub in child:
                    if _local_name(sub) == "sdtContent":
                        _collect(sub)
            elif name == "AlternateContent":
                for sub in child:
                    if _local_name(sub) == "Choice":
                        _collect(sub)
            elif name in {"ins", "moveTo", "customXml"}:
                _collect(child)

    _collect(tc_el)
    return paras


def _cell_to_text(cell) -> str:
    parts: list[str] = []
    for p_text in _extract_cell_paragraphs(cell._tc):
        parts.append(re.sub(r"\s*\n\s*", "<br>", p_text))
    for nested in cell.tables:
        nested_seen: set = set()
        for nrow in nested.rows:
            ncells = []
            for ncell in nrow.cells:
                if ncell._tc in nested_seen:
                    continue
                nested_seen.add(ncell._tc)
                ntext = " ".join(
                    re.sub(r"\s*\n\s*", " ", p_text)
                    for p_text in _extract_cell_paragraphs(ncell._tc)
                ).strip()
                if ntext:
                    ncells.append(ntext)
            if ncells:
                parts.append(" / ".join(ncells))
    return "<br>".join(parts).replace("|", r"\|")


def _render_docx_table(table) -> str:
    rows: list[list[str]] = []
    seen_tcs: set = set()
    for row in table.rows:
        cells = []
        for cell in row.cells:
            if cell._tc in seen_tcs:
                cells.append("")
                continue
            seen_tcs.add(cell._tc)
            cells.append(_cell_to_text(cell))
        if any(cells):
            rows.append(cells)

    if not rows:
        return ""

    col_count = max(len(r) for r in rows)
    normalized = [r + [""] * (col_count - len(r)) for r in rows]

    md_lines = [
        "| " + " | ".join(normalized[0]) + " |",
        "| " + " | ".join(["---"] * col_count) + " |",
    ]
    for data_row in normalized[1:]:
        md_lines.append("| " + " | ".join(data_row) + " |")
    return "\n".join(md_lines)


def _find_ppr_element(container, child_local_name: str):
    if container is None:
        return None
    for sub in container:
        if _local_name(sub) == "pPr":
            for child in sub:
                if _local_name(child) == child_local_name:
                    return child
    return None


def _ooxml_val_attr(el) -> str | None:
    if el is None:
        return None
    for k, v in el.attrib.items():
        if k == "val" or k.rsplit("}", 1)[-1] == "val":
            return v
    return None


def _iter_style_chain(style_obj):
    seen: set[int] = set()
    cur = style_obj
    while cur is not None and id(cur) not in seen:
        seen.add(id(cur))
        yield cur
        cur = getattr(cur, "base_style", None)


def _parse_outline_level(container) -> int | None:
    outline_el = _find_ppr_element(container, "outlineLvl")
    val_str = _ooxml_val_attr(outline_el)
    if val_str is None:
        return None
    try:
        lvl = int(val_str)
    except ValueError:
        return None
    return min(lvl + 1, 6) if 0 <= lvl <= 8 else -1


def _has_enabled_num_pr(container) -> bool | None:
    num_pr = _find_ppr_element(container, "numPr")
    if num_pr is None:
        return None
    for child in num_pr:
        if _local_name(child) == "numId" and _ooxml_val_attr(child) == "0":
            return False
    return True


def _extract_docx_heading_level(p_el, style_obj) -> int | None:
    p_lvl = _parse_outline_level(p_el)
    if p_lvl is not None:
        return p_lvl if p_lvl > 0 else None

    for st in _iter_style_chain(style_obj):
        st_lvl = _parse_outline_level(getattr(st, "_element", None))
        if st_lvl is not None:
            return st_lvl if st_lvl > 0 else None
        for candidate in (getattr(st, "name", None), getattr(st, "style_id", None)):
            if candidate:
                m = re.search(r"heading\s*([1-9])", candidate, re.IGNORECASE)
                if m:
                    return min(int(m.group(1)), 6)
    return None


def _is_docx_list_paragraph(p_el, style_obj) -> bool:
    p_num = _has_enabled_num_pr(p_el)
    if p_num is not None:
        return p_num

    for st in _iter_style_chain(style_obj):
        st_num = _has_enabled_num_pr(getattr(st, "_element", None))
        if st_num is not None:
            return st_num
        for candidate in (getattr(st, "name", None), getattr(st, "style_id", None)):
            if candidate and "list" in candidate.lower():
                return True
    return False


def _iter_xml_paragraphs(container):
    for child in container:
        name = _local_name(child)
        if not name or name in {"Fallback", "del", "moveFrom"}:
            continue
        if name == "p":
            yield child
        elif name == "AlternateContent":
            for sub in child:
                if _local_name(sub) == "Choice":
                    yield from _iter_xml_paragraphs(sub)
        elif name == "sdt":
            for sub in child:
                if _local_name(sub) == "sdtContent":
                    yield from _iter_xml_paragraphs(sub)
        else:
            yield from _iter_xml_paragraphs(child)


def _extract_docx_notes(
    doc, rel_suffix: str, item_tag: str, label_prefix: str
) -> list[str]:
    from xml.etree import ElementTree as ET

    notes: list[str] = []
    for rel in doc.part.rels.values():
        if rel.reltype.rsplit("/", 1)[-1] != rel_suffix:
            continue
        try:
            root = ET.fromstring(rel.target_part.blob)
        except Exception:
            continue
        for item in root:
            if _local_name(item) != item_tag:
                continue
            attrs = {k.rsplit("}", 1)[-1]: v for k, v in item.attrib.items()}
            item_type = attrs.get("type", "")
            if item_type in {"separator", "continuationSeparator", "continuationNotice"}:
                continue
            item_id = attrs.get("id", "")
            author = attrs.get("author", "").strip()
            para_texts: list[str] = []
            for p_el in _iter_xml_paragraphs(item):
                p_text = _xml_paragraph_text(p_el).strip()
                if p_text:
                    para_texts.append(re.sub(r"\n+", "\n  ", p_text))
            note_text = "\n  ".join(para_texts).strip()
            if not note_text:
                continue
            if item_id and author:
                notes.append(f"- [{label_prefix} {item_id} ({author})] {note_text}")
            elif item_id:
                notes.append(f"- [{label_prefix} {item_id}] {note_text}")
            else:
                notes.append(f"- {note_text}")
    return notes


def _extract_docx_headers_footers(doc) -> list[str]:
    from xml.etree import ElementTree as ET

    page_num_re = re.compile(
        r"^[-–—|•\s]*(?:page\s*)?\d+(?:\s*(?:of|/)\s*\d+)?[-–—|•\s]*$",
        re.IGNORECASE,
    )
    items: list[str] = []
    seen: set[str] = set()

    def _add_item(raw_text: str) -> None:
        cleaned = re.sub(r"\s+", " ", raw_text).strip()
        if not cleaned or page_num_re.match(cleaned):
            return
        if cleaned not in seen:
            seen.add(cleaned)
            items.append(f"- {cleaned}")

    def _collect_hf(container) -> None:
        for child in container:
            name = _local_name(child)
            if not name or name in {"Fallback", "del", "moveFrom", "tcPr", "tblPr", "tblGrid", "trPr"}:
                continue
            if name == "p":
                _add_item(_xml_paragraph_text(child))
            elif name == "tbl":
                for row in child:
                    if _local_name(row) != "tr":
                        continue
                    row_cells: list[str] = []
                    for tc in row:
                        if _local_name(tc) != "tc":
                            continue
                        cell_text = " ".join(_extract_cell_paragraphs(tc)).strip()
                        if cell_text:
                            row_cells.append(cell_text)
                    if row_cells:
                        _add_item(" | ".join(row_cells))
            elif name == "sdt":
                for sub in child:
                    if _local_name(sub) == "sdtContent":
                        _collect_hf(sub)
            elif name == "AlternateContent":
                for sub in child:
                    if _local_name(sub) == "Choice":
                        _collect_hf(sub)
            elif name in {"ins", "moveTo", "customXml"}:
                _collect_hf(child)

    for rel in doc.part.rels.values():
        rel_type = rel.reltype.rsplit("/", 1)[-1]
        if rel_type not in {"header", "footer"}:
            continue
        try:
            root = ET.fromstring(rel.target_part.blob)
        except Exception:
            continue
        _collect_hf(root)

    return items


def extract_docx(path: Path) -> str:
    try:
        from docx import Document
        from docx.oxml.table import CT_Tbl
        from docx.oxml.text.paragraph import CT_P
        from docx.table import Table
        from docx.text.paragraph import Paragraph
    except ImportError as exc:
        raise RuntimeError(
            "To read .docx files, install the package: python3 -m pip install \"python-docx>=1.1\""
        ) from exc

    def _iter_txbx_elements(el):
        for sub in el:
            local_name = _local_name(sub)
            if not local_name or local_name in {"Fallback", "del", "moveFrom"}:
                continue
            if local_name == "AlternateContent":
                for choice in sub:
                    if _local_name(choice) == "Choice":
                        yield from _iter_txbx_elements(choice)
                continue
            if local_name == "txbxContent":
                yield from _iter_docx_elements(sub)
            else:
                yield from _iter_txbx_elements(sub)

    def _iter_docx_elements(parent_el):
        for child in parent_el:
            local_name = _local_name(child)
            if not local_name or local_name in {"Fallback", "del", "moveFrom"}:
                continue
            if local_name == "AlternateContent":
                for choice in child:
                    if _local_name(choice) == "Choice":
                        yield from _iter_docx_elements(choice)
            elif local_name == "p":
                yield child
                yield from _iter_txbx_elements(child)
            elif local_name == "tbl":
                yield child
                yield from _iter_txbx_elements(child)
            elif local_name == "sdt":
                for sub in child:
                    if _local_name(sub) == "sdtContent":
                        yield from _iter_docx_elements(sub)
            elif local_name in {"ins", "moveTo", "customXml"}:
                yield from _iter_docx_elements(child)

    try:
        doc = Document(path)
    except Exception as exc:
        raise RuntimeError(f"Failed to read DOCX '{path.name}': {exc}") from exc

    blocks: list[str] = []

    for child in _iter_docx_elements(doc.element.body):
        if isinstance(child, CT_P):
            text = _xml_paragraph_text(child).strip()
            if not text:
                continue
            p = Paragraph(child, doc)
            heading_level = _extract_docx_heading_level(child, p.style)
            if heading_level is not None:
                blocks.append(f"{'#' * heading_level} {text}")
            elif _is_docx_list_paragraph(child, p.style):
                blocks.append(f"- {text}")
            else:
                blocks.append(text)
        elif isinstance(child, CT_Tbl):
            md_table = _render_docx_table(Table(child, doc))
            if md_table:
                blocks.append(md_table)

    headers_footers = _extract_docx_headers_footers(doc)
    if headers_footers:
        blocks.append("## Document Headers & Footers\n\n" + "\n".join(headers_footers))

    footnotes = _extract_docx_notes(doc, "footnotes", "footnote", "Footnote")
    if footnotes:
        blocks.append("## Footnotes\n\n" + "\n".join(footnotes))

    endnotes = _extract_docx_notes(doc, "endnotes", "endnote", "Endnote")
    if endnotes:
        blocks.append("## Endnotes\n\n" + "\n".join(endnotes))

    comments = _extract_docx_notes(doc, "comments", "comment", "Comment")
    if comments:
        blocks.append("## Comments\n\n" + "\n".join(comments))

    if not blocks:
        raise RuntimeError(f"Document '{path.name}' contains no extractable text or tables.")
    return "\n\n".join(blocks)


def _read_plain_text(path: Path) -> str:
    raw_bytes = path.read_bytes()
    if raw_bytes.startswith((b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")):
        return raw_bytes.decode("utf-32")
    if raw_bytes.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw_bytes.decode("utf-16")
    try:
        return raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        pref_enc = locale.getpreferredencoding(False) or ""
        norm_pref = pref_enc.lower().replace("-", "").replace("_", "")
        candidates: list[str] = []
        if norm_pref and norm_pref not in {
            "utf8",
            "ascii",
            "ansix3.41968",
            "cp1252",
            "windows1252",
        }:
            candidates.append(pref_enc)
        if (
            re.search(rb"[\xc0-\xff]{4,}", raw_bytes)
            or len(re.findall(rb"[\xc0-\xff]{3,}", raw_bytes)) >= 2
        ):
            candidates.extend(["cp1251", "cp1252"])
        else:
            candidates.extend(["cp1252", "cp1251"])

        last_err: UnicodeDecodeError | LookupError | None = None
        for enc in candidates:
            try:
                return raw_bytes.decode(enc)
            except (UnicodeDecodeError, LookupError) as exc:
                last_err = exc
        if last_err is not None:
            raise last_err
        return raw_bytes.decode("cp1252")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Extract PDF/DOCX spec to clean Markdown.")
    parser.add_argument(
        "--input", required=True, help="Path to input .pdf/.docx/.txt/.md/.markdown"
    )
    parser.add_argument("--output", required=True, help="Path to output .md file")
    args = parser.parse_args()

    in_path = Path(args.input)
    if not in_path.exists():
        print(f"[ERROR] Input file not found: {in_path}", file=sys.stderr)
        sys.exit(1)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    ext = in_path.suffix.lower()
    try:
        if ext == ".pdf":
            content = extract_pdf(in_path)
        elif ext == ".docx":
            content = extract_docx(in_path)
        elif ext in {".txt", ".md", ".markdown"}:
            content = clean_plain_text(_read_plain_text(in_path))
        else:
            raise ValueError(
                f"Unsupported file format: {ext} (expected .pdf, .docx, .txt, .md, or .markdown)"
            )
    except (RuntimeError, ValueError, OSError, UnicodeDecodeError, LookupError) as err:
        print(f"[ERROR] {err}", file=sys.stderr)
        sys.exit(1)

    out_path.write_text(content, encoding="utf-8")
    est_tokens = max(1, len(content) // 3)
    print(f"[OK] Extracted {in_path.name} -> {out_path} (~{est_tokens:,} tokens)")


if __name__ == "__main__":
    main()