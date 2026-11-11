"""Contract tests for fail-loud setup.sh model selection."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_setup_sh_requires_explicit_base_and_does_not_silently_use_mlx():
    text = (ROOT / "setup.sh").read_text(encoding="utf-8")
    assert "IRAC_BASE_MODEL" in text
    assert "qwen3.5:9b" in text
    assert "using installed qwen3.5:9b-mlx as base" not in text
    assert "last-setup-model-identity.json" in text
    assert "last-setup-base-model.txt" in text
    assert "ollama show irac-coach" in text
    assert "grep -q 'irac-coach'" not in text
