"""Standalone entry point for the ``yoker-cli`` console script.

``yoker-cli`` is the W3-extracted interactive chat CLI (DEC-08.3). This
entry point REUSES yoker-core's command router (:mod:`yoker.cli.router` /
:func:`yoker.cli.router.route`) — no routing logic is reimplemented here.

How it works:

1. A :class:`~yoker.cli.router.CommandRegistry` is built with the specs
   from THIS package's ``__YOKER_MANIFEST__`` (chat/run/loop, all wired
   TOP-LEVEL so the standalone surface is exactly ``yoker-cli <command>``;
   chat is the default — a bare ``yoker-cli`` starts the REPL).
2. ``route()`` then discovers the installed manifests as usual. On the
   dev box this includes yoker-core's ``yoker`` package (no commands) and
   any other installed yoker-prefixed dists; their commands are registered
   as collisions ONLY if they claim the same top-level names — the
   registry warns-and-ignores duplicates, keeping the pinned surface.
3. ``version`` / ``help`` behave exactly as the yoker router's built-ins,
   printed for the yoker-cli surface.

The ``--with`` plugin-argument handling of the umbrella ``yoker`` entry
point is preserved: chat/run/loop handlers accept the extracted plugin
package list.
"""

from __future__ import annotations

import sys

from yoker.cli.router import CommandRegistry, route
from yoker.plugins.manifest import CommandSpec

from yoker_cli import __YOKER_MANIFEST__


def main() -> None:
  """Run the standalone yoker-cli surface through yoker-core's router."""
  plugin_packages, sys.argv = _parse_plugin_args()

  registry = CommandRegistry()
  for spec in __YOKER_MANIFEST__.commands:
    if spec.name == "chat":
      handler = lambda pp=plugin_packages: _run_chat(pp)  # noqa: E731
      registry.register(
        CommandSpec(
          name="chat", handler=handler, help=spec.help, default=spec.default, namespace=""
        )
      )
    elif spec.name == "run":
      handler = lambda pp=plugin_packages: _run_run(pp)  # noqa: E731
      registry.register(CommandSpec(name="run", handler=handler, help=spec.help, namespace=""))
    elif spec.name == "loop":
      handler = lambda pp=plugin_packages: _run_loop(pp)  # noqa: E731
      registry.register(CommandSpec(name="loop", handler=handler, help=spec.help, namespace=""))
    else:
      registry.register(spec)

  # The standalone surface routes with a PRE-SEEDED registry but WITHOUT
  # the Clevis subcommand parser: `route()` would otherwise hand unknown
  # argv to Clevis (chosee among the umbrella's yoker chat/run/loop/...)
  # and die on `yoker-cli frobnicate`. The router's _legacy_fallthrough
  # reads the last-routed registry: for the standalone surface it must
  # bypass the Clevis parser entirely and land on THIS dist's chat. The
  # `route()` call below still handles help/version/builtins; the
  # fallthrough path is pre-empted here.
  from yoker.cli import router as _core_router

  first = sys.argv[1] if len(sys.argv) > 1 else None
  is_builtin = first in (None, "help", "version", "--help", "-h")
  known_command = first in {s.name for s in __YOKER_MANIFEST__.commands}
  if not is_builtin and not known_command:
    _core_router._registry = registry  # surface identity for the router
    _run_chat(plugin_packages)
    return

  route(sys.argv, registry)


def _run_chat(plugin_packages: list[str]) -> None:
  from yoker_cli.chat import run_chat

  run_chat(plugin_packages)


def _run_run(plugin_packages: list[str]) -> None:
  from yoker_cli.run import run_run

  run_run(plugin_packages)


def _run_loop(plugin_packages: list[str]) -> None:
  from yoker_cli.loop import run_loop

  run_loop(plugin_packages)


def _parse_plugin_args(argv: list[str] | None = None) -> tuple[list[str], list[str]]:
  """Extract --with plugin arguments before standard parsing (as yoker does)."""
  from yoker.cli.shared import abort

  plugin_packages: list[str] = []
  args_to_remove: list[int] = []
  i = 1
  if argv is None:
    argv = sys.argv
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
