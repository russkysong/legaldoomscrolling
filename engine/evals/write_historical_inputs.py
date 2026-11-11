"""Bind historical Write rescoring to archived complete inputs."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from evals.write_grade import WRITE_DIR

COMPLETE_INPUT_FIELDS = (
    "id",
    "fixture_version",
    "kind",
    "prompt",
    "facts",
    "reference",
    "library",
    "rubric",
)


class HistoricalInputError(Exception):
    """Archived complete-input hash or version does not match the catalog."""


def complete_input_payload(payload: dict) -> dict:
    blob = {key: payload.get(key, "") for key in COMPLETE_INPUT_FIELDS}
    for key in sorted(payload):
        if key.startswith("student_") and isinstance(payload[key], str):
            blob[key] = payload[key]
    if "acceptable_alternatives" in payload:
        blob["acceptable_alternatives"] = payload["acceptable_alternatives"]
    return blob


def complete_input_hash(payload: dict) -> str:
    encoded = json.dumps(
        complete_input_payload(payload),
        sort_keys=True,
        ensure_ascii=False,
    ).encode()
    return hashlib.sha256(encoded).hexdigest()


def bindings_path() -> Path:
    return WRITE_DIR / "archive" / "historical_inputs.json"


def load_bindings() -> dict:
    return json.loads(bindings_path().read_text(encoding="utf-8"))


def is_strict_stem(artifact_stem: str, catalog: dict | None = None) -> bool:
    data = catalog if catalog is not None else load_bindings()
    return artifact_stem in (data.get("strict_artifact_stems") or [])


def resolve_fixture_payload(artifact_stem: str, fixture_name: str) -> dict:
    """Return the complete fixture payload that belongs with a saved artifact.

    Strict experiment stems must have an explicit archive binding. A missing
    binding or hash mismatch is an error, not a silent fallback to the live
    fixture. Ad-hoc stems may still load the live file.
    """
    catalog = load_bindings()
    for item in catalog.get("bindings") or []:
        if fixture_name != item.get("fixture"):
            continue
        if artifact_stem not in (item.get("artifact_stems") or []):
            continue
        path = WRITE_DIR / item["archive"]
        payload = json.loads(path.read_text(encoding="utf-8"))
        actual = complete_input_hash(payload)
        expected = item["complete_input_sha256"]
        if actual != expected:
            raise HistoricalInputError(
                f"complete-input hash mismatch for {artifact_stem} "
                f"{fixture_name}: expected {expected} got {actual}"
            )
        version = payload.get("fixture_version")
        if version != item.get("fixture_version"):
            raise HistoricalInputError(
                f"fixture_version mismatch for {artifact_stem} {fixture_name}: "
                f"expected {item.get('fixture_version')} got {version}"
            )
        return {
            "payload": payload,
            "path": path,
            "source": "archive",
            "archive": item["archive"],
            "fixture_version": version,
            "complete_input_sha256": actual,
        }
    if is_strict_stem(artifact_stem, catalog):
        raise HistoricalInputError(
            f"missing historical binding for {artifact_stem} {fixture_name}"
        )
    path = WRITE_DIR / fixture_name
    payload = json.loads(path.read_text(encoding="utf-8"))
    return {
        "payload": payload,
        "path": path,
        "source": "live",
        "archive": None,
        "fixture_version": payload.get("fixture_version"),
        "complete_input_sha256": complete_input_hash(payload),
    }
