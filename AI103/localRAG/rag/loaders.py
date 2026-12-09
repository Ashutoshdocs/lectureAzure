"""Turn files into plain text. Each loader returns a list of (text, metadata)
sections; PDFs return one section per page so answers can cite page numbers."""
import csv
import html
import re
from pathlib import Path

Section = tuple[str, dict]


def _load_pdf(path: Path) -> list[Section]:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    sections = []
    for i, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            sections.append((text, {"page": i}))
    return sections


def _load_docx(path: Path) -> list[Section]:
    import docx

    doc = docx.Document(str(path))
    parts = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text.strip() for cell in row.cells))
    return [("\n\n".join(parts), {})]


def _load_text(path: Path) -> list[Section]:
    return [(path.read_text(encoding="utf-8", errors="ignore"), {})]


def _load_csv(path: Path) -> list[Section]:
    with path.open(encoding="utf-8", errors="ignore", newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        return []
    header, lines = rows[0], []
    for row in rows[1:]:
        lines.append("; ".join(f"{h}: {v}" for h, v in zip(header, row) if v))
    return [("\n".join(lines), {})]


def _load_html(path: Path) -> list[Section]:
    raw = path.read_text(encoding="utf-8", errors="ignore")
    raw = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", raw)
    raw = re.sub(r"(?i)<br\s*/?>|</(p|div|h[1-6]|li|tr)>", "\n", raw)
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    return [(text, {})]


LOADERS = {
    ".pdf": _load_pdf,
    ".docx": _load_docx,
    ".txt": _load_text,
    ".md": _load_text,
    ".markdown": _load_text,
    ".csv": _load_csv,
    ".html": _load_html,
    ".htm": _load_html,
}


def load_file(path: Path) -> list[Section]:
    loader = LOADERS.get(path.suffix.lower())
    if loader is None:
        raise ValueError(f"Unsupported file type: {path.suffix}")
    return loader(path)
