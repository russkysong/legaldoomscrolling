"""Regression tests for the critical fixes and priority cleanup.

These tests do NOT require Ollama to be running. They verify filesystem
setup, bundled outline discovery, JSON recovery paths, PDF export, and clean
imports.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest import mock

# Ensure repo root is importable when running tests directly.
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import default_outlines as do
import irac_engine as engine


BUNDLED_AREAS = ["Contracts", "Torts", "Constitutional Law", "Criminal Law", "Criminal Procedure", "Property", "Civil Procedure", "Evidence", "Administrative Law", "Business Associations", "Family Law", "Professional Responsibility"]


def test_setup_script_uses_lds_write_model():
    """setup.sh must create the same model name the app expects."""
    setup_path = ROOT / "setup.sh"
    text = setup_path.read_text()
    assert "ollama create lds-write" in text
    assert "ollama create irac-maker" not in text


def test_model_name_constant_matches_setup():
    """MODEL_NAME must be 'lds-write' to match setup.sh."""
    assert engine.MODEL_NAME == "lds-write"


def test_bundled_outlines_exist():
    """The bundled outlines must be present in the repo."""
    for area in BUNDLED_AREAS:
        assert do.BUNDLED_OUTLINE_DIR.is_dir()
        assert do._bundled_path(area).exists(), f"missing bundled outline for {area}"


def test_default_outlines_finds_bundled_areas():
    """exists() and load() must discover bundled outlines even if user cache is empty."""
    with mock.patch.object(do, "OUTLINE_DIR", ROOT / ".test_legaldoomscrolling" / "default_outlines"):
        for area in BUNDLED_AREAS:
            assert do.exists(area), f"exists() missed bundled {area}"
            text = do.load(area)
            assert text.strip(), f"load() returned empty for bundled {area}"
            assert len(text) > 500, f"bundled outline for {area} seems truncated"


def test_default_outlines_user_cache_takes_precedence():
    """A user-cached outline must shadow the bundled outline."""
    import tempfile

    area = "Property"
    with tempfile.TemporaryDirectory() as tmp:
        user_dir = Path(tmp) / "default_outlines"
        user_dir.mkdir(parents=True)
        user_path = user_dir / f"{do._slug(area)}.txt"
        user_path.write_text("USER OVERRIDE")

        with mock.patch.object(do, "OUTLINE_DIR", user_dir):
            assert do.exists(area)
            assert do.load(area) == "USER OVERRIDE"


def test_generate_default_outline_exists_and_is_callable():
    """The Settings Regenerate button depends on this function."""
    assert hasattr(engine, "generate_default_outline")
    assert callable(engine.generate_default_outline)


def test_generate_default_outline_prompt_uses_area_topics():
    """The outline prompt should include the area's sub-topics."""
    area = "Contracts"
    with mock.patch("irac_engine.llm_client.chat") as mock_chat:
        mock_chat.return_value = {"message": {"content": "outline text"}}
        engine.generate_default_outline(area)

        call_kwargs = mock_chat.call_args.kwargs
        messages = call_kwargs.get("messages", [])
        user_msg = next((m["content"] for m in messages if m.get("role") == "user"), "")
        for topic in engine.AREA_TOPICS[area]:
            assert topic in user_msg, f"topic '{topic}' missing from outline prompt"


def test_outlines_module_imports_cleanly():
    """outlines.py must not reference symbols removed from default_outlines."""
    import outlines

    assert hasattr(outlines, "exists")
    assert hasattr(outlines, "find_path")
    assert hasattr(outlines, "load")



def test_preferences_migrate_legacy_mine_source():
    """A persisted outline_source='mine' must be normalized to 'default'."""
    import tempfile

    import preferences as prefs

    with tempfile.TemporaryDirectory() as tmp:
        mock_file = Path(tmp) / "preferences.json"
        mock_file.write_text(json.dumps({"outline_source": "mine"}, indent=2))
        with mock.patch.object(prefs, "PREFS_FILE", mock_file):
            loaded = prefs.load()
            assert loaded.get("outline_source") == "default"


def test_preferences_save_never_persists_mine():
    """save() must normalize a 'mine' source before writing to disk."""
    import tempfile

    import preferences as prefs

    with tempfile.TemporaryDirectory() as tmp:
        mock_file = Path(tmp) / "preferences.json"
        with mock.patch.object(prefs, "PREFS_FILE", mock_file):
            prefs.save({"outline_source": "mine"})
            saved = json.loads(mock_file.read_text())
            assert saved.get("outline_source") == "default"


