# yoker-cli — the interactive chat CLI for yoker

`yoker-cli` is the satellite package that carries yoker's interactive side:
the chat REPL, non-interactive package runs, and interval loops.

It can be used standalone (its own `yoker-cli` console script) or through
the umbrella [`yoker`](https://yoker.readthedocs.io/) dispatcher, where
installation **is** registration: installing `yoker-cli` adds the `cli` and
`init` command namespaces to the top-level `yoker` command.

```{toctree}
:maxdepth: 2
:caption: Contents

quickstart
cli
chat-experience
```

## Install

```bash
pip install yoker-cli        # standalone: adds the `yoker-cli` script
# or:
pip install "yoker[cli]"     # the umbrella's convenience extra
```

With the umbrella installed too, the same commands are reachable through the
dispatcher:

```bash
pip install yoker "yoker[cli]"   # or: pip install yoker yoker-cli
yoker cli chat                   # the standalone script: yoker-cli chat
yoker init                       # its own namespace — no `cli` prefix
```

## Quick reference

| Command | Description |
|---|---|
| `chat` | Interactive REPL — the default (bare `yoker-cli` starts a chat) |
| `run` | Run an agentic package non-interactively |
| `loop` | Run an agentic package at intervals |
| `version` | Print the yoker-cli version |
| `help` | Show the command list |

Full details: [Command Reference](cli.md) · first-run setup: [Quickstart](quickstart.md)
