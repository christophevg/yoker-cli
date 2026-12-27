# yoker-cli Agent Guide

## Positioning

`yoker-cli` is the W3 satellite of the yoker ecosystem (DEC-08.3): the
interactive chat REPL plus the `run` / `loop` non-interactive commands,
extracted from yoker-core into this standalone distribution (import
package `yoker_cli`, dist `yoker-cli`, script `yoker-cli`).

## Ecosystem ties

- Depends on `yoker-core` (SDK: Agent/Session, config, plugin machinery,
  sources). App helpers live in this package (`yoker_cli.shared`, DEC-22);
  zero `yoker.cli.*` imports remain.
- The umbrella (`yoker_dispatch`) pops the `cli` namespace token and calls
  `yoker_cli.__main__:main` — same dispatch as the standalone script.
- Program decisions: `../DECISIONS.md`, `../ECOSYSTEM.md` (owner-owned).

## Standards

Conform to the verbatim local copy `STANDARDS.md` (master lives at the
program level, `../STANDARDS.md`). Hatchling + src layout; floor
>=3.11; matrix 3.11–3.13; dev python 3.13 via committed `.python-version`.

## Runbook

| Task | Target |
|---|---|
| Set up | `make env-dev` (editable yoker-core via `[tool.uv.sources]`) |
| Check | `make check` — ruff format-check verify-only, lint, mypy, pytest |
| Test matrix | `make test-all` (tox legs py311–313) |
| Build | `make build` / inspect with `make verify-wheel` |
| Pre-publish | `make pre-publish` (README image check + version sync; upload owner-gated) |
| Launch | `make run` (= `uv run yoker-cli`) |

## Module structure

```text
src/yoker_cli/
├── __init__.py        # __YOKER_MANIFEST__ (CommandSpec chat/run/loop, TOP-LEVEL) + __version__
├── __main__.py        # standalone entry: builds registry from the manifest, reuses yoker.cli.router.route
├── shared.py          # app helpers: security, subcommand config, run overrides (relocated from core, DEC-22)
├── chat.py            # REPL handler (moved from yoker.cli.chat)
├── run.py             # non-interactive run handler (moved from yoker.cli.run)
├── loop.py            # interval loop handler (moved from yoker.cli.loop)
└── ui/                # UI layer (moved from yoker.ui): handlers, bridge, slash-commands
```

## Key contracts

- **Manifest as data**: `__YOKER_MANIFEST__` is built at import time with
  lambdas — importing `yoker_cli` must never import Clevis/Config, the UI
  tree, or start any I/O (the router's plugin scan imports every installed
  yoker-prefixed package).
- **Import hygiene**: moved→moved imports use `yoker_cli.*`; anything that
  remains in yoker-core (backends, config, context, events, exceptions,
  plugins, session) keeps `yoker.*` imports.
- **Trust gate**: `yoker run/loop` MUST NOT call `load_source` before
  `check_source_allowed` returns True (yoker-core security invariant —
  preserved verbatim in the moved handlers).
- The `--with` plugin-arg parsing is duplicated here (entry-point scope),
  mirroring umbrella `yoker.__main__._parse_plugin_args`.
