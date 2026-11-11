"""Offline tests for scripts/run_live_evals.py argument handling.

These tests never call Ollama. They exercise the CLI parser and selection
logic using mocked fixtures.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest import mock

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import scripts.run_live_evals as runner


@pytest.fixture
def sample_fixtures(tmp_path):
    data = {
        "note": "test fixtures",
        "fixtures": [
            {"id": "contracts_01", "area": "Contracts", "facts": "f1", "expected_issues": ["i1"], "expected_rules": ["r1"]},
            {"id": "contracts_02", "area": "Contracts", "facts": "f2", "expected_issues": ["i2"], "expected_rules": ["r2"]},
            {"id": "torts_01", "area": "Torts", "facts": "f3", "expected_issues": ["i3"], "expected_rules": ["r3"]},
            {"id": "torts_02", "area": "Torts", "facts": "f4", "expected_issues": ["i4"], "expected_rules": ["r4"]},
        ],
    }
    p = tmp_path / "fixtures.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    return p


def _args(**kwargs):
    defaults = {
        "limit": runner.DEFAULT_LIMIT,
        "all": False,
        "area": "",
        "format": "table",
        "json_out": "",
        "outline_source": "none",
        "timeout": 180.0,
    }
    defaults.update(kwargs)
    return mock.MagicMock(**defaults)


def test_select_fixtures_default_limit(sample_fixtures, monkeypatch):
    monkeypatch.setattr(runner, "FIXTURES_PATH", sample_fixtures)
    fixtures = runner._load_fixtures()
    selected = runner._select_fixtures(fixtures, _args(limit=2))
    assert [f["id"] for f in selected] == ["contracts_01", "contracts_02"]


def test_select_fixtures_all(sample_fixtures, monkeypatch):
    monkeypatch.setattr(runner, "FIXTURES_PATH", sample_fixtures)
    fixtures = runner._load_fixtures()
    selected = runner._select_fixtures(fixtures, _args(all=True))
    assert len(selected) == 4


def test_select_fixtures_filter_area(sample_fixtures, monkeypatch):
    monkeypatch.setattr(runner, "FIXTURES_PATH", sample_fixtures)
    fixtures = runner._load_fixtures()
    selected = runner._select_fixtures(fixtures, _args(area="Torts", all=True))
    assert {f["area"] for f in selected} == {"Torts"}
    assert [f["id"] for f in selected] == ["torts_01", "torts_02"]


def test_select_fixtures_no_match_returns_empty(sample_fixtures, monkeypatch):
    monkeypatch.setattr(runner, "FIXTURES_PATH", sample_fixtures)
    fixtures = runner._load_fixtures()
    selected = runner._select_fixtures(fixtures, _args(area="Evidence", all=True))
    assert selected == []


def test_main_with_area_filter_no_match_exits_1(capsys, sample_fixtures, monkeypatch):
    monkeypatch.setattr(runner, "FIXTURES_PATH", sample_fixtures)
    code = runner.main(["--area", "Evidence"])
    captured = capsys.readouterr()
    assert code == 1
    assert "No fixtures matched" in captured.err


def test_summarize_scores_reports_by_area():
    scores = [
        {"passed": True, "area": "Contracts", "issue_score": 0.8, "rule_score": 0.7},
        {"passed": False, "area": "Torts", "issue_score": 0.3, "rule_score": 0.4},
    ]
    summary = runner.summarize_scores(scores)
    assert summary["total"] == 2
    assert summary["by_area"]["Contracts"]["passed"] == 1
    assert summary["by_area"]["Torts"]["failed"] == 1


def test_print_markdown_format(capsys):
    scores = [
        {
            "fixture_id": "c1",
            "area": "Contracts",
            "outline_source": "none",
            "passed": True,
            "clean_completion": True,
            "issue_score": 0.75,
            "rule_score": 0.8,
            "failure_reasons": [],
        },
    ]
    runner._print_table(scores, _args(format="markdown"))
    captured = capsys.readouterr()
    assert "| fixture |" in captured.out
    assert "| c1 |" in captured.out


def test_sources_for_run_pair_alternates():
    assert runner._sources_for_run("pair", 0) == ["none", "bundled"]
    assert runner._sources_for_run("pair", 1) == ["bundled", "none"]
    assert runner._sources_for_run("none", 0) == ["none"]
    assert runner._sources_for_run("bundled", 3) == ["bundled"]


def test_outline_source_cli_rejects_default():
    with pytest.raises(SystemExit):
        runner.main(["--outline-source", "default"])


def test_main_pair_records_both_sources(sample_fixtures, monkeypatch, tmp_path):
    monkeypatch.setattr(runner, "FIXTURES_PATH", sample_fixtures)
    monkeypatch.setattr(runner, "inspect_installed_model", lambda *_a, **_k: {"name": "irac-coach"})
    monkeypatch.setattr(runner, "_modelfile_sha256", lambda: "mf-sha")
    monkeypatch.setattr(runner, "_setup_modelfile_sha_recorded", lambda: "setup-sha")

    fake = mock.MagicMock()
    fake.issue = "issue"
    fake.rule_statement = "rule"
    fake.rule_exploration = "explore"
    fake.application = "app"
    fake.conclusion = "concl"
    fake.tips = ["tips"]

    def _recorded(**kwargs):
        src = kwargs["outline_source"]
        return fake, {
            "outline_source_effective": src if src != "bundled" else "bundled",
            "outline_excerpt_chars": 10 if src == "bundled" else 0,
            "prompt_chars": 100,
            "prompt_version": "test",
            "done_reason": "stop",
            "prompt_eval_count": 1,
            "prompt_eval_cached_count": 4,
            "eval_count": 2,
            "total_duration_ns": 3,
            "load_duration_ns": 4,
            "admission": {"rejected": False, "excerpts_trimmed": False},
            "possible_input_truncation": False,
            "parse_ok": True,
            "parse_repaired": False,
            "parse_partial": False,
            "clean_completion": True,
            "raw_response": "{}",
        }

    monkeypatch.setattr(runner, "generate_irreac_recorded", _recorded)
    monkeypatch.setattr(
        runner,
        "score_generated_answer",
        lambda result, fx, outline_text="": {
            "fixture_id": fx["id"],
            "area": fx["area"],
            "required_sections_ok": True,
            "issue_hits": 1,
            "issue_total": 1,
            "rule_hits": 1,
            "rule_total": 1,
            "issue_score": 1.0,
            "rule_score": 1.0,
            "outline_quote_violation": False,
            "citation_warning_count": 0,
            "passed": True,
            "failure_reasons": [],
        },
    )
    out = tmp_path / "out.json"
    code = runner.main(
        ["--limit", "1", "--outline-source", "pair", "--json-out", str(out)]
    )
    assert code == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    sources = [s["outline_source"] for s in report["scores"]]
    assert sources == ["none", "bundled"]
    assert report["run"]["corpus_hash"]
    assert report["run"]["prompt_version"]
    assert report["summary"]["clean_completions"] == 2
    assert report["scores"][0]["first_call"] is True
    assert report["scores"][1]["first_call"] is False
    assert "cold_start" not in report["scores"][0]
    assert report["scores"][0]["prompt_eval_cached_count"] == 4
    assert report["scores"][0]["admission"]["rejected"] is False
    assert report["scores"][0]["possible_input_truncation"] is False


def test_length_stop_fails_individual_row(sample_fixtures, monkeypatch, tmp_path):
    """Keyword-passing answers stopped by length must not count as passed."""
    monkeypatch.setattr(runner, "FIXTURES_PATH", sample_fixtures)
    monkeypatch.setattr(runner, "inspect_installed_model", lambda *_a, **_k: {"name": "irac-coach"})
    monkeypatch.setattr(runner, "_modelfile_sha256", lambda: "")
    monkeypatch.setattr(runner, "_setup_modelfile_sha_recorded", lambda: "")

    fake = mock.MagicMock()
    fake.issue = "i1 present in issue"
    fake.rule_statement = "r1 present in rule"
    fake.rule_exploration = "explore"
    fake.application = "application text"
    fake.conclusion = "conclusion text"
    fake.tips = []

    def _recorded(**kwargs):
        return fake, {
            "outline_source_effective": "none",
            "outline_excerpt": "",
            "outline_excerpt_chars": 0,
            "outline_excerpt_sha256": "e3b0c44298fc1c149afbf4c8996fb924",
            "prompt": "PROMPT TEXT",
            "prompt_chars": 11,
            "prompt_sha256": "abc",
            "prompt_version": "test",
            "done_reason": "length",
            "prompt_eval_count": 8,
            "eval_count": 40,
            "total_duration_ns": 50,
            "load_duration_ns": 1,
            "parse_ok": True,
            "parse_repaired": False,
            "parse_partial": False,
            "clean_completion": False,
            "raw_response": '{"issue":"i1 present in issue"}',
            "effective_options": {"num_predict": 1536},
        }

    monkeypatch.setattr(runner, "generate_irreac_recorded", _recorded)
    out = tmp_path / "out.json"
    code = runner.main(["--limit", "1", "--json-out", str(out)])
    assert code == 1
    report = json.loads(out.read_text(encoding="utf-8"))
    row = report["scores"][0]
    assert row["passed"] is False
    assert row["clean_completion"] is False
    assert row["failure_reasons"]
    assert any(
        "length" in r.lower() or "clean" in r.lower() or "incomplete" in r.lower()
        for r in row["failure_reasons"]
    )


def test_irrecoverable_parse_keeps_timing_and_raw(sample_fixtures, monkeypatch, tmp_path):
    monkeypatch.setattr(runner, "FIXTURES_PATH", sample_fixtures)
    monkeypatch.setattr(runner, "_modelfile_sha256", lambda: "mf")
    monkeypatch.setattr(runner, "_setup_modelfile_sha_recorded", lambda: "")
    monkeypatch.setattr(
        runner,
        "inspect_installed_model",
        lambda *_a, **_k: {
            "name": "irac-coach",
            "digest": "sha256:deadbeef",
            "quantization": "nvfp4",
            "parameter_size": "9B",
            "num_ctx": 4096,
            "from": "qwen3.5:9b-mlx",
            "size_bytes": 8900000000,
        },
    )

    from models import IRRACOutput

    def _recorded(**kwargs):
        return IRRACOutput(), {
            "outline_source_effective": "none",
            "outline_excerpt": "EXCERPT BODY",
            "outline_excerpt_chars": 12,
            "outline_excerpt_sha256": "excerpt-hash",
            "prompt": "FULL PROMPT",
            "prompt_chars": 11,
            "prompt_sha256": "prompt-hash",
            "prompt_version": "test",
            "done_reason": "stop",
            "prompt_eval_count": 11,
            "eval_count": 3,
            "total_duration_ns": 123,
            "load_duration_ns": 4,
            "parse_ok": False,
            "parse_repaired": False,
            "parse_partial": False,
            "parse_error": "json boom",
            "clean_completion": False,
            "raw_response": "not valid json",
            "effective_options": {"num_predict": 1536, "timeout": 180.0},
        }

    monkeypatch.setattr(runner, "generate_irreac_recorded", _recorded)
    out = tmp_path / "out.json"
    code = runner.main(["--limit", "1", "--json-out", str(out)])
    assert code == 1
    report = json.loads(out.read_text(encoding="utf-8"))
    row = report["scores"][0]
    assert row["raw_response"] == "not valid json"
    assert row["total_duration_ns"] == 123
    assert row["prompt_eval_count"] == 11
    assert row["prompt_sha256"] == "prompt-hash"
    assert row["outline_excerpt"] == "EXCERPT BODY"
    assert row["passed"] is False
    run = report["run"]
    assert "outline_corpus_hash" in run
    assert run["outline_corpus_hash"] != run.get("fixture_hash")
    assert run["model_identity"]["digest"] == "sha256:deadbeef"
    assert run["model_identity"]["quantization"] == "nvfp4"
    assert run["effective_options"]["num_predict"] == 1536


def test_repaired_json_fails_gate(sample_fixtures, monkeypatch, tmp_path):
    monkeypatch.setattr(runner, "FIXTURES_PATH", sample_fixtures)
    monkeypatch.setattr(runner, "inspect_installed_model", lambda *_a, **_k: {"name": "irac-coach"})
    monkeypatch.setattr(runner, "_modelfile_sha256", lambda: "")
    monkeypatch.setattr(runner, "_setup_modelfile_sha_recorded", lambda: "")

    fake = mock.MagicMock()
    fake.issue = "i1 keyword"
    fake.rule_statement = "r1 keyword"
    fake.rule_exploration = "e"
    fake.application = "a"
    fake.conclusion = "c"
    fake.tips = "t"

    def _recorded(**kwargs):
        return fake, {
            "outline_source_effective": "none",
            "outline_excerpt_chars": 0,
            "prompt_chars": 10,
            "prompt_version": "test",
            "done_reason": "stop",
            "prompt_eval_count": 1,
            "eval_count": 1,
            "total_duration_ns": 1,
            "load_duration_ns": 1,
            "parse_ok": True,
            "parse_repaired": True,
            "parse_partial": False,
            "clean_completion": False,
            "raw_response": "{",
        }

    monkeypatch.setattr(runner, "generate_irreac_recorded", _recorded)
    # Avoid keyword miss: fixture expected_issues are "i1" etc.; scoring may still fail.
    # Force score path by patching score_generated_answer to pass keyword gates.
    monkeypatch.setattr(
        runner,
        "score_generated_answer",
        lambda result, fx, outline_text="": {
            "fixture_id": fx["id"],
            "area": fx["area"],
            "required_sections_ok": True,
            "issue_hits": 1,
            "issue_total": 1,
            "rule_hits": 1,
            "rule_total": 1,
            "issue_score": 1.0,
            "rule_score": 1.0,
            "outline_quote_violation": False,
            "citation_warning_count": 0,
            "passed": True,
            "failure_reasons": [],
        },
    )
    out = tmp_path / "out.json"
    code = runner.main(["--limit", "1", "--json-out", str(out)])
    assert code == 1
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["scores"][0]["passed"] is False
    assert report["scores"][0]["clean_completion"] is False
    assert any("repaired" in r for r in report["scores"][0]["failure_reasons"])
