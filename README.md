# yoker-cli

The interactive **chat CLI** for [yoker](https://github.com/christophevg/yoker-core) — one of the
satellite packages in the yoker agent-harness ecosystem. It carries the
interactive REPL plus the `run`/`loop` non-interactive commands, under a flat
import namespace (`yoker_cli`).

## What it is

`yoker-cli` serves four commands:

| Command | Description |
|---|---|
| `chat` | the interactive REPL (the default — a bare `yoker-cli` starts a chat) |
| `run`  | run an agentic package non-interactively (agent.toml / --agent / --prompt) |
| `loop` | run an agentic package at intervals (max-iterations, backoff, Ctrl+C) |
| `init` | generate a `~/.yoker.toml` config (wizard or `--no-interactive`) |

## Install

```sh
uv add yoker-cli        # or: pip install yoker-cli
```

Installs with the `yoker-core` SDK as its sole hard dependency (plus
prompt_toolkit / rich / pyfiglet for the UI).

## Usage

Standalone (its own console script):

```sh
yoker-cli chat          # or just: yoker-cli
yoker-cli run --source <source>
yoker-cli loop --source <source>
yoker-cli init          # or: yoker init (umbrella namespace)
yoker-cli version
```

With plugin sources: `yoker-cli chat --with <plugin-package>` (the same
`--with` handling on both surfaces).

Co-installed with the umbrella `yoker` dispatcher, the commands are also
reachable through the top-level command — installation **is** registration:
the dispatcher pops the namespace token and calls this package's
`main()`:

```sh
yoker cli chat             # == yoker-cli chat
yoker cli run --source pkgq
yoker cli loop --source pkgq
yoker init                 # own namespace, registered directly (no `cli` prefix)
```

Read the full documentation at [yoker-cli.readthedocs.io](https://yoker-cli.readthedocs.io/)
— command reference, quickstart, and the chat experience.

## Development

```sh
make env-dev    # install dev environment (editable yoker-core via tool.uv.sources)
make check      # quality checks + tests
make test-all   # full test matrix (py311 / py312 / py313)
make build      # build sdist + wheel
make docs       # build the docs site (docs/, Sphinx)
```

The `[tool.uv.sources]` block in pyproject.toml points `yoker-core` at the
sibling checkout for local development only — it is dev-only metadata and
is never part of the published package.

## License

MIT — see [LICENSE](LICENSE).
