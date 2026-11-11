"""Minimal Ollama wrapper for LLM chat calls.

The public `chat()` function mirrors `ollama.chat()`'s signature and
return shape so it's a drop-in replacement at every call site in
`irac_engine.py`.
"""

from __future__ import annotations

from typing import Any, Optional


class LLMConnectionError(Exception):
    """Raised when the local Ollama server is unreachable or misconfigured."""

    def __init__(self, message: str, original: Optional[Exception] = None):
        super().__init__(message)
        self.original = original


def chat(
    model: str,
    messages: list,
    stream: bool = False,
    format: Any = None,
    options: Optional[dict] = None,
    keep_alive: str = "30m",
    think: bool = False,
    timeout: float = 120.0,
    max_retries: int = 1,
) -> Any:
    """Call the local Ollama model.

    Mirrors `ollama.chat()` so it can be used as a drop-in replacement.
    Adds a small retry layer and converts low-level exceptions into a
    friendlier `LLMConnectionError` for callers to surface to users.

    `timeout` is honored via `ollama.Client(timeout=...)` (seconds).
    """
    import ollama

    kwargs = {
        "model": model,
        "messages": messages,
        "keep_alive": keep_alive,
        "think": think,
    }
    if options is not None:
        kwargs["options"] = options
    if format:
        kwargs["format"] = format
    if stream:
        kwargs["stream"] = True

    client = ollama.Client(timeout=timeout)

    last_err: Optional[Exception] = None
    for attempt in range(max(0, max_retries) + 1):
        try:
            return client.chat(**kwargs)
        except ollama.ResponseError as exc:
            last_err = exc
            if attempt < max_retries:
                continue
            raise LLMConnectionError(
                f"Ollama returned an error for model '{model}': {exc.error}. "
                "Check that the model is pulled and Ollama is running.",
                original=exc,
            ) from exc
        except (ConnectionError, TimeoutError) as exc:
            last_err = exc
            if attempt < max_retries:
                continue
            raise LLMConnectionError(
                "Cannot connect to Ollama. Make sure Ollama is installed and running "
                "(try `ollama list` in a terminal).",
                original=exc,
            ) from exc
        except Exception as exc:
            # Unexpected errors are not retried.
            raise LLMConnectionError(
                f"Unexpected error calling Ollama model '{model}': {exc}",
                original=exc,
            ) from exc

    # Should never be reached, but keep type checkers happy.
    raise LLMConnectionError(
        "Ollama call failed after retries.",
        original=last_err,
    )
