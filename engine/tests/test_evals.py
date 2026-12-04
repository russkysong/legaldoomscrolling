"""Offline eval tests for Legaldoomscrolling Write.

These tests do not require a running Ollama instance. They verify:
- generation prompts contain format-mode instructions
- outline context injection is capped
- no commercial/private source path is read during outline loading
- JSON parsers handle malformed output
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import default_outlines as do
import irac_engine as engine
import irac_engine
from irac_engine import FORMAT_MODES


def test_format_modes_are_expected():
    assert FORMAT_MODES == ("IRAC", "CRAC", "CREAC", "IRREAC")


@mock.patch("irac_engine.llm_client.chat")
def test_prompt_includes_format_instruction_for_irreac(mock_chat):
    mock_chat.return_value = {"message": {"content": json.dumps({"issue": "I"})}}
    engine.generate_irreac("facts", "Contracts", format_mode="IRREAC")
    user = str(mock_chat.call_args.kwargs.get("messages"))
    assert "IRREAC" in user or "Rule Exploration" in user


@mock.patch("irac_engine.llm_client.chat")
def test_prompt_includes_format_instruction_for_irac(mock_chat):
    mock_chat.return_value = {"message": {"content": json.dumps({"issue": "I"})}}
    engine.generate_irreac("facts", "Torts", format_mode="IRAC")
    user = str(mock_chat.call_args.kwargs.get("messages"))
    assert "IRAC" in user


@mock.patch("irac_engine.llm_client.chat")
def test_prompt_forbids_invented_citations(mock_chat):
    mock_chat.return_value = {"message": {"content": json.dumps({"issue": "I"})}}
    engine.generate_irreac("facts", "Constitutional Law")
    user = str(mock_chat.call_args.kwargs.get("messages"))
    assert "Do not invent" in user or "fabricate" in user


@mock.patch("irac_engine.llm_client.chat")
def test_prompt_requires_element_by_element_application(mock_chat):
    mock_chat.return_value = {"message": {"content": json.dumps({"issue": "I"})}}
    engine.generate_irreac("facts", "Property")
    user = str(mock_chat.call_args.kwargs.get("messages"))
    assert "element-by-element" in user


@mock.patch("irac_engine.llm_client.chat")
def test_prompt_requires_counterargument_when_disputed(mock_chat):
    mock_chat.return_value = {"message": {"content": json.dumps({"issue": "I"})}}
    engine.generate_irreac("facts", "Torts")
    user = str(mock_chat.call_args.kwargs.get("messages"))
    assert "counterargument" in user


def test_outline_context_is_capped():
    # Cap prevents accidental injection of massive files while allowing
    # the built-in 2,000-4,000 word outlines to load fully.
    assert 10_000 <= do._MAX_CHARS <= 50_000


def test_bundled_outline_does_not_exceed_cap():
    for area in engine.AREAS_OF_LAW:
        p = do._bundled_path(area)
        if p.exists():
            assert len(p.read_text()) <= do._MAX_CHARS + len("\n[…truncated…]")


def test_load_returns_empty_for_binary_file():
    import tempfile
    area = "Property"
    with tempfile.TemporaryDirectory() as tmp:
        user_dir = Path(tmp) / "default_outlines"
        user_dir.mkdir(parents=True)
        (user_dir / f"{do._slug(area)}.txt").write_bytes(bytes(range(256)))
        with mock.patch.object(do, "OUTLINE_DIR", user_dir):
            assert do.load(area) == ""


def test_no_commercial_source_path_is_read():
    """outline.sources/ is gitignored and should not be accessed by loader."""
    # The loader only reads default_outlines/ and ~/.legaldoomscrolling/default_outlines/.
    # It has no code path for outline.sources/.
    import inspect
    source = inspect.getsource(do)
    assert "outline.sources" not in source


def test_parse_irreac_handles_malformed_json():
    raw = '{"issue":"I","rule_statement":"R","rule_exploration":"E","application":"A","conclusion":"'
    result = engine._parse_irreac_json(raw, raw_output=raw)
    assert result.issue == "I"


def test_parse_irreac_raises_on_unrecoverable_output():
    raw = "not valid json"
    try:
        engine._parse_irreac_json(raw, raw_output=raw)
    except engine.IRACGenerationError as e:
        assert e.raw_output == raw
    else:
        raise AssertionError("expected IRACGenerationError")


def test_fixtures_load_and_cover_required_areas():
    fixtures_path = ROOT / "evals" / "fixtures.json"
    with fixtures_path.open() as f:
        data = json.load(f)
    areas = {f["area"] for f in data["fixtures"]}
    required = {"Contracts", "Torts", "Property", "Civil Procedure", "Constitutional Law", "Evidence", "Criminal Procedure"}
    assert required <= areas
    assert all("expected_issues" in f and "expected_rules" in f for f in data["fixtures"])

def test_all_areas_have_fixtures():
    """Every supported area of law should have at least one eval fixture."""
    fixtures_path = ROOT / "evals" / "fixtures.json"
    with fixtures_path.open() as f:
        data = json.load(f)
    areas = {f["area"] for f in data["fixtures"]}
    from irac_engine import AREAS_OF_LAW
    missing = set(AREAS_OF_LAW) - areas
    assert not missing, f"missing fixtures for: {missing}"


def test_fixtures_include_application_quality_checks():
    """Each fixture should describe issues, rules, and common wrong answers so evals can measure application quality."""
    fixtures_path = ROOT / "evals" / "fixtures.json"
    with fixtures_path.open() as f:
        data = json.load(f)
    for f in data["fixtures"]:
        assert len(f["expected_issues"]) >= 2, f"{f['id']} needs at least 2 expected issues"
        assert len(f["expected_rules"]) >= 2, f"{f['id']} needs at least 2 expected rules"
        assert len(f["common_wrong_answers"]) >= 2, f"{f['id']} needs at least 2 common wrong answers"


def test_generated_prompt_forbids_raw_outline_quoting():
    """Generation prompts must instruct the model not to quote outline excerpts verbatim."""
    user = irac_engine.GENERATE_PROMPT_WITH_OUTLINE
    assert "Do NOT copy verbatim" in user or "paraphrase" in user.lower()
    assert "RULE-REFERENCE EXCERPTS" in user


@mock.patch("irac_engine.llm_client.chat")
def test_crac_prompt_asks_for_bottom_line_up_front(mock_chat):
    mock_chat.return_value = {"message": {"content": json.dumps({"issue": "I"})}}
    engine.generate_irreac("facts", "Contracts", format_mode="CRAC")
    user = str(mock_chat.call_args.kwargs.get("messages"))
    assert "bottom-line" in user.lower() or "bottom line" in user.lower()


@mock.patch("irac_engine.llm_client.chat")
def test_creac_prompt_uses_rule_exploration_for_explanation(mock_chat):
    mock_chat.return_value = {"message": {"content": json.dumps({"issue": "I"})}}
    engine.generate_irreac("facts", "Torts", format_mode="CREAC")
    user = str(mock_chat.call_args.kwargs.get("messages"))
    assert "rule_exploration" in user
    assert "explanation" in user.lower()


@mock.patch("irac_engine.llm_client.chat")
def test_irac_prompt_does_not_ask_for_rule_exploration(mock_chat):
    mock_chat.return_value = {"message": {"content": json.dumps({"issue": "I"})}}
    engine.generate_irreac("facts", "Property", format_mode="IRAC")
    user = str(mock_chat.call_args.kwargs.get("messages"))
    # IRAC prompt should not mention rule exploration / explanation.
    assert "rule_exploration" not in user


@mock.patch("irac_engine.llm_client.chat")
def test_crac_output_uses_unified_schema(mock_chat):
    """CRAC should still parse into the unified IRRACOutput schema."""
    mock_chat.return_value = {
        "message": {
            "content": json.dumps({
                "issue": "Whether contract formed?",
                "rule_statement": "Offer and acceptance.",
                "application": "No acceptance.",
                "conclusion": "No contract. Bottom line: no contract.",
            })
        }
    }
    result = engine.generate_irreac("facts", "Contracts", format_mode="CRAC")
    assert result.conclusion.startswith("No contract")


@mock.patch("irac_engine.llm_client.chat")
def test_creac_output_uses_unified_schema(mock_chat):
    """CREAC should put explanation into rule_exploration and parse cleanly."""
    mock_chat.return_value = {
        "message": {
            "content": json.dumps({
                "issue": "Whether duty breached?",
                "rule_statement": "Reasonable care.",
                "rule_exploration": "Courts use Learned Hand test.",
                "application": "Defendant failed to warn.",
                "conclusion": "Liable. Bottom line: liable.",
            })
        }
    }
    result = engine.generate_irreac("facts", "Torts", format_mode="CREAC")
    assert result.rule_exploration == "Courts use Learned Hand test."
    assert "Liable" in result.conclusion
