"""The ``yoker-cli`` app — both surfaces enter here.

DEC-22: the app is a clean Clevis implementation. The ``chat``/``run``/
``loop`` config classes (:mod:`yoker_cli.config`) register clevis
subcommands (``cmd=``; chat carries ``default_cmd=True``), so dispatch
reads the subcommand token straight from argv via clevis
(:func:`clevis.get_cmd`) — no command registry, no router, no manifest.

Surfaces (the argv shape is IDENTICAL for both — DEC-22 pop contract):

  - ``yoker-cli [...]`` — the standalone console script
    (``[project.scripts]`` → ``yoker_cli.__main__:main``).
  - ``yoker cli [...]`` — the umbrella (:mod:`yoker_dispatch.__main__`)
    POPS the namespace token (``sys.argv[1]``) and calls this ``main()``;
    argv then reads ``[prog, <command>, ...]`` exactly as if the
    standalone script had been invoked.

Entry point (pyproject; installation IS registration):

.. code-block:: toml

   [project.entry-points."yoker.commands"]
   cli = "yoker_cli.__main__"      # no colon → ep.load() IS this module

Dispatch contract (unmocked-chain verified, see tests/test_chain.py):

  - The source travels as ``--source`` (clevis is config-first: it
    generates only ``--flag`` overrides for dataclass fields; positional
    arguments are not a thing).
  - The legacy option soup (``yoker-cli --backend-ollama-model X`` with
    no command token) lands in chat: clevis's ``default_cmd=True``
    prepends the default token before parsing (0.14.x behavior).
  - ``version`` / ``help`` are builtin words handled by an argv prescan
    BEFORE clevis (clevis full-parses and exits on any word that is not
    a registered subcommand, so ``get_cmd`` can never return them).
    As first token only; the parser name in help output is this dist's
    (``yoker-cli``) even on the ``yoker cli`` surface — accepted pop
    cosmetic, DEC-22.
  - Unknown words exit natively by argparse (``invalid choice``, code 2)
    — ``main()`` never sees them.
  - ``--with`` plugin packages are pre-stripped before clevis parsing
    (unchanged, as in 0.14.x).
"""

from __future__ import annotations

import sys

import clevis

from yoker_cli.config import PARSER, ChatConfig, LoopConfig, RunConfig  # noqa: F401 — registers subcommands

__version__ = "0.1.0"

_BUILTIN_WORDS = ("version", "help")

_HELP = (
  "usage: yoker-cli <command> [args…]\n"
  "\n"
  "  chat              Start the interactive REPL (default)\n"
  "  run               Run an agentic package non-interactively (--source <source>)\n"
  "  loop              Run an agentic package at intervals (--source <source>)\n"
  "  version           Print the yoker-cli version\n"
  "  help              Show this help (or: yoker-cli <command> -h)\n"
)


def main() -> None:
  """Dispatch the yoker-cli surface (standalone script AND umbrella pop).

  Builtin words are prescanned first (see module docstring); ``--with X``
  args are then collected and stripped; clevis finally reads the (possibly
  default-prepended) subcommand token from argv — via THIS dist's
  app-scoped parser (C4), so a co-installed core with its own ``cmd=``
  registrations never collides with this app.
  """
  if len(sys.argv) > 1 and sys.argv[1] in _BUILTIN_WORDS:
    if sys.argv[1] == "version":
      print(__version__)
    else:
      print(_HELP)
    return

  from yoker_cli.chat import run_chat  # lazy: import-light dispatch surface
  from yoker_cli.loop import run_loop
  from yoker_cli.run import run_run

  plugin_packages, sys.argv = _parse_plugin_args()

  cmd = clevis.get_cmd(parser=PARSER)

  if cmd == "chat":
    run_chat(plugin_packages)
  elif cmd == "run":
    run_run(plugin_packages)
  elif cmd == "loop":
    run_loop(plugin_packages)
  else:
    # Unreachable by construction: unknown words exit inside clevis
    # (argparse "invalid choice", code 2) and chat's default_cmd=True
    # guarantees a token. Reaching here means a clevis contract change —
    # fail loudly rather than guess.
    raise AssertionError(f"clevis get_cmd returned unexpected {cmd!r}")


def _parse_plugin_args() -> tuple[list[str], list[str]]:
  """Extract --with plugin arguments before clevis parsing (as 0.14.x)."""
  from yoker.cli.shared import abort  # still-core scaffolding (strip wave relocates)

  plugin_packages: list[str] = []
  args_to_remove: list[int] = []
  argv = sys.argv
  i = 1
  while i < len(argv):
    arg = argv[i]
    if arg == "--with":
      if i + 1 < len(argv):
        plugin_packages.append(argv[i + 1])
        args_to_remove.extend([i, i + 1])
        i += 2
      else:
        abort("Error: --with requires a package name\n", 1)
    else:
      i += 1

  cleaned = list(argv)
  for idx in sorted(args_to_remove, reverse=True):
    cleaned.pop(idx)

  return plugin_packages, cleaned


if __name__ == "__main__":
  main()
