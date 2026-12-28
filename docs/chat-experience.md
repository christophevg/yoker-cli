# The Chat Experience

What it's like to work inside the interactive REPL (`yoker-cli chat` — or
`yoker cli chat` through the umbrella dispatcher).

## Interactive Session

```
╭────────────────────────────────── 👋 Welcome... ──────────────────────────────────╮
│ __   __    _                                                                      │
│ \ \ / /__ | | _____ _ __                                                          │
│  \ V / _ \| |/ / _ \ '__|                                                         │
│   | | (_) |   <  __/ |                                                            │
│   |_|\___/|_|\_\___|_| 0.1.0                                                      │
│ Model: gemini-2.5-flash-lite (provider: gemini)                                   │
│ Harness: yoker-dev v1.0 by Christophe VG                                          │
│ Session: Started '6040702bff5045b29e5528a723e1398c'                               │
│ Agent: default                                                                    │
│ The default/minimal Yoker agent.                                                  │
│ Tools: existence, file, git, github, list, make, mkdir, read +7 more (use /tools  │
│ for full list)                                                                    │
│ Skills: example, sing, analysis-integration, api2mod, baseweb, bug-fixing,        │
│ bug-hunting, commit +45 more (use /skills for full list)                          │
│ Thinking: on (use /think on|off|silent to toggle)                                 │
│ Type /help for available commands.                                                │
│ Press Ctrl+D (or Ctrl+Z on Windows) to quit.                                      │
╰───────────────────────────────────────────────────────────────────────────────────╯

> /help

Available commands:

  /help - Show available commands
  /think - Enable/disable thinking mode: /think [on|off]
  /skills - List available skills
  /context - Show current conversation context
  /tools - List all known tools with availability
  /agents - Show loaded agent and known agents

Type a message without / prefix to chat with the LLM.

> What's in the README.md file?

I'll read the README.md file for you.

The README.md file describes **Yoker**, a Python-based agent harness...

> ^D
Goodbye!
```

## Aborting a Turn

While the agent is working, press `Esc` twice (within about 0.6 s) to abort
the turn cleanly. Partial streaming output is discarded and a dim
`■ Turn aborted.` notice appears; the session returns to the prompt with the
agent still usable — no `Ctrl+C` + session-resume dance needed.

If a tool was executing when you aborted, the running tool finishes and its
result is kept; remaining tool calls of the batch are skipped.

`Ctrl+C` while a turn is running exits Yoker after the same clean teardown;
press it twice to force-quit immediately. At the idle prompt, `Ctrl+C`
behaves as before.

Note: keystrokes typed while a turn is running (other than the abort
shortcuts) are not buffered — they are discarded and will not appear in
the next prompt. Wait for the prompt before typing your next message.

## Interactive Input Features

The session supports:

| Feature | How to use |
|---------|------------|
| Multiline input | `Esc+Enter` adds newlines, `Enter` submits |
| Command history | `Up`/`Down` arrows navigate previous messages |
| History search | `Ctrl+R` searches through history |
| Mouse support | Click to position cursor |

## Slash Commands

| Command | Description |
|---------|-------------|
| `/help` | Show available commands |
| `/think on\|off\|silent` | Enable, disable, or silence LLM thinking trace |
| `/skills` | List available skills |
| `/context` | Show current conversation context |
| `/tools` | List all known tools with availability |
| `/agents` | Show loaded agent and known agents |
| `/export [path]` | Export the last response to a file (default: `yoker-response-<HHMMSS>.md` in the current directory) |

Any command name that matches a loaded skill is treated as a skill invocation. For
example, if a skill named `example` is loaded, `/example` injects the skill content
into the conversation.

## Thinking Mode

When enabled, the LLM shows its reasoning process in gray:

```
[Thinking]
Let me analyze this request...
I should check the file structure first...

[Response]
Based on my analysis, here's what I found...
```

## Batch mode

In pipelines, `--ui-mode batch` reads from stdin and writes the response
content to stdout; thinking, tool calls, errors, and statistics go to stderr:

```bash
printf "What is 2+2?\n" | yoker-cli chat --ui-mode batch
```
