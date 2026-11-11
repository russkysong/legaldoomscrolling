"""Tests for preferences.py load/save behavior without importing Streamlit."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import preferences as prefs


def test_load_returns_empty_when_file_missing():
    with tempfile.TemporaryDirectory() as tmp:
        mock_file = Path(tmp) / "preferences.json"
        with mock.patch.object(prefs, "PREFS_FILE", mock_file):
            assert prefs.load() == {}


def test_save_and_load_round_trip():
    with tempfile.TemporaryDirectory() as tmp:
        mock_file = Path(tmp) / "preferences.json"
        with mock.patch.object(prefs, "PREFS_FILE", mock_file):
            prefs.save({"current_area": "Torts", "outline_source": "none"})
            loaded = prefs.load()
            assert loaded["current_area"] == "Torts"
            assert loaded["outline_source"] == "none"


def test_load_ignores_non_allowed_keys():
    with tempfile.TemporaryDirectory() as tmp:
        mock_file = Path(tmp) / "preferences.json"
        mock_file.write_text(json.dumps({"current_area": "Property", "api_key": "secret"}, indent=2))
        with mock.patch.object(prefs, "PREFS_FILE", mock_file):
            loaded = prefs.load()
            assert "api_key" not in loaded
            assert loaded.get("current_area") == "Property"


def test_save_drops_non_allowed_keys():
    with tempfile.TemporaryDirectory() as tmp:
        mock_file = Path(tmp) / "preferences.json"
        with mock.patch.object(prefs, "PREFS_FILE", mock_file):
            prefs.save({"current_area": "Contracts", "api_key": "secret"})
            saved = json.loads(mock_file.read_text())
            assert "api_key" not in saved
            assert saved.get("current_area") == "Contracts"
