#!/usr/bin/env python3
"""Generate built-in AI outlines for all supported areas of law.

Usage:
    python scripts/generate_builtin_outlines.py

This will call your local Ollama model once per area (~30–60s each).
Results are written to default_outlines/{Area}.txt.

Requires: Ollama running, qwen3.5:9b model available (or irac-coach if already built).
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure we can import from the project root
sys.path.insert(0, str(Path(__file__).parent.parent))

from irac_engine import AREAS_OF_LAW, generate_default_outline


def main() -> None:
    out_dir = Path(__file__).parent.parent / "default_outlines"
    out_dir.mkdir(exist_ok=True)

    print(f"Generating outlines for {len(AREAS_OF_LAW)} areas...")
    print("(Each takes ~30–60s depending on your machine)\n")

    for area in AREAS_OF_LAW:
        dest = out_dir / f"{area.replace(' ', '_').replace('/', '_')}.txt"
        if dest.exists():
            print(f"  ✓ {area}: already exists at {dest.name}")
            continue

        print(f"  → Generating {area}...", end=" ", flush=True)
        try:
            text = generate_default_outline(area)
            # Prepend a clear AI-generated header
            header = f"# {area} Outline\n\n"
            header += "> **AI-Generated.** This outline was produced by a local LLM (Qwen 3.5).\n\n"
            dest.write_text(header + text)
            print(f"saved ({len(text)} chars)")
        except Exception as exc:
            print(f"FAILED: {exc}")

    print("\nDone.")
    print(f"Outlines saved to: {out_dir}")
    print(f"Next steps:")
    print(f"  1. Review the generated files.")
    print(f"  2. Add your own outlines to the same folder.")
    print(f"  3. git add default_outlines/*.txt")


if __name__ == "__main__":
    main()
