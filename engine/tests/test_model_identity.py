"""Offline tests for evals/model_identity.py — no Ollama required."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.model_identity import parse_ollama_list_row, parse_ollama_show


def test_parse_ollama_show_extracts_quant_ctx_and_from():
    text = """
  Model
    architecture        qwen3
    parameters          9.0B
    context length      4096
    embedding length    4096
    quantization        nvfp4

  Details
    family              qwen3
    parameter_size      9.0B
    quantization_level  nvfp4

  License
    Apache License 2.0

FROM qwen3.5:9b-mlx
PARAMETER num_ctx 4096
"""
    ident = parse_ollama_show(text)
    assert ident["quantization"] == "nvfp4"
    assert ident["num_ctx"] == 4096
    assert ident["from"] == "qwen3.5:9b-mlx"
    assert ident["parameter_size"] == "9.0B"


def test_parse_ollama_show_prefers_parameter_num_ctx_over_model_max():
    text = """
    architecture        qwen3_5
    parameters          9.4B
    context length      262144
    quantization        nvfp4

  Parameters
    temperature         0.2
    num_ctx             4096
"""
    ident = parse_ollama_show(text)
    assert ident["num_ctx"] == 4096
    assert ident["quantization"] == "nvfp4"
    assert ident["parameter_size"] == "9.4B"


def test_parse_ollama_list_row_size():
    listing = (
        "NAME               ID           SIZE     MODIFIED\n"
        "irac-coach:latest  abc123def    8.9 GB   2 hours ago\n"
        "qwen3.5:9b-mlx     def456abc    8.9 GB   3 days ago\n"
    )
    row = parse_ollama_list_row(listing, "irac-coach")
    assert row["size"] == "8.9 GB"
    assert row["id"].startswith("abc123")


def test_normalize_from_drops_circular_self_tag():
    from evals.model_identity import normalize_from, same_size_models

    assert normalize_from("irac-coach:latest", "irac-coach") == ""
    assert normalize_from("qwen3.5:9b-mlx", "irac-coach") == "qwen3.5:9b-mlx"
    listing = (
        "NAME               ID           SIZE     MODIFIED\n"
        "irac-coach:latest  abc123def    8.9 GB   2 hours ago\n"
        "qwen3.5:9b-mlx     def456abc    8.9 GB   3 days ago\n"
    )
    assert same_size_models(listing, "irac-coach", "8.9 GB") == ["qwen3.5:9b-mlx"]


def test_inspect_keeps_list_digest_separate_from_parent_tag(monkeypatch):
    from unittest import mock

    from evals import model_identity as mi

    def fake_run(cmd, **kwargs):
        result = mock.Mock()
        result.returncode = 0
        result.stderr = ""
        if cmd[:2] == ["ollama", "show"]:
            result.stdout = (
                "FROM /blobs/sha256-dec52a\n"
                "PARAMETER num_ctx 4096\n"
                "quantization Q4_K_M\n"
            )
        else:
            result.stdout = (
                "NAME               ID           SIZE     MODIFIED\n"
                "irac-coach:latest  5deeb093c335    6.6 GB   2 hours ago\n"
                "qwen3.5:9b         abcdef123456    6.6 GB   3 days ago\n"
            )
        return result

    monkeypatch.setattr(mi.subprocess, "run", fake_run)
    monkeypatch.setattr(
        mi,
        "_api_show",
        lambda name: {
            "details": {
                "quantization_level": "Q4_K_M",
                "parent_model": "qwen3.5:9b",
                "parameter_size": "9.7B",
            },
            "digest": "qwen3.5:9b",
            "modelfile": "FROM /blobs/sha256-dec52a\nPARAMETER num_ctx 4096\n",
            "parameters": "num_ctx 4096",
        },
    )
    ident = mi.inspect_installed_model("irac-coach")
    assert ident["digest"] == "5deeb093c335"
    assert ident["model_digest"] == "5deeb093c335"
    assert ident["parent_tag"] == "qwen3.5:9b"
    assert ident["digest"] != ident["parent_tag"]
