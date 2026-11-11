"""Tests for corpus-isolated outline resolution and parse metadata."""

from __future__ import annotations

import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import default_outlines as do
import irac_engine as engine


def test_resolve_outline_none():
    excerpts, label = engine.resolve_outline_excerpts("Contracts", "facts", "none")
    assert excerpts == ""
    assert label == "none"


def test_resolve_outline_bundled_ignores_user_cache(tmp_path, monkeypatch):
    bundled = "BUNDLED OUTLINE MARKER for contracts eval isolation.\n" * 20
    user = "USER CACHE MUST NOT APPEAR IN BUNDLED EVALS\n" * 20

    monkeypatch.setattr(do, "OUTLINE_DIR", tmp_path / "user_outlines")
    do.OUTLINE_DIR.mkdir(parents=True, exist_ok=True)
    (do.OUTLINE_DIR / "Contracts.txt").write_text(user, encoding="utf-8")

    # Point bundled dir at a temp pack so we do not depend on repo file size.
    bundled_dir = tmp_path / "bundled"
    bundled_dir.mkdir()
    (bundled_dir / "Contracts.txt").write_text(bundled, encoding="utf-8")
    monkeypatch.setattr(do, "BUNDLED_OUTLINE_DIR", bundled_dir)

    excerpts, label = engine.resolve_outline_excerpts(
        "Contracts", "offer acceptance", "bundled"
    )
    assert "BUNDLED OUTLINE MARKER" in excerpts
    assert "USER CACHE MUST NOT APPEAR" not in excerpts
    assert label == "bundled"
    assert "[…truncated…]" not in excerpts


def test_resolve_outline_bundled_never_imports_private(monkeypatch):
    import builtins

    real_import = builtins.__import__

    def guarded(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "private_outlines" or name.startswith("private_outlines."):
            raise AssertionError("private_outlines must not be imported for bundled")
        return real_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", guarded)
    engine.resolve_outline_excerpts("Contracts", "offer acceptance", "bundled")


def test_parse_irreac_meta_marks_repair():
    raw = '{"issue":"I","rule_statement":"R","rule_exploration":"E","application":"A","conclusion":"'
    out, meta = engine._parse_irreac_json_meta(raw, raw_output=raw)
    assert out.issue == "I"
    assert meta["parse_ok"] is True
    assert meta["parse_repaired"] is True


def test_empty_json_object_is_not_clean_completion():
    raw = "{}"
    with mock.patch("irac_engine.llm_client.chat") as mock_chat:
        mock_chat.return_value = {
            "message": {"content": raw},
            "done_reason": "stop",
        }
        out, meta = engine.generate_irreac_recorded("facts", "Contracts", "none")
    assert meta["parse_ok"] is True
    assert meta["clean_completion"] is False
    assert not (out.issue or out.rule_statement or out.application or out.conclusion)


def test_length_stop_is_not_clean_completion():
    raw = (
        '{"issue":"I","rule_statement":"R","rule_exploration":"E",'
        '"application":"A","conclusion":"C","tips":["T"]}'
    )
    with mock.patch("irac_engine.llm_client.chat") as mock_chat:
        mock_chat.return_value = {
            "message": {"content": raw},
            "done_reason": "length",
            "prompt_eval_count": 100,
            "eval_count": 50,
            "total_duration": 9,
        }
        _out, meta = engine.generate_irreac_recorded("facts", "Contracts", "none")
    assert meta["parse_ok"] is True
    assert meta["done_reason"] == "length"
    assert meta["clean_completion"] is False


def test_recorded_parse_failure_returns_meta_instead_of_raising():
    with mock.patch("irac_engine.llm_client.chat") as mock_chat:
        mock_chat.return_value = {
            "message": {"content": "not valid json"},
            "done_reason": "stop",
            "total_duration": 42,
            "prompt_eval_count": 7,
        }
        out, meta = engine.generate_irreac_recorded("facts", "Contracts", "none")
    assert meta["parse_ok"] is False
    assert meta["raw_response"] == "not valid json"
    assert meta["total_duration_ns"] == 42
    assert meta["prompt_eval_count"] == 7
    assert meta["prompt_sha256"]
    assert meta["effective_options"]["num_predict"] == 1536
    raw = (
        '{"issue":"I","rule_statement":"R","rule_exploration":"E",'
        '"application":"A","conclusion":"C","tips":["T"]}'
    )
    out, meta = engine._parse_irreac_json_meta(raw, raw_output=raw)
    assert out.conclusion == "C"
    assert meta["parse_ok"] is True
    assert meta["parse_repaired"] is False
    assert meta["parse_partial"] is False


def test_recorded_resolves_outline_excerpts_once(monkeypatch):
    calls = {"n": 0}
    real = engine.resolve_outline_excerpts

    def counting(*args, **kwargs):
        calls["n"] += 1
        return real(*args, **kwargs)

    monkeypatch.setattr(engine, "resolve_outline_excerpts", counting)
    raw = (
        '{"issue":"I","rule_statement":"R","rule_exploration":"E",'
        '"application":"A","conclusion":"C","tips":["T"]}'
    )
    with mock.patch("irac_engine.llm_client.chat") as mock_chat:
        mock_chat.return_value = {
            "message": {"content": raw},
            "done_reason": "stop",
            "prompt_eval_count": 80,
            "prompt_eval_cached_count": 20,
        }
        _out, meta = engine.generate_irreac_recorded("facts", "Contracts", "none")
    assert calls["n"] == 1
    assert meta["prompt_eval_cached_count"] == 20
    assert "admission" in meta


def test_recorded_rejects_oversized_facts_without_calling_chat():
    huge = "word " * 8000
    with mock.patch("irac_engine.llm_client.chat") as mock_chat:
        out, meta = engine.generate_irreac_recorded(huge, "Contracts", "none")
    mock_chat.assert_not_called()
    assert meta["parse_ok"] is False
    assert meta["clean_completion"] is False
    assert meta["admission"]["rejected"] is True
    assert not (out.issue or out.application)


def test_load_bundled_ignores_user_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(do, "OUTLINE_DIR", tmp_path / "user")
    do.OUTLINE_DIR.mkdir()
    (do.OUTLINE_DIR / "Torts.txt").write_text("USER ONLY", encoding="utf-8")
    bundled_dir = tmp_path / "bundled"
    bundled_dir.mkdir()
    (bundled_dir / "Torts.txt").write_text("BUNDLED ONLY", encoding="utf-8")
    monkeypatch.setattr(do, "BUNDLED_OUTLINE_DIR", bundled_dir)
    assert do.load_bundled("Torts") == "BUNDLED ONLY"
    assert do.load("Torts") == "USER ONLY"
