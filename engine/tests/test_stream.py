"""Offline tests for irac_engine.stream_irreac.

These tests mock llm_client.chat(stream=True) and verify the event sequence,
section status labels, and JSON recovery.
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

import irac_engine as engine


def _stream_response(payload: str):
    """Yield one chunk per character so the streaming path is exercised."""
    for ch in payload:
        yield {"message": {"content": ch}}


@mock.patch("irac_engine.llm_client.chat")
def test_stream_yields_status_tokens_and_done(mock_chat):
    payload = json.dumps({
        "issue": "Whether contract formed?",
        "rule_statement": "Offer plus acceptance.",
        "rule_exploration": "Restatement view.",
        "application": "No acceptance here.",
        "conclusion": "No contract.",
        "tips": ["tip"],
    })
    mock_chat.return_value = _stream_response(payload)

    events = list(engine.stream_irreac("Alice offered Bob $100.", "Contracts"))

    # Check token events were produced.
    assert any(e[0] == "token" for e in events)
    # Check tick events were produced.
    assert any(e[0] == "tick" for e in events)
    # Check status events for sections.
    status_labels = {e[1] for e in events if e[0] == "status"}
    assert "Identifying the legal issue..." in status_labels
    assert "Retrieving applicable rules..." in status_labels
    assert "Applying rules to the facts..." in status_labels
    assert "Drafting conclusion..." in status_labels
    # Final done event carries parsed result.
    done_events = [e for e in events if e[0] == "done"]
    assert len(done_events) == 1
    result = done_events[0][1]
    assert result.conclusion == "No contract."
    assert result.issue == "Whether contract formed?"


@mock.patch("irac_engine.llm_client.chat")
def test_stream_recovers_truncated_json(mock_chat):
    raw = '{"issue":"I","rule_statement":"R","rule_exploration":"E","application":"A","conclusion":"'
    mock_chat.return_value = _stream_response(raw)

    events = list(engine.stream_irreac("facts", "Torts"))
    done_events = [e for e in events if e[0] == "done"]
    assert len(done_events) == 1
    result = done_events[0][1]
    assert result.issue == "I"
    assert result.rule_statement == "R"
    assert result.conclusion == ""


@mock.patch("irac_engine.llm_client.chat")
def test_stream_recovers_json_wrapped_in_markdown_fences(mock_chat):
    raw = 'Some prose before\n```json\n{"issue":"I","rule_statement":"R","rule_exploration":"E","application":"A","conclusion":"C"}\n```'
    mock_chat.return_value = _stream_response(raw)

    events = list(engine.stream_irreac("facts", "Property"))
    done_events = [e for e in events if e[0] == "done"]
    assert len(done_events) == 1
    result = done_events[0][1]
    assert result.conclusion == "C"


@mock.patch("irac_engine.llm_client.chat")
def test_stream_raises_on_unrecoverable_output(mock_chat):
    mock_chat.return_value = _stream_response("not valid json at all")
    with pytest.raises(engine.IRACGenerationError):
        list(engine.stream_irreac("facts", "Constitutional Law"))
