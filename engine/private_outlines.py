"""Private, user-owned outlines that never enter the repo.

One markdown file per area under ~/.legaldoomscrolling/private_outlines/. Files are
created by scripts/import_private_outline.py from the user's own PDFs or DOCX
files and are read only by the local engine when outline_source="default".
MCP mode keeps outline_source="none", so this text never reaches a host agent.

Commercial outlines run 40k-80k characters while the generation prompt has a
~6k-character budget, so callers ask for `excerpt_for(area, query)` and get only
the sections whose headings and bodies overlap the fact pattern.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import List, Tuple

from data_paths import resolve_data_root

PRIVATE_DIR = resolve_data_root() / "private_outlines"

# Prompt budget shared with irac_engine._build_generate_prompt.
EXCERPT_BUDGET = 6000
TRUNCATION_MARK = "\n[…truncated…]"

_HEADING_RE = re.compile(r"^#{1,3}\s+\S")
_WORD_RE = re.compile(r"[a-z][a-z'-]{3,}")
_STOPWORDS = frozenset(
    "that this with from have were will their there which would about into "
    "when what they them then than been being also does under after before "
    "because while where each other such only shall must upon these those "
    "plaintiff defendant court state issue whether facts rule".split()
)


def _slug(area: str) -> str:
    return area.replace(" ", "_").replace("/", "_")


def path(area: str) -> Path:
    return PRIVATE_DIR / f"{_slug(area)}.md"


def exists(area: str) -> bool:
    return path(area).is_file()


def load(area: str) -> str:
    p = path(area)
    if not p.is_file():
        return ""
    try:
        return p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def save(area: str, text: str) -> Path:
    PRIVATE_DIR.mkdir(parents=True, exist_ok=True)
    try:
        PRIVATE_DIR.chmod(0o700)
    except OSError:
        pass
    p = path(area)
    p.write_text(text, encoding="utf-8")
    try:
        os.chmod(p, 0o600)
    except OSError:
        pass
    return p


def split_sections(text: str) -> List[str]:
    """Split markdown into sections, each starting at a #/##/### heading.

    Text before the first heading is its own section so nothing is lost.
    """
    sections: List[List[str]] = []
    current: List[str] = []
    for line in text.splitlines():
        if _HEADING_RE.match(line) and current:
            sections.append(current)
            current = []
        current.append(line)
    if current:
        sections.append(current)
    return ["\n".join(lines).strip() for lines in sections if "".join(lines).strip()]


def _keywords(text: str) -> set:
    return {w for w in _WORD_RE.findall(text.lower()) if w not in _STOPWORDS}


def select_sections(text: str, query: str, budget: int = EXCERPT_BUDGET) -> str:
    """Return the sections most relevant to `query`, within `budget` characters.

    Sections are scored by distinct query keywords they contain; headings count
    double because a matching heading is the strongest signal of the right
    topic. Ties keep document order. With no keyword overlap at all the first
    sections are returned so the caller still gets the outline's opening rules.
    """
    if not text.strip():
        return ""
    sections = split_sections(text)
    query_words = _keywords(query)

    scored: List[Tuple[int, int, str]] = []
    for index, section in enumerate(sections):
        heading, _, body = section.partition("\n")
        heading_hits = len(_keywords(heading) & query_words)
        body_hits = len(_keywords(body) & query_words)
        scored.append((heading_hits * 2 + body_hits, index, section))

    if any(score > 0 for score, _, _ in scored):
        ordered = sorted(scored, key=lambda item: (-item[0], item[1]))
        ordered = [item for item in ordered if item[0] > 0]
    else:
        ordered = scored

    chosen: List[Tuple[int, str]] = []
    used = 0
    for _, index, section in ordered:
        cost = len(section) + 2
        if used + cost > budget:
            if not chosen:
                # Even the best section is over budget: hard-cut it.
                cut = section[: max(0, budget - len(TRUNCATION_MARK))] + TRUNCATION_MARK
                return cut
            continue
        chosen.append((index, section))
        used += cost
    chosen.sort()
    return "\n\n".join(section for _, section in chosen)


def excerpt_for(area: str, query: str, budget: int = EXCERPT_BUDGET) -> str:
    """Relevant excerpt of the user's private outline for `area`, or ""."""
    return select_sections(load(area), query, budget)


def available_areas() -> List[str]:
    """Area names that have a private outline file on disk."""
    if not PRIVATE_DIR.is_dir():
        return []
    names: List[str] = []
    for path in sorted(PRIVATE_DIR.glob("*.md")):
        names.append(path.stem.replace("_", " "))
    return names


def headings(area: str, limit: int = 80) -> List[str]:
    """Heading titles from the private outline, document order, capped."""
    text = load(area)
    if not text:
        return []
    out: List[str] = []
    for line in text.splitlines():
        if not _HEADING_RE.match(line):
            continue
        title = line.lstrip("#").strip()
        if title:
            out.append(title)
        if len(out) >= limit:
            break
    return out
