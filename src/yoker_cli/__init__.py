"""yoker-cli — the interactive chat CLI for yoker.

This package is the W3 extraction of yoker-core's app layer (DEC-08.3):
the ``chat`` REPL plus the ``run`` / ``loop`` non-interactive commands move
here under a flat import namespace. It serves three surfaces:

  - ``yoker-cli [...]`` — its own standalone console script
    (:mod:`yoker_cli.__main__`), with ``chat`` as the default command.
  - ``yoker chat|run|loop [...]`` — when co-installed with yoker-core,
    the :mod:`yoker.cli.router` discovers this package's
    ``__YOKER_MANIFEST__`` and registers the three commands (auto-derived
    ``cli`` namespace is NOT used — the specs explicitly register
    top-level to preserve 0.14.x compatibility).
  - Python API — ``yoker_cli.chat.run_chat`` &c. stay importable for
    scripts and tests.

This module is import-safe: importing it must NOT construct any Agent,
backend, or UI. The manifest only declares command handlers — no side
effects at import time.
"""

from yoker.plugins import PluginManifest
from yoker.plugins.manifest import CommandSpec

__version__ = "0.1.0"

__YOKER_MANIFEST__ = PluginManifest(
  commands=[
    CommandSpec(
      name="chat",
      handler=lambda: __import__("yoker_cli.chat", fromlist=["run_chat"]).run_chat([]),
      help="Start the interactive REPL (default)",
      default=True,
      namespace="",
    ),
    CommandSpec(
      name="run",
      handler=lambda: __import__("yoker_cli.run", fromlist=["run_run"]).run_run([]),
      help="Run an agentic package non-interactively",
      namespace="",
    ),
    CommandSpec(
      name="loop",
      handler=lambda: __import__("yoker_cli.loop", fromlist=["run_loop"]).run_loop([]),
      help="Run an agentic package at intervals",
      namespace="",
    ),
  ],
)

__all__ = ["__YOKER_MANIFEST__", "__version__"]
