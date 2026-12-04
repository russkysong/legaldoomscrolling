"""User-data directory rename: ~/.iracmaker → ~/.iraccoach → ~/.legaldoomscrolling."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import data_paths


def test_data_root_is_legaldoomscrolling():
    assert data_paths.DATA_ROOT.name == ".legaldoomscrolling"
    assert [p.name for p in data_paths.LEGACY_DATA_ROOTS] == [".iraccoach", ".iracmaker"]


@pytest.mark.parametrize("legacy_name", [".iraccoach", ".iracmaker"])
def test_migrates_legacy_dir(tmp_path, monkeypatch, legacy_name):
    legacy = tmp_path / legacy_name
    new = tmp_path / ".legaldoomscrolling"
    legacy.mkdir()
    (legacy / "preferences.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(
        data_paths, "LEGACY_DATA_ROOTS", (tmp_path / ".iraccoach", tmp_path / ".iracmaker")
    )
    monkeypatch.setattr(data_paths, "DATA_ROOT", new)
    resolved = data_paths.resolve_data_root()
    assert resolved == new
    assert new.is_dir()
    assert not legacy.exists()
    assert (new / "preferences.json").read_text(encoding="utf-8") == "{}"


def test_prefers_newer_legacy_dir(tmp_path, monkeypatch):
    coach = tmp_path / ".iraccoach"
    maker = tmp_path / ".iracmaker"
    new = tmp_path / ".legaldoomscrolling"
    coach.mkdir()
    maker.mkdir()
    monkeypatch.setattr(data_paths, "LEGACY_DATA_ROOTS", (coach, maker))
    monkeypatch.setattr(data_paths, "DATA_ROOT", new)
    assert data_paths.resolve_data_root() == new
    assert not coach.exists()
    assert maker.exists()


def test_keeps_new_dir_when_both_exist(tmp_path, monkeypatch):
    legacy = tmp_path / ".iraccoach"
    new = tmp_path / ".legaldoomscrolling"
    legacy.mkdir()
    new.mkdir()
    (legacy / "old.json").write_text("old", encoding="utf-8")
    (new / "new.json").write_text("new", encoding="utf-8")
    monkeypatch.setattr(data_paths, "LEGACY_DATA_ROOTS", (legacy,))
    monkeypatch.setattr(data_paths, "DATA_ROOT", new)
    resolved = data_paths.resolve_data_root()
    assert resolved == new
    assert legacy.exists()
    assert (new / "new.json").read_text(encoding="utf-8") == "new"


def test_missing_dirs_do_not_create_home_folder(tmp_path, monkeypatch):
    legacy = tmp_path / ".iraccoach"
    new = tmp_path / ".legaldoomscrolling"
    monkeypatch.setattr(data_paths, "LEGACY_DATA_ROOTS", (legacy,))
    monkeypatch.setattr(data_paths, "DATA_ROOT", new)
    resolved = data_paths.resolve_data_root()
    assert resolved == new
    assert not new.exists()
    assert not legacy.exists()
