# yoker-cli

The interactive **chat CLI** for [yoker](https://github.com/christophevg/yoker-core) — one of the
satellite packages in the yoker agent-harness ecosystem. This is the W3
extraction (DEC-08.3): the interactive REPL plus the `run`/`loop`
non-interactive commands, extracted from yoker-core into their own
distribution under a flat import namespace (`yoker_cli`).

## What it is

`yoker-cli` serves the same three commands it always did inside the yoker
monolith:

| Command | Description |
|---|---|
| `chat` | the interactive REPL (the default — a bare `yoker-cli` starts a chat) |
| `run`  | run an agentic package non-interactively (agent.toml / --agent / --prompt) |
| `loop` | run an agentic package at intervals (max-iterations, backoff, Ctrl+C) |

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
yoker-cli run <source>
yoker-cli loop <source>
yoker-cli help
yoker-cli version
```

Co-installed with yoker-core, the umbrella `yoker` router discovers this
package's plugin manifest and exposes the same commands:

```sh
yoker chat
yoker run <source>
yoker loop <source>
```

With plugin sources: `yoker-cli chat --with <plugin-package>` (same
`--with` handling as the umbrella `yoker` entry point).

## Development

```sh
make env-dev    # install dev environment (editable yoker-core via tool.uv.sources)
make check      # quality checks + tests
make test-all   # full test matrix (py311 / py312 / py313)
make build      # build sdist + wheel
```

The `[tool.uv.sources]` block in pyproject.toml points `yoker-core` at the
sibling checkout for local development only — it is dev-only metadata and
is never part of the published package.

## License

MIT — see [LICENSE](LICENSE).
