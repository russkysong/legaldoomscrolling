"""User-data directory rename: ~/.iracmaker → ~/.iraccoach."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import data_paths


def test_data_root_is_iraccoach():
    assert data_paths.DATA_ROOT.name == ".iraccoach"
    assert data_paths.LEGACY_DATA_ROOT.name == ".iracmaker"


def test_migrates_legacy_dir(tmp_path, monkeypatch):
    legacy = tmp_path / ".iracmaker"
    new = tmp_path / ".iraccoach"
    legacy.mkdir()
    (legacy / "preferences.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(data_paths, "LEGACY_DATA_ROOT", legacy)
    monkeypatch.setattr(data_paths, "DATA_ROOT", new)
    resolved = data_paths.resolve_data_root()
    assert resolved == new
    assert new.is_dir()
    assert not legacy.exists()
    assert (new / "preferences.json").read_text(encoding="utf-8") == "{}"


def test_keeps_new_dir_when_both_exist(tmp_path, monkeypatch):
    legacy = tmp_path / ".iracmaker"
    new = tmp_path / ".iraccoach"
    legacy.mkdir()
    new.mkdir()
    (legacy / "old.json").write_text("old", encoding="utf-8")
    (new / "new.json").write_text("new", encoding="utf-8")
    monkeypatch.setattr(data_paths, "LEGACY_DATA_ROOT", legacy)
    monkeypatch.setattr(data_paths, "DATA_ROOT", new)
    resolved = data_paths.resolve_data_root()
    assert resolved == new
    assert legacy.exists()
    assert (new / "new.json").read_text(encoding="utf-8") == "new"


def test_missing_dirs_do_not_create_home_folder(tmp_path, monkeypatch):
    legacy = tmp_path / ".iracmaker"
    new = tmp_path / ".iraccoach"
    monkeypatch.setattr(data_paths, "LEGACY_DATA_ROOT", legacy)
    monkeypatch.setattr(data_paths, "DATA_ROOT", new)
    resolved = data_paths.resolve_data_root()
    assert resolved == new
    assert not new.exists()
    assert not legacy.exists()
