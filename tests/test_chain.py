"""Unmocked clevis-chain tests (DEC-22 ``--source`` ruling).

The positional-source saga (2026-12-26) showed a mocked suite can certify
a parse path that never actually executes: every handler test patched
``load_subcommand_config`` (or the handler itself), so the real clevis
chain with a source token in argv was never exercised — and the phantom
``yoker run <source>`` positional survived for three waves.

These tests run the REAL clevis chain — factory parse via this dist's
app-scoped parser (C4 ``parser=PARSER``, no mocks, TOML layers off for
isolation) — and pin the contract that actually works:

  - source travels as the ``--source`` flag (clevis is config-first;
    it generates only ``--flag`` arguments — positionals are not a thing)
  - ``chat`` is the ``default_cmd``: bare invocation and option soup
    land in chat via clevis's default-prepend dance (soup options must
    be unambiguous flags — prefix-ambiguous fragments like a bare
    ``--backend-ollama`` are argparse errors, not chat routing)
"""

from __future__ import annotations

import clevis
import pytest
from clevis import get_config, get_factory

from yoker_cli.config import PARSER, ChatConfig, LoopConfig, RunConfig


class TestParserScoping:
  """C4 app-scoped parser wiring (regression guard for the shared-parser era)."""

  @pytest.mark.parametrize("cls", [ChatConfig, RunConfig, LoopConfig])
  def test_factory_parser_is_this_apps_scoped_parser(self, cls: type) -> None:
    """Each config class's factory binds THIS dist's PARSER, not the
    clevis default parser — co-installed cores never collide."""
    assert get_factory(cls).parser is PARSER


class TestRealChain:
  """The unmocked parse chain: clevis factory parse, TOML layers off."""

  def test_run_source_flag_parses_through_real_chain(
    self, monkeypatch: pytest.MonkeyPatch
  ) -> None:
    """`yoker-cli run --source X --dry-run` fills source/dry_run for real."""
    monkeypatch.setattr("sys.argv", ["yoker-cli", "run", "--source", "some-pkg", "--dry-run"])
    config = get_config(RunConfig, name="test", user=False, project=False, cli=True)
    assert config.source == "some-pkg"
    assert config.dry_run is True

  def test_run_source_flag_via_explicit_args(self) -> None:
    """Same chain, explicit ``args=`` mode (no argv dependence)."""
    config = get_config(
      RunConfig,
      name="test",
      user=False,
      project=False,
      cli=True,
      args=["run", "--source", "explicit-pkg"],
    )
    assert config.source == "explicit-pkg"

  def test_loop_flags_parse_through_real_chain(self) -> None:
    """`yoker-cli loop --source X --interval N` fills LoopConfig for real."""
    config = get_config(
      LoopConfig,
      name="test",
      user=False,
      project=False,
      cli=True,
      args=["loop", "--source", "loop-pkg", "--interval", "7"],
    )
    assert config.source == "loop-pkg"
    assert config.interval == 7

  def test_no_source_token_yields_empty_source(self) -> None:
    """Without ``--source``, source stays empty (handler aborts with the
    ``--source`` usage hint; clevis never sees a positional)."""
    config = get_config(
      RunConfig,
      name="test",
      user=False,
      project=False,
      cli=True,
      args=["run", "--dry-run"],
    )
    assert config.source == ""
    assert config.dry_run is True


class TestDefaultCmdRouting:
  """chat is the default_cmd: bare + option soup land in chat (0.14.x parity)."""

  def test_bare_invocation_get_cmd_returns_chat(self, monkeypatch: pytest.MonkeyPatch) -> None:
    """`yoker-cli` (no args) → get_cmd routes to the default command."""
    monkeypatch.setattr("sys.argv", ["yoker-cli"])
    assert clevis.get_cmd(parser=PARSER) == "chat"

  def test_option_soup_get_cmd_returns_chat(self, monkeypatch: pytest.MonkeyPatch) -> None:
    """Option soup without a command token routes to chat."""
    monkeypatch.setattr("sys.argv", ["yoker-cli", "--session-id", "legacy"])
    assert clevis.get_cmd(parser=PARSER) == "chat"

  def test_option_soup_parses_into_chat_config(self, monkeypatch: pytest.MonkeyPatch) -> None:
    """Option soup parses into ChatConfig fields through the real chain."""
    monkeypatch.setattr("sys.argv", ["yoker-cli", "--session-id", "s1"])
    config = get_config(ChatConfig, name="test", user=False, project=False, cli=True)
    assert config.session_id == "s1"