def test_irac_generation_error_is_raised_and_carries_raw_output():
    """Unparseable model output must raise a descriptive error with raw text."""
    with mock.patch("irac_engine.llm_client.chat") as mock_chat:
        mock_chat.return_value = {"message": {"content": "not valid json"}}
        try:
            engine.generate_irreac("some facts", "Contracts")
        except engine.IRACGenerationError as e:
            assert e.raw_output == "not valid json"
            assert "valid IRAC object" in str(e)
        else:
            raise AssertionError("expected IRACGenerationError for unparseable output")


def test_irreac_truncated_json_is_repaired():
    """A truncated JSON object should be repaired and returned as an IRRACOutput."""
    raw = '{"issue":"I","rule_statement":"R","rule_exploration":"E","application":"A","conclusion":"'
    with mock.patch("irac_engine.llm_client.chat") as mock_chat:
        mock_chat.return_value = {"message": {"content": raw}}
        result = engine.generate_irreac("some facts", "Contracts")
        assert result.issue == "I"
        assert result.conclusion == ""


def test_pdf_export_does_not_crash_on_unicode():
    """PDF export must handle em-dashes, smart quotes, and section symbols."""
    from export import export_to_pdf
    from models import IRRACOutput

    result = IRRACOutput(
        issue='Whether Alice “broke” the contract—em-dash test',
        rule_statement='Under Restatement § 39, Bob’s counter-offer terminates the offer.',
        rule_exploration='See Ardente v. Horan (1976).',
        application='Element 1: Counter-offer.',
        conclusion='No contract.',
        tips=['Don’t skip § 43.'],
    )
    pdf_bytes = export_to_pdf(result, 'Facts with — “smart” quotes.', 'Contracts')
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 1000


def test_setup_branding_matches_app_name():
    """setup.sh should not still reference the old 'IRAC Maker' name."""
    text = (ROOT / "setup.sh").read_text()
    assert "Legaldoomscrolling Write" in text
    assert "IRAC Maker" not in text


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])


def test_llm_client_calls_ollama_chat():
    """llm_client.chat() must dispatch via ollama.Client with the same return shape."""
    import llm_client

    mock_client = mock.MagicMock()
    mock_client.chat.return_value = {"message": {"content": "response"}}
    with mock.patch("ollama.Client", return_value=mock_client) as mock_ctor:
        result = llm_client.chat(
            model="lds-write",
            messages=[{"role": "user", "content": "hi"}],
            timeout=45.0,
        )
        mock_ctor.assert_called_once_with(timeout=45.0)
        mock_client.chat.assert_called_once()
        assert result["message"]["content"] == "response"


def test_no_openai_import_in_engine_code():
    """The engine must not import or reference openai as a backend."""
    engine_source = (ROOT / "irac_engine.py").read_text()
    client_source = (ROOT / "llm_client.py").read_text()
    assert "import openai" not in engine_source
    assert "import openai" not in client_source
    assert "from openai" not in engine_source
    assert "from openai" not in client_source


def test_requirements_has_no_openai_dependency():
    """requirements.txt must not include the OpenAI SDK."""
    req_text = (ROOT / "requirements.txt").read_text()
    assert "openai" not in req_text


def test_preferences_drop_api_key():
    """Preferences must strip legacy api_key values and never persist them."""
    import tempfile

    import preferences as prefs

    with tempfile.TemporaryDirectory() as tmp:
        mock_file = Path(tmp) / "preferences.json"
        mock_file.write_text(json.dumps({"current_area": "Torts", "api_key": "secret"}, indent=2))
        with mock.patch.object(prefs, "PREFS_FILE", mock_file):
            loaded = prefs.load()
            assert "api_key" not in loaded
            assert loaded.get("current_area") == "Torts"

    with tempfile.TemporaryDirectory() as tmp:
        mock_file = Path(tmp) / "preferences.json"
        with mock.patch.object(prefs, "PREFS_FILE", mock_file):
            prefs.save({"current_area": "Contracts", "api_key": "secret"})
            saved = json.loads(mock_file.read_text())
            assert "api_key" not in saved
            assert saved.get("current_area") == "Contracts"
