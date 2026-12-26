"""Shared fixtures for the yoker-cli functional test suite.

NOTE (DEC-22): the old per-test ``_reset_factories()`` + ``reload()``
isolation dance is GONE — clevis's subparser registry is never
conflicted because dispatch no longer re-parses argv per config class;
the classes register once at module import and are stable.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest


@pytest.fixture
def make_run_config() -> Callable[..., Any]:
  """Factory for a RunConfig/LoopConfig-like object (duck-typed, no Clevis)."""

  def _make(source: str = "pkg", **kw: Any) -> Any:
    from types import SimpleNamespace

    dry_run = kw.pop("dry_run", False)
    cfg = SimpleNamespace(
      source=source,
      dry_run=dry_run,
      persist=False,
      session_id=None,
      max_iterations=kw.pop("max_iterations", 5),
      max_duration=kw.pop("max_duration", None),
      interval=kw.pop("interval", 5),
      logging=SimpleNamespace(
        level="WARNING",
        file=None,
        timestamp_format_string="ISO",
        format="text",
      ),
      trusted=kw.pop("trusted", None),
      ui=SimpleNamespace(
        mode="batch", show_thinking=False, show_tool_calls=False, show_stats=False
      ),
      plugins=SimpleNamespace(trusted=[], confirm=None),
      enabled=True,
      agent=SimpleNamespace(timeout_seconds=30),
      context=SimpleNamespace(persist_after_turn=None),
      **kw,
    )
    return cfg

  return _make
