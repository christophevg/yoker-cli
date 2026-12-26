"""Clevis config classes for the yoker-cli subcommands.

Copied from yoker-core's :mod:`yoker.cli.commands` in the W3 de-shim
(owner-approved cleanup, step 1): the ``chat`` / ``run`` / ``loop``
config classes now live in the dist that owns their handlers. The
core-built-in classes (``InspectConfig`` / ``InitConfig`` /
``ConfigCmdConfig`` / ``ContainerConfig``) stay in yoker-core.

TOML extraction: when ``@configclass(cmd="X")`` is set, Clevis looks for an ``[X]``
section in the TOML config. If found, it extracts that section to root level before
populating the dataclass. If not found, root-level TOML is used as-is — so
existing ``~/.yoker.toml`` files with root-level fields continue to work as the
default (chat) config. Users can optionally organize config into ``[chat]``,
``[run]``, etc. sections.

App-scoped parser: all classes register on THIS dist's private parser
(`PARSER` below) via ``@configclass(..., parser=PARSER)`` (clevis C4,
0.8.0). While yoker-core's un-stripped app layer still exists, core
declares its own ``cmd="chat"`` classes on the shared default parser —
without the private parser, importing both apps in one process crashes
with "conflicting subparser: chat". Dispatch reads the same parser via
``get_cmd(parser=PARSER)`` in :mod:`yoker_cli.__main__`.

Type-ignoring note: Clevis's ``@configclass`` does not yet propagate the decorated
class type (clevis issue #37), so under mypy 2.x each decorator line carries
``# type: ignore[misc, arg-type]``. These comments can be undone (removed) once
clevis ships the improvement and this package upgrades its clevis dependency
(carried over verbatim from yoker-core's commands.py).
"""

import argparse

from clevis import configclass
from yoker.config import Config

# This dist's private app parser (see module docstring: app-scoped parsers).
PARSER = argparse.ArgumentParser(prog="yoker cli")


@configclass(cmd="chat", default_cmd=True, help="Start the interactive REPL (default subcommand)", parser=PARSER)  # type: ignore[misc, arg-type]
class ChatConfig(Config):
  """Config for ``yoker chat``.

  Extends :class:`Config` with session management fields. ``chat`` is the
  default subcommand when no subcommand is given (handled natively by Clevis
  via ``default_cmd=True``).

  Session management:
    - ``--session-id <name>``: Start a new named session. Any existing
      session with that id is deleted first (fresh start).
    - ``--resume <name>``: Resume an existing named session. The
      conversation history is loaded from disk. Aborts if no session
      with that id exists. The special value ``last`` resumes the most
      recently active session (newest ``*.jsonl`` in the session
      storage).
    - Neither: A fresh auto-generated UUID session (current default).
  """

  session_id: str | None = None
  resume: str | None = None
  prompt: str = ""


@configclass(cmd="run", help="Run an agentic package non-interactively", parser=PARSER)  # type: ignore[misc, arg-type]
class RunConfig(Config):
  """Config for ``yoker run``.

  Extends :class:`Config` with run-specific fields. The source to run, agent,
  and prompt come from the source's manifest (``agent.toml``); CLI overrides
  ``--agent`` and ``--prompt`` are handled by a local argparse in the run
  subcommand (not Config fields).
  """

  source: str = ""
  persist: bool = False
  session_id: str | None = None
  dry_run: bool = False


@configclass(cmd="loop", help="Run an agentic package at intervals", parser=PARSER)  # type: ignore[misc, arg-type]
class LoopConfig(RunConfig):
  """Config for ``yoker loop``. Extends :class:`RunConfig` with loop fields."""

  interval: int = 300
  max_iterations: int = 100
  max_duration: int | None = None


__all__ = ["ChatConfig", "RunConfig", "LoopConfig"]
