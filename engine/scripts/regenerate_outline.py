#!/usr/bin/env python3
"""Regenerate a single outline in the user cache.

Usage:
    python scripts/regenerate_outline.py "Constitutional Law"

This overwrites the cached outline in ~/.legaldoomscrolling/default_outlines/.
It does NOT modify bundled project files under default_outlines/.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure we can import from the project root
sys.path.insert(0, str(Path(__file__).parent.parent))

from default_outlines import regenerate


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python scripts/regenerate_outline.py 'Area of Law'")
        print("Example: python scripts/regenerate_outline.py 'Constitutional Law'")
        sys.exit(1)

    area = sys.argv[1]
    print(f"Regenerating outline for: {area}...")
    text = regenerate(area)
    if not text.strip():
        print("Generation failed — is Ollama running?")
        sys.exit(1)

    print(f"Outline regenerated ({len(text)} chars).")
    print("Saved to user cache: ~/.legaldoomscrolling/default_outlines/")


if __name__ == "__main__":
    main()
