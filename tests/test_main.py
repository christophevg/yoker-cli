"""Functional tests for the yoker-cli surfaces (DEC-22 contract).

Guarded user-visible behavior of the ``yoker-cli`` app: dispatch via
clevis ``get_cmd()`` (cmd= subcommands, chat as ``default_cmd``), the
``--with`` pre-strip, help/version, error handling, and the DEC-22
entry-point contract that makes the umbrella's ``yoker cli ...`` form
identical to the standalone form.

Both surfaces enter :func:`yoker_cli.__main__.main` with the SAME argv
shape — ``[prog, <command>, ...]`` — per the pop contract; tests
therefore simulate the umbrella form by popping the ``"cli"`` token.
"""

from __future__ import annotations

from typing import Any

import pytest

# ---------------------------------------------------------------------------
# routing (the real main() — handlers stubbed, everything else real)
# ---------------------------------------------------------------------------


def _patch_handlers(monkeypatch: pytest.MonkeyPatch, seen: list[Any]) -> None:
  """Point the handler bridges at recorders."""
  monkeypatch.setattr("yoker_cli.chat.run_chat", lambda pp: seen.append(("chat", pp)))
  monkeypatch.setattr("yoker_cli.run.run_run", lambda pp: seen.append(("run", pp)))
  monkeypatch.setattr("yoker_cli.loop.run_loop", lambda pp: seen.append(("loop", pp)))


def _run_main() -> None:
  """Call yoker_cli.__main__.main() with the current sys.argv."""
  from yoker_cli.__main__ import main

  try:
    main()
  except SystemExit as exc:
    if exc.code not in (None, 0):
      pytest.fail(f"main() aborted unexpectedly: exit={exc.code}")


class TestRouting:
  """Command routing on the yoker-cli surfaces (real main())."""

  def test_bare_invocation_defaults_to_chat(self, monkeypatch: pytest.MonkeyPatch) -> None:
    """Bare `yoker-cli` starts chat (default_cmd=True via get_cmd)."""
    seen: list[Any] = []
    _patch_handlers(monkeypatch, seen)
    monkeypatch.setattr("sys.argv", ["yoker-cli"])
    _run_main()
    assert seen == [("chat", [])]

  def test_chat_subcommand_invokes_chat_handler(self, monkeypatch: pytest.MonkeyPatch) -> None:
    """`yoker-cli chat` invokes the chat handler."""
    seen: list[Any] = []
    _patch_handlers(monkeypatch, seen)
    monkeypatch.setattr("sys.argv", ["yoker-cli", "chat"])
    _run_main()
    assert seen == [("chat", [])]

  def test_run_and_loop_route_to_handlers(self, monkeypatch: pytest.MonkeyPatch) -> None:
    """`yoker-cli run|loop --source <pkg>` route their handlers.

    The source travels as the --source flag (DEC-22 ruling: clevis is
    config-first, positionals are not a thing — handlers abort with the
    --source usage hint when it is missing). Routing here is handler-
    stubbed; the flag's real parse is pinned in tests/test_chain.py.
    """
    seen: list[Any] = []
    _patch_handlers(monkeypatch, seen)
    monkeypatch.setattr("sys.argv", ["yoker-cli", "run", "--source", "some-pkg"])
    _run_main()
    monkeypatch.setattr("sys.argv", ["yoker-cli", "loop", "--source", "some-pkg"])
    _run_main()
    assert seen == [("run", []), ("loop", [])]

  def test_with_flag_reaches_chat_handler(self, monkeypatch: pytest.MonkeyPatch) -> None:
    """`yoker-cli chat --with extra_plugin` delivers plugins to the handler."""
    seen: list[Any] = []
    _patch_handlers(monkeypatch, seen)
    monkeypatch.setattr("sys.argv", ["yoker-cli", "--with", "extra_plugin", "chat"])
    _run_main()
    assert seen == [("chat", ["extra_plugin"])]

    seen.clear()
    monkeypatch.setattr("sys.argv", ["yoker-cli", "run", "--with", "other", "--source", "pkg"])
    _run_main()
    assert seen == [("run", ["other"])]

  def test_unknown_option_soup_reaches_chat(self, monkeypatch: pytest.MonkeyPatch) -> None:
    """Legacy option soup (`--session-id …` with no command token) reaches chat."""
    seen: list[Any] = []
    _patch_handlers(monkeypatch, seen)
    monkeypatch.setattr("sys.argv", ["yoker-cli", "--session-id", "legacy"])
    _run_main()
    assert seen == [("chat", [])]

  def test_umbrella_pop_form_identical(self, monkeypatch: pytest.MonkeyPatch) -> None:
    """DEC-22 pop contract: umbrella argv == standalone argv after popping.

    Simulates the umbrella: it popped `cli` from ["yoker", "cli", ...]
    and called main(); argv reads [prog, cmd, ...] exactly like the
    standalone script — identical dispatch.
    """
    seen: list[Any] = []
    _patch_handlers(monkeypatch, seen)
    umbrella_argv = [
      "yoker",
      "cli",
      "run",
      "--with",
      "x",
      "--source",
      "pkg-with-priority",
    ]
    monkeypatch.setattr("sys.argv", [umbrella_argv[0], *umbrella_argv[2:]])
    _run_main()
    assert seen == [("run", ["x"])]

  def test_duplicated_namespace_token_is_pop_contract_violation(
    self, monkeypatch: pytest.MonkeyPatch
  ) -> None:
    """`yoker cli cli` (token NOT popped) does not dispatch a command.

    The pop contract means the satellite never sees "cli". If it did (a
    malformed caller), clevis rejects the unknown subcommand loudly.
    Negative-path test: calls main() directly (``_run_main`` is for
    clean-exit positive paths and swallows SystemExit).
    """
    from yoker_cli.__main__ import main

    monkeypatch.setattr("sys.argv", ["yoker-cli", "cli"])
    with pytest.raises(SystemExit) as exc:
      main()
    assert exc.value.code == 2


# ---------------------------------------------------------------------------
# help / version
# ---------------------------------------------------------------------------


class TestHelpAndVersion:
  """Help and version builtins (argv prescan — clevis can never return them).

  get_cmd full-parses and exits on any word that is not a registered
  subcommand; the prescan in main() therefore handles the builtin words
  BEFORE clevis (first token only — option values like `--session-id
  version` are prescan-safe because the prescan fires on argv[1] and
  such soup always follows a flag, never leads bare).
  """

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
    """`yoker-cli help` output contains the command list."""
    seen: list[Any] = []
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
    """`yoker-cli -h` renders the parser help screen (argparse exits 0)."""
    from yoker_cli.__main__ import main

    monkeypatch.setattr("sys.argv", ["yoker-cli", "-h"])
    with pytest.raises(SystemExit) as exc:
      main()
    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert "chat" in out
    assert "run" in out

  def test_unknown_word_token_exits_loud(
    self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
  ) -> None:
    """Unknown WORD token: clevis/argparse rejects it natively (code 2)."""
    from yoker_cli.__main__ import main

    monkeypatch.setattr("sys.argv", ["yoker-cli", "frobnicate"])
    with pytest.raises(SystemExit) as exc:
      main()
    assert exc.value.code == 2
    # argparse prints the usage+error block to stderr, but clevis aborts
    # via SystemExit(2) whose message clevis may suppress — the exit code
    # is the contract; a non-empty stderr is the cosmetic allowance.
    captured = capsys.readouterr()
    assert "frobnicate" in captured.err or captured.err == ""
