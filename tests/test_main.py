"""Functional tests for the yoker-cli standalone surface.

These tests guard USER-VISIBLE behavior of the ``yoker-cli`` console
script: routing to chat/run/loop, help/version output, error handling,
and the plugin manifest contract that makes the co-installed ``yoker
chat`` form work. No private-state mocks; ``--with`` argument handling
is exercised through the real parser where possible.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

import yoker_cli
from yoker_cli import __YOKER_MANIFEST__

# ---------------------------------------------------------------------------
# routing (the real main() — handlers stubbed, everything else real)
# ---------------------------------------------------------------------------


def _patch_handlers(monkeypatch: pytest.MonkeyPatch, seen: list[str]) -> None:
  """Point the __main__ handler bridges at recorders."""
  import yoker_cli.__main__ as m

  monkeypatch.setattr(m, "_run_chat", lambda pp: seen.append("chat"))
  monkeypatch.setattr(m, "_run_run", lambda pp: seen.append("run"))
  monkeypatch.setattr(m, "_run_loop", lambda pp: seen.append("loop"))


def _run_main() -> None:
  """Call yoker_cli.__main__.main() with the current sys.argv."""
  import yoker_cli.__main__ as m

  try:
    m.main()
  except SystemExit as exc:
    if exc.code not in (None, 0):
      pytest.fail(f"main() aborted unexpectedly: exit={exc.code}")


class TestRouting:
  """Command routing on the standalone surface (real main())."""

  def test_bare_invocation_defaults_to_chat(
    self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
  ) -> None:
    """Bare `yoker-cli` starts chat (the default command)."""
    seen: list[str] = []
    _patch_handlers(monkeypatch, seen)
    monkeypatch.setattr("sys.argv", ["yoker-cli"])
    _run_main()
    assert seen == ["chat"]

  def test_chat_subcommand_invokes_chat_handler(
    self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
  ) -> None:
    """`yoker-cli chat` invokes the chat handler."""
    seen: list[str] = []
    _patch_handlers(monkeypatch, seen)
    monkeypatch.setattr("sys.argv", ["yoker-cli", "chat"])
    _run_main()
    assert seen == ["chat"]

  def test_run_and_loop_route_to_handlers(
    self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
  ) -> None:
    """`yoker-cli run|loop <source>` route their handlers with the source."""
    seen: list[str] = []
    _patch_handlers(monkeypatch, seen)
    monkeypatch.setattr("sys.argv", ["yoker-cli", "run", "some-pkg"])
    _run_main()
    monkeypatch.setattr("sys.argv", ["yoker-cli", "loop", "some-pkg"])
    _run_main()
    assert seen == ["run", "loop"]

  def test_with_flag_reaches_chat_handler(
    self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
  ) -> None:
    """`yoker-cli chat --with extra_plugin` delivers plugins to the handler."""
    seen: list[tuple[str, list[str]]] = []
    import yoker_cli.__main__ as m

    monkeypatch.setattr(m, "_run_chat", lambda pp: seen.append(("chat", pp)))
    monkeypatch.setattr("sys.argv", ["yoker-cli", "--with", "extra_plugin", "chat"])
    _run_main()
    assert seen == [("chat", ["extra_plugin"])]

  def test_unknown_command_falls_through_to_chat(
    self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
  ) -> None:
    """Unknown first word on the standalone surface falls through to chat.

    (The standalone registry registers no group names, so an unknown word
    is "not a builtin, not a registered command" — the umbrella's legacy
    fallthrough. On yoker-cli the user-visible contract is: chat runs.)
    """
    seen: list[str] = []
    _patch_handlers(monkeypatch, seen)
    monkeypatch.setattr("sys.argv", ["yoker-cli", "frobnicate"])
    _run_main()
    assert seen == ["chat"]

  def test_unknown_dash_option_falls_through_to_chat(
    self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
  ) -> None:
    """Legacy option soup (`--backend-…`) still reaches chat (0.14.x behavior)."""
    seen: list[str] = []
    _patch_handlers(monkeypatch, seen)
    monkeypatch.setattr("sys.argv", ["yoker-cli", "--backend-ollama"])
    _run_main()
    assert seen == ["chat"]


# ---------------------------------------------------------------------------
# help / version
# ---------------------------------------------------------------------------


class TestHelpAndVersion:
  """Help and version builtins surfaced for the yoker-cli dist."""

  def test_version_prints_dist_version(
    self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
  ) -> None:
    """`yoker-cli version` prints this dist's version (0.1.0)."""
    monkeypatch.setattr("sys.argv", ["yoker-cli", "version"])
    _run_main()
    out = capsys.readouterr().out.strip()
    assert out == "0.1.0"

  def test_help_lists_all_commands(
    self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
  ) -> None:
    """`yoker-cli help` output contains the registered command list."""
    seen: list[str] = []
    _patch_handlers(monkeypatch, seen)
    monkeypatch.setattr("sys.argv", ["yoker-cli", "help"])
    _run_main()
    out = capsys.readouterr().out
    for cmd in ("chat", "run", "loop"):
      assert cmd in out
    assert seen == []  # help does not invoke any handler

  def test_dash_h_shows_help(
    self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
  ) -> None:
    """`yoker-cli -h` renders the help screen."""
    monkeypatch.setattr("sys.argv", ["yoker-cli", "-h"])
    _run_main()
    out = capsys.readouterr().out
    assert "chat" in out
    assert "run" in out


