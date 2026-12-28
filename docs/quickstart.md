# Quickstart

First-run setup for `yoker-cli`: generate a configuration file, then start
chatting.

## 1. Install

```bash
pip install "yoker[cli]"     # umbrella + satellite in one line
# or the satellite alone:
pip install yoker-cli
```

## 2. Generate a configuration

```bash
yoker-cli init               # or: yoker init (umbrella namespace)
```

Interactive mode runs the bootstrap wizard (pick a provider and model, enter
an API key when needed). Non-interactive mode writes a default config:

```bash
yoker-cli init --no-interactive          # defaults, no prompts
yoker-cli init --path ./my-config.toml   # custom location
yoker-cli init --force                   # overwrite an existing file
```

See [Command Reference](cli.md#yoker-init-generate-configuration) for all
flags.

## 3. Chat

```bash
yoker-cli chat               # or just: yoker-cli (chat is the default)
```

Configuration is auto-discovered from `./yoker.toml`, then
`~/.yoker.toml`, then built-in defaults. All config behaviour
(providers, models, UI options) can also be passed per-invocation as
`--flags` — see the [Command Reference](cli.md).

## Through the umbrella dispatcher

With `yoker` and `yoker-cli` co-installed, the same flows via the top-level
command — the dispatcher pops the namespace token and hands over:

```bash
yoker cli chat               # == yoker-cli chat
yoker cli run --source pkgq  # == yoker-cli run --source pkgq
yoker init                   # == yoker-cli init (own namespace, no prefix)
```
