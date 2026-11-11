"""Installed Ollama model identity — size, quantization, FROM, num_ctx.

The custom name `irac-coach` is not enough: the same tag can be Q4_K_M or
nvfp4 depending on which base `setup.sh` used.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path


def parse_ollama_show(text: str) -> dict:
    ident: dict = {
        "quantization": "",
        "num_ctx": None,
        "from": "",
        "parameter_size": "",
    }
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        lower = line.lower()
        if lower.startswith("from "):
            ident["from"] = line.split(None, 1)[1].strip()
            continue
        if lower.startswith("parameter num_ctx") or lower.startswith("num_ctx"):
            ident["num_ctx"] = _int_or_none(line.split()[-1])
            continue
        if lower.startswith("quantization_level") or lower.startswith("quantization"):
            ident["quantization"] = line.split()[-1]
            continue
        if lower.startswith("context length"):
            if ident["num_ctx"] is None:
                ident["num_ctx"] = _int_or_none(line.split()[-1])
            continue
        if lower.startswith("parameter_size"):
            ident["parameter_size"] = line.split()[-1]
            continue
        if lower.startswith("parameters") and "parameter_size" not in lower:
            ident["parameter_size"] = ident["parameter_size"] or line.split()[-1]
    return ident


def parse_ollama_list_row(listing: str, name: str) -> dict:
    prefix = name if ":" in name else name
    for line in listing.splitlines()[1:]:
        stripped = line.strip()
        if not stripped:
            continue
        token = stripped.split()[0]
        if token == prefix or token.startswith(f"{prefix}:"):
            size_match = re.search(r"(\d+(?:\.\d+)?)\s+(GB|MB|KB)", stripped)
            parts = stripped.split()
            return {
                "id": parts[1] if len(parts) > 1 else "",
                "size": f"{size_match.group(1)} {size_match.group(2)}" if size_match else "",
            }
    return {"id": "", "size": ""}


def same_size_models(listing: str, model_name: str, size: str) -> list[str]:
    if not size:
        return []
    prefix = model_name.split(":")[0]
    found = []
    for line in listing.splitlines()[1:]:
        stripped = line.strip()
        if not stripped:
            continue
        token = stripped.split()[0].split(":")[0]
        if token == prefix:
            continue
        if size in stripped:
            found.append(stripped.split()[0])
    return found


def normalize_from(from_value: str, model_name: str) -> str:
    """Drop circular FROM tags like `irac-coach:latest` from `ollama show --modelfile`."""
    base = (from_value or "").strip()
    if not base:
        return ""
    name = model_name.split(":")[0]
    if base.split(":")[0] == name:
        return ""
    return base


def _looks_like_digest(value: str) -> bool:
    if not value:
        return False
    if value.startswith("sha256:"):
        return True
    return bool(re.fullmatch(r"[a-fA-F0-9]{8,64}", value))


def _int_or_none(value: str):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _parent_tag_from_setup(artifacts_dir: Path | None = None) -> str:
    base = artifacts_dir or Path(__file__).resolve().parent / "artifacts"
    p = base / "last-setup-base-model.txt"
    if not p.is_file():
        return ""
    return p.read_text(encoding="utf-8").strip()


def _api_show(model_name: str) -> dict:
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/show",
        data=json.dumps({"name": model_name}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        return json.loads(resp.read().decode())


def inspect_installed_model(model_name: str = "irac-coach") -> dict:
    ident = {
        "name": model_name,
        "quantization": "",
        "num_ctx": None,
        "from": "",
        "parameter_size": "",
        "digest": "",
        "model_digest": "",
        "parent_tag": "",
        "size": "",
        "size_bytes": None,
        "same_size_models": [],
        "from_candidates": [],
    }
    listing_text = ""
    try:
        show = subprocess.run(
            ["ollama", "show", model_name],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if show.returncode == 0:
            ident.update({k: v for k, v in parse_ollama_show(show.stdout).items() if v not in ("", None)})
        listing = subprocess.run(
            ["ollama", "list"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if listing.returncode == 0:
            listing_text = listing.stdout
            row = parse_ollama_list_row(listing_text, model_name)
            list_id = row.get("id") or ""
            ident["digest"] = list_id or ident["digest"]
            ident["model_digest"] = list_id or ident["model_digest"]
            ident["size"] = row.get("size") or ident["size"]
            ident["same_size_models"] = same_size_models(
                listing_text, model_name, ident.get("size") or ""
            )
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        pass
    try:
        api = _api_show(model_name)
        details = api.get("details") or {}
        ident["quantization"] = details.get("quantization_level") or ident["quantization"]
        ident["parameter_size"] = details.get("parameter_size") or ident["parameter_size"]
        api_digest = api.get("digest") or ""
        if _looks_like_digest(api_digest) and not ident["model_digest"]:
            ident["digest"] = api_digest
            ident["model_digest"] = api_digest
        parent_model = details.get("parent_model") or ""
        if parent_model and not _looks_like_digest(parent_model):
            ident["parent_tag"] = parent_model
        ident["size_bytes"] = api.get("size") or ident["size_bytes"]
        modelfile = api.get("modelfile") or ""
        parsed = parse_ollama_show(modelfile)
        if parsed.get("from"):
            ident["from"] = parsed["from"]
        if parsed.get("num_ctx") is not None:
            ident["num_ctx"] = parsed["num_ctx"]
        params = api.get("parameters") or ""
        parsed_params = parse_ollama_show(params if "num_ctx" in params else f"PARAMETER {params}")
        if parsed_params.get("num_ctx") is not None:
            ident["num_ctx"] = parsed_params["num_ctx"]
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError, ValueError):
        pass
    ident["from"] = normalize_from(ident.get("from") or "", model_name)
    if not ident.get("parent_tag"):
        ident["parent_tag"] = _parent_tag_from_setup()
    if not ident.get("parent_tag"):
        for candidate in ident.get("same_size_models") or []:
            if candidate.split(":")[0] != model_name.split(":")[0]:
                ident["parent_tag"] = candidate
                break
    if not ident["from"]:
        ident["from_candidates"] = ident.get("same_size_models") or []
    ident["model_digest"] = ident.get("model_digest") or ident.get("digest") or ""
    ident["digest"] = ident.get("model_digest") or ident.get("digest") or ""
    return ident


def write_identity(path: Path, model_name: str = "irac-coach") -> dict:
    ident = inspect_installed_model(model_name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(ident, indent=2), encoding="utf-8")
    return ident


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Record installed irac-coach identity.")
    parser.add_argument("--write", type=str, default="", help="Write JSON to this path.")
    parser.add_argument("--model", type=str, default="irac-coach")
    args = parser.parse_args(argv)
    ident = inspect_installed_model(args.model)
    if args.write:
        write_identity(Path(args.write), args.model)
    print(json.dumps(ident, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