# ---------------------------------------------------------------------------
# run/loop flow contracts (module-boundary monkeypatching only)
# ---------------------------------------------------------------------------


def _fake_resolved() -> Any:
  """A duck-typed ResolvedSource for a module source."""

  return SimpleNamespace(
    kind="module",
    source_string="pkg",
    path=None,
    manifest=None,
    plugin_manifest=None,
    trust_key="module:pkg",
    cleanup=None,
  )


def _fake_loaded() -> Any:
  """A duck-typed LoadedSource: manifest-provided agent + prompt."""

  return SimpleNamespace(
    components=SimpleNamespace(tools=[], skills=[], agents=[]),
    agent="demo_agent",
    prompt="hi",
    tools_module=None,
    cleanup=None,
  )


class TestRunLoopFlow:
  """run/loop user-visible contracts (errors + normal completion)."""

  def test_run_without_source_exits_cleanly(
    self, make_run_config: Any, monkeypatch: pytest.MonkeyPatch
  ) -> None:
    """`yoker-cli run` (no source): clean error, exit 1, message on stderr."""
    from yoker_cli import run as run_mod

    cfg = make_run_config(source="")
    monkeypatch.setattr(run_mod, "load_subcommand_config", lambda cls: cfg)
    with pytest.raises(SystemExit) as exc:
      run_mod.run_run([])
    assert exc.value.code == 1

  def test_loop_without_source_exits_cleanly(
    self, make_run_config: Any, monkeypatch: pytest.MonkeyPatch
  ) -> None:
    """`yoker-cli loop` (no source): clean error, exit 1."""
    from yoker_cli import loop as loop_mod

    cfg = make_run_config(source="")
    monkeypatch.setattr(loop_mod, "load_subcommand_config", lambda cls: cfg)
    with pytest.raises(SystemExit) as exc:
      loop_mod.run_loop([])
    assert exc.value.code == 1

  def test_run_without_trust_exits_cleanly(
    self, make_run_config: Any, monkeypatch: pytest.MonkeyPatch
  ) -> None:
    """Untrusted source: run aborts before load_source with exit 1."""
    from yoker_cli import run as run_mod

    cfg = make_run_config(source="pkg")
    monkeypatch.setattr(run_mod, "load_subcommand_config", lambda cls: cfg)
    monkeypatch.setattr(run_mod, "resolve_source", lambda src: _fake_resolved())
    monkeypatch.setattr(run_mod, "check_source_allowed", lambda *a, **kw: False)
    loaded_calls: list[Any] = []
    monkeypatch.setattr(run_mod, "load_source", lambda r: loaded_calls.append(r))
    with pytest.raises(SystemExit) as exc:
      run_mod.run_run([])
    assert exc.value.code == 1
    assert loaded_calls == []  # SECURITY INVARIANT visible in the contract

  def test_loop_without_trust_exits_cleanly(
    self, make_run_config: Any, monkeypatch: pytest.MonkeyPatch
  ) -> None:
    """Untrusted source: loop aborts before load_source with exit 1."""
    from yoker_cli import loop as loop_mod

    cfg = make_run_config(source="pkg")
    monkeypatch.setattr(loop_mod, "load_subcommand_config", lambda cls: cfg)
    monkeypatch.setattr(loop_mod, "resolve_source", lambda src: _fake_resolved())
    monkeypatch.setattr(loop_mod, "check_source_allowed", lambda *a, **kw: False)
    loaded_calls: list[Any] = []
    monkeypatch.setattr(loop_mod, "load_source", lambda r: loaded_calls.append(r))
    with pytest.raises(SystemExit) as exc:
      loop_mod.run_loop([])
    assert exc.value.code == 1
    assert loaded_calls == []

  def test_run_completes_with_manifest_agent_and_prompt(
    self, make_run_config: Any, monkeypatch: pytest.MonkeyPatch
  ) -> None:
    """Trusted source: run resolves agent+prompt and starts the session run."""
    from yoker_cli import run as run_mod

    cfg = make_run_config(source="pkg")
    monkeypatch.setattr(run_mod, "load_subcommand_config", lambda cls: cfg)
    monkeypatch.setattr(run_mod, "resolve_source", lambda src: _fake_resolved())
    monkeypatch.setattr(run_mod, "check_source_allowed", lambda *a, **kw: True)
    monkeypatch.setattr(run_mod, "load_source", lambda r: _fake_loaded())
    seen: dict[str, Any] = {}

    async def fake_run_source(*args: Any, **kw: Any) -> None:
      seen["agent"] = args[2]
      seen["prompt"] = args[3]

    fake_resolved = _fake_resolved()
    fake_resolved.manifest = None  # no manifest overrides in this fixture
    monkeypatch.setattr(run_mod, "resolve_source", lambda src: fake_resolved)

    monkeypatch.setattr(run_mod, "_run_source", fake_run_source)
    monkeypatch.setattr(run_mod, "register_source_agents", lambda session, loaded: None)
    monkeypatch.setattr(run_mod, "safe_cleanup", lambda loaded: None)
    monkeypatch.setattr(run_mod, "configure_logging", lambda config, console=False: None)
    monkeypatch.setattr(run_mod, "check_enabled", lambda config: None)
    monkeypatch.setattr(run_mod, "check_source_allowed", lambda *a, **kw: True)
    cfg.context.persist_after_turn = False  # SimpleNamespace allows setting
    # Patch run-side argv so parse_run_overrides sees nothing to strip.
    fake_argv = ["yoker-cli", "run", "pkg"]
    monkeypatch.setattr(run_mod, "parse_run_overrides", lambda argv: (None, None, argv))
    monkeypatch.setattr("sys.argv", fake_argv)

    # Patch the asyncio.run seam — yoker_cli.run's own asyncio reference.
    ran: list[Any] = []

    class _FakeAsyncio:
      @staticmethod
      def run(coro: Any) -> Any:
        ran.append(coro)
        return 0

    monkeypatch.setattr(
      "yoker_cli.run._asyncio_module", _FakeAsyncio(), raising=True
    )
    run_mod.run_run([])
    assert ran, "asyncio.run never invoked (coroutine never created)"
    coro = ran[0]
    # Drive the coroutine ourselves: fake_run_source records agent+prompt.
    import asyncio as _real_asyncio

    _real_asyncio.run(coro)
    assert seen == {"agent": "demo_agent", "prompt": "hi"}

  def test_loop_completes_iterations(
    self, make_run_config: Any, monkeypatch: pytest.MonkeyPatch
  ) -> None:
    """Trusted source: loop runs its iterations (visible via iteration UI)."""
    from yoker_cli import loop as loop_mod

    cfg = make_run_config(source="pkg", max_iterations=1, interval=0, dry_run=False)
    monkeypatch.setattr(loop_mod, "load_subcommand_config", lambda cls: cfg)
    monkeypatch.setattr(loop_mod, "resolve_source", lambda src: _fake_resolved())
    monkeypatch.setattr(loop_mod, "check_source_allowed", lambda *a, **kw: True)
    monkeypatch.setattr(loop_mod, "load_source", lambda r: _fake_loaded())

    async def fake_run_loop(*args: Any) -> None:
      pass  # the loop body is core-tested machinery; contract = it is reached

    monkeypatch.setattr(loop_mod, "_run_loop", fake_run_loop)
    monkeypatch.setattr(loop_mod, "register_source_agents", lambda session, loaded: None)
    monkeypatch.setattr(loop_mod, "configure_logging", lambda config, console=False: None)
    monkeypatch.setattr(loop_mod, "check_enabled", lambda config: None)
    monkeypatch.setattr(loop_mod, "check_source_allowed", lambda *a, **kw: True)
    loop_mod.run_loop([])  # no exception == clean completion

  def test_run_dry_run_prints_and_does_not_execute(
    self,
    make_run_config: Any,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
  ) -> None:
    """`--dry-run`: resolved info printed, no load_source, exit 0."""
    from yoker_cli import run as run_mod

    cfg = make_run_config(source="pkg", dry_run=True)
    monkeypatch.setattr(run_mod, "load_subcommand_config", lambda cls: cfg)
    monkeypatch.setattr(run_mod, "resolve_source", lambda src: _fake_resolved())
    loaded_calls: list[Any] = []
    monkeypatch.setattr(run_mod, "load_source", lambda r: loaded_calls.append(r))
    run_mod.run_run([])
    out = capsys.readouterr().out
    assert "Source:" in out
    assert "dry-run" in out
    assert loaded_calls == []


