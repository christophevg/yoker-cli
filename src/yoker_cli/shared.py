"""Shared app helpers for yoker-cli subcommand handlers.

DEC-22 relocation: copied from yoker-core's ``yoker.cli.shared`` (the cli
tree is gone from core's SDK surface). Centralizes config loading, the
dev/test security bypass, and source-handling utilities (cleanup, agent
registration, agent/prompt resolution, manifest-aware config loading) so
each subcommand handler stays thin and DRY.
"""

from __future__ import annotations

import os
import sys
from typing import TYPE_CHECKING, Any, TypeVar

from clevis import SecurityAction, SecurityConfig, get_config

if TYPE_CHECKING:
  from yoker.session import Session

from yoker.config.plugin_bootstrap import augmented_config_class
from yoker.sources import LoadedSource

T = TypeVar("T")

# Prompt length cap (H2 remediation) — 10 KB. Shared by run and loop.
MAX_PROMPT_BYTES = 10 * 1024


def get_security_config() -> SecurityConfig | None:
  """Build a SecurityConfig with dev/test bypass when appropriate.

  Mirrors the logic in :func:`yoker.config.get_yoker_config`: relax file/directory
  permission checks (log instead of reject) when ``YOKER_DEV_MODE=1`` is set or
  when running under pytest (``PYTEST_CURRENT_TEST`` present).
  """
  if os.environ.get("YOKER_DEV_MODE") == "1" or os.environ.get("PYTEST_CURRENT_TEST"):
    return SecurityConfig(
      file_permissions=SecurityAction.LOG,
      directory_permissions=SecurityAction.LOG,
    )
  return None


def load_subcommand_config(
  config_class: type[T],
  overrides: dict[str, Any] | None = None,
) -> T:
  """Load a subcommand config class via Clevis with yoker's security policy.

  Each command's ``main()`` calls this with its own ``@configclass`` config
  class. Clevis parses the command's CLI args and merges TOML layers
  (user → project → subcommand section extraction → CLI → overrides) into
  the returned instance. The class is bootstrap-augmented with plugin config
  fields first (TODO 7.2) — the demo plugin's TOML table parses into a typed
  instance through this loader as well.
  """
  return get_config(
    augmented_config_class(config_class),
    name="yoker",
    cli=True,
    security=get_security_config(),
    overrides=overrides,
  )


def check_enabled(config: Any) -> None:
  """Abort if Yoker is not explicitly enabled in the config.

  The ``enabled`` field on :class:`~yoker.config.Config` defaults to ``False``.
  The user must manually set ``enabled = true`` in their config file to
  acknowledge the risks of running an LLM-powered agent. This function is the
  gate: it calls :func:`abort` with a clear disclaimer message when the switch
  is off.

  Bypassed in dev/test mode (``YOKER_DEV_MODE=1`` or running under pytest),
  mirroring the security-bypass pattern in :func:`get_yoker_config`.

  Args:
    config: A config object (anything with an ``enabled`` attribute, typically
      a :class:`~yoker.config.Config` or subclass).
  """
  if getattr(config, "enabled", False):
    return
  if os.environ.get("YOKER_DEV_MODE") == "1" or os.environ.get("PYTEST_CURRENT_TEST"):
    return
  abort(
    "Yoker is not enabled.\n"
    "\n"
    "Yoker gives an LLM agent access to your filesystem, network, and\n"
    "code-execution tools. This carries real risks — the agent can read,\n"
    "write, and modify files, run commands, and make network requests.\n"
    "\n"
    "To acknowledge these risks and enable Yoker, add this to your config\n"
    "(~/.yoker.toml or ./yoker.toml):\n"
    "\n"
    "  enabled = true\n"
    "\n"
    "If you have not yet created a config file, run `yoker init` first,\n"
    "then edit the generated file to set enabled = true.\n",
    1,
  )


def abort(msg: str, code: int) -> None:
  """Write ``msg`` to stderr and exit with ``code``.

  Shared by subcommand handlers (chat, run, loop) for consistent error-exit
  behaviour.
  """
  sys.stderr.write(msg)
  sys.exit(code)


def safe_cleanup(obj: Any) -> None:
  """Run the cleanup hook if present (removes temp dirs for github/zip sources).

  Works for any object exposing an optional ``cleanup`` callable
  (:class:`ResolvedSource` or :class:`LoadedSource`). Failures are logged, not
  propagated — cleanup is best-effort during error shutdown.
  """
  cleanup = getattr(obj, "cleanup", None)
  if cleanup is not None:
    try:
      cleanup()
    except Exception:
      from structlog import get_logger

      get_logger(__name__).warning("source_cleanup_failed", error="cleanup raised")


def parse_run_overrides(
  argv: list[str],
) -> tuple[str | None, str | None, list[str]]:
  """Extract ``--agent`` and ``--prompt`` from argv (local argparse, not Clevis).

  Returns ``(agent, prompt, cleaned_argv)`` where ``cleaned_argv`` has the
  ``--agent``/``--prompt`` flags and their values removed, so Clevis doesn't
  choke on unknown args when parsing RunConfig/LoopConfig.
  """
  agent: str | None = None
  prompt: str | None = None
  args_to_remove: list[int] = []
  i = 1
  while i < len(argv):
    arg = argv[i]
    if arg == "--agent" and i + 1 < len(argv):
      agent = argv[i + 1]
      args_to_remove.extend([i, i + 1])
      i += 2
    elif arg == "--prompt" and i + 1 < len(argv):
      prompt = argv[i + 1]
      args_to_remove.extend([i, i + 1])
      i += 2
    else:
      i += 1

  cleaned = list(argv)
  for idx in sorted(args_to_remove, reverse=True):
    cleaned.pop(idx)
  return agent, prompt, cleaned


def register_source_agents(session: Session, loaded: LoadedSource) -> None:
  """Register the source's agent definitions into the session registry.

  Source wins on conflict: if a name collides with a built-in or configured
  agent, the source's definition replaces it via
  :meth:`AgentRegistry.override` (owner-confirmed per task 4.7).
  """
  if not loaded.components.agents:
    return
  for agent_def in loaded.components.agents:
    session.agents.override(agent_def, namespace=loaded.components.source)


def resolve_agent_and_prompt(
  cli_agent: str | None,
  cli_prompt: str | None,
  loaded: LoadedSource,
) -> tuple[str, str]:
  """Resolve agent name and prompt: CLI > manifest > error.

  Aborts with a clear message if neither CLI nor the manifest provides a value.
  Returns ``(agent_name, prompt)`` as non-None strings.
  """
  agent_name = cli_agent
  if agent_name is None:
    agent_name = loaded.agent
  if not agent_name:
    safe_cleanup(loaded)
    abort(
      "Error: no agent specified. Use --agent <name> or add [run] agent = "
      '"<name>" to the source\'s agent.toml.\n',
      1,
    )
  assert agent_name is not None  # abort exits, but mypy can't infer that

  prompt = cli_prompt
  if prompt is None:
    prompt = loaded.prompt
  if not prompt:
    safe_cleanup(loaded)
    abort(
      "Error: no prompt specified. Use --prompt <text> or add [run] prompt = "
      '"<text>" to the source\'s agent.toml.\n',
      1,
    )
  assert prompt is not None  # abort exits, but mypy can't infer that
  return agent_name, prompt


__all__ = [
  "MAX_PROMPT_BYTES",
  "abort",
  "check_enabled",
  "get_security_config",
  "load_subcommand_config",
  "parse_run_overrides",
  "register_source_agents",
  "resolve_agent_and_prompt",
  "safe_cleanup",
]
