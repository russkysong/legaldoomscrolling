#!/usr/bin/env python3
"""Convert your own outline files into a private markdown outline for one area.

Usage:
    python scripts/import_private_outline.py "Evidence" themis.pdf barbri.pdf
    python scripts/import_private_outline.py "Torts" "dump.zip::outline/Quimbee TORTS.pdf"

Accepts .pdf, .docx, .txt, .md, or a `archive.zip::member/path` reference.
Output goes to ~/.legaldoomscrolling/private_outlines/<Area>.md and nowhere else. The
repo never sees this text; only the local engine reads it.

Headings are recovered heuristically (short title-case or ALL-CAPS lines, and
numbered "1." / "A." / "I." lines) so private_outlines.select_sections() can
pick topic slices instead of the first 6,000 characters.
"""

from __future__ import annotations

import io
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import private_outlines  # noqa: E402

MAX_HEADING_CHARS = 90
_NUMBERED_RE = re.compile(r"^\s*(?:[IVX]{1,4}\.|[A-Z]\.|\d{1,2}(?:\.\d{1,2})*\.?)\s+\S")
_PAGE_NOISE_RE = re.compile(
    r"^\s*(?:page\s+\d+|\d{1,3}|\d{1,3}\s*\|\s*©.*|©.*|all rights reserved.*|www\.\S+)\s*$", re.I
)
# Table-of-contents rows ("Complete Defense 122") add fake headings with no body.
# "RULE 803" / "FRE 403" / "§ 12" end in a number too, so those stay.
_TOC_ROW_RE = re.compile(r"^(?P<title>\S.*?)(?:\.{2,}|\s)(?P<page>\d{1,3})\s*$")
_RULE_TAIL_RE = re.compile(r"(?:rule|fre|frcp|§|section|sec\.|amendment|u\.s\.c\.|art\.|article|ch\.|chapter)\s*$", re.I)


def _is_toc_row(line: str) -> bool:
    m = _TOC_ROW_RE.match(line)
    if not m:
        return False
    return not _RULE_TAIL_RE.search(m.group("title"))


def _pdf_text(path: Path) -> str:
    # Plain mode (no -layout) reads multi-column bar outlines column by column;
    # -layout interleaves the columns line by line.
    try:
        return subprocess.run(
            ["pdftotext", str(path), "-"],
            check=True, capture_output=True, text=True,
        ).stdout
    except (FileNotFoundError, subprocess.CalledProcessError):
        import fitz  # PyMuPDF fallback

        with fitz.open(path) as doc:
            return "\n".join(page.get_text() for page in doc)


def _docx_text(path: Path) -> str:
    import docx

    document = docx.Document(str(path))
    lines = []
    for paragraph in document.paragraphs:
        style = (paragraph.style.name or "").lower() if paragraph.style else ""
        text = paragraph.text.strip()
        if not text:
            continue
        if style.startswith("heading"):
            level = "".join(ch for ch in style if ch.isdigit()) or "2"
            lines.append("#" * min(int(level) + 1, 3) + " " + text)
        else:
            lines.append(text)
    return "\n".join(lines)


def extract_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return _pdf_text(path)
    if suffix == ".docx":
        return _docx_text(path)
    if suffix in {".txt", ".md"}:
        return path.read_text(encoding="utf-8", errors="replace")
    raise SystemExit(f"Unsupported file type: {path}")


def _looks_like_heading(line: str) -> bool:
    stripped = line.strip()
    if not stripped or len(stripped) > MAX_HEADING_CHARS or stripped.endswith((".", ",", ";")):
        return False
    letters = [c for c in stripped if c.isalpha()]
    if len(letters) < 3:
        return False
    if _NUMBERED_RE.match(stripped):
        return True
    if stripped.isupper():
        return True
    words = stripped.split()
    title_case = sum(1 for w in words if w[:1].isupper())
    return len(words) <= 8 and title_case >= max(1, len(words) - 1)


def to_markdown(raw: str) -> str:
    """Normalize extracted text: drop page noise, mark headings, squeeze blanks."""
    out = []
    blank = False
    for line in raw.splitlines():
        line = line.rstrip()
        if not line.strip():
            if not blank and out:
                out.append("")
            blank = True
            continue
        blank = False
        if _PAGE_NOISE_RE.match(line):
            continue
        if len(line) <= MAX_HEADING_CHARS and _is_toc_row(line):
            continue
        if line.lstrip().startswith("#"):
            out.append(line.strip())
        elif _looks_like_heading(line):
            out.append("## " + re.sub(r"\s+", " ", line.strip()))
        else:
            out.append(re.sub(r"\s+", " ", line.strip()))
    return "\n".join(out).strip() + "\n"


def resolve_source(spec: str) -> tuple[Path, str]:
    """Return (local path, display name). Zip members are extracted to a tempdir."""
    if "::" in spec:
        archive, member = spec.split("::", 1)
        with zipfile.ZipFile(archive) as zf:
            data = zf.read(member)
        tmp_dir = Path(tempfile.mkdtemp(prefix="irac-outline-"))
        target = tmp_dir / Path(member).name
        target.write_bytes(data)
        return target, Path(member).name
    path = Path(spec).expanduser()
    if not path.is_file():
        raise SystemExit(f"Not a file: {spec}")
    return path, path.name


def main(argv: list[str]) -> None:
    if len(argv) < 3:
        print(__doc__.strip())
        sys.exit(1)
    area, specs = argv[1], argv[2:]
    blocks = []
    for spec in specs:
        local, name = resolve_source(spec)
        body = to_markdown(extract_text(local))
        blocks.append(f"# Source: {name}\n\n{body}")
        print(f"  {name}: {len(body):,} chars, {body.count(chr(10) + '## ')} headings")
    text = "\n\n".join(blocks)
    out = private_outlines.save(area, text)
    print(f"Wrote {len(text):,} chars to {out}")


if __name__ == "__main__":
    main(sys.argv)