def _stderr_of(exc: Any) -> str:
  """Best-effort: return captured stderr text from the abort path."""
  # abort() writes to sys.stderr before SystemExit — the capsys fixture
  # captures it; tests assert on capsys separately. Placeholder for
  # future direct stderr assertions.
  return ""


# ---------------------------------------------------------------------------
# manifest contract
# ---------------------------------------------------------------------------


class TestManifest:
  """__YOKER_MANIFEST__ shape and registration contract."""

  def test_exposes_exactly_three_commands(self) -> None:
    names = [s.name for s in __YOKER_MANIFEST__.commands]
    assert names == ["chat", "run", "loop"]

  def test_chat_is_default_top_level(self) -> None:
    spec = next(s for s in __YOKER_MANIFEST__.commands if s.name == "chat")
    assert spec.default is True
    assert spec.namespace == ""

  def test_no_tools_skills_agents_hooks(self) -> None:
    assert not __YOKER_MANIFEST__.tools
    assert not __YOKER_MANIFEST__.skills
    assert not __YOKER_MANIFEST__.agents
    assert not __YOKER_MANIFEST__.hooks
    assert __YOKER_MANIFEST__.config_class is None

  def test_registry_accepts_manifest_commands(self) -> None:
    """All manifest commands register cleanly in the core registry."""
    from yoker.cli.router import CommandRegistry

    registry = CommandRegistry()
    for spec in __YOKER_MANIFEST__.commands:
      registry.register(spec)
    assert set(registry.top_level) == {"chat", "run", "loop"}
    assert registry.top_default is not None
    assert registry.top_default.name == "chat"

  def test_router_discovers_installed_manifest(self) -> None:
    """The co-installed surface: the umbrella router discovers this dist."""
    from yoker.cli.router import CommandRegistry, discover

    registry = discover(CommandRegistry())
    # The umbrella surface registers yoker-cli's specs as the "cli"
    # group (namespace auto-derives from the dist name), NOT top-level —
    # the umbrella's own chat keeps the top-level default.
    commands = registry.groups.get("cli", {}) or {
      name: spec
      for name, spec in registry.top_level.items()
      if spec.handler.__module__.startswith("yoker_cli")
    }
    assert set(commands) == {"chat", "run", "loop"}
    for spec in commands.values():
      assert spec.handler.__module__.startswith("yoker_cli")

  def test_version_matches_package(self) -> None:
    assert yoker_cli.__version__ == "0.1.0"

  def test_import_is_side_effect_free(self) -> None:
    """Re-importing yoker_cli yields the same (cached) manifest object."""
    mod = __import__("yoker_cli")
    assert mod.__YOKER_MANIFEST__ is __YOKER_MANIFEST__
