"""Functional test for the yoker-cli public config surface (de-shim step 1).

``yoker_cli.config`` owns the Clevis config classes for this dist's
subcommands (copied from yoker-core's ``yoker.cli.commands`` in the W3
de-shim). This test asserts the public surface: the three classes are
exported and each carries the clevis ``@configclass`` factory metadata
(``cmd=chat/run/loop`` — read via clevis's ``get_factory``, the same
accessor yoker-core uses for its own configclasses), i.e. Clevis
subcommand wiring survived the copy.
"""

from __future__ import annotations

import pytest
from clevis import get_factory

from yoker_cli.config import ChatConfig, LoopConfig, RunConfig


@pytest.mark.parametrize(
  ("cls", "cmd"),
  [(ChatConfig, "chat"), (RunConfig, "run"), (LoopConfig, "loop")],
)
def test_config_class_carries_command_metadata(cls: type, cmd: str) -> None:
  """Each exported config class carries its clevis cmd factory metadata."""
  factory = get_factory(cls)
  assert factory is not None, f"{cls.__name__} lost its @configclass metadata"
  assert factory.cmd == cmd, f"{cls.__name__} cmd metadata is {factory.cmd!r}, want {cmd!r}"


def test_chat_config_is_public_surface() -> None:
  """ChatConfig/RunConfig/LoopConfig import cleanly (public surface)."""
  import yoker_cli.config as m

  assert set(m.__all__) == {"ChatConfig", "RunConfig", "LoopConfig"}
  assert m.ChatConfig is ChatConfig
  assert m.RunConfig is RunConfig
  assert m.LoopConfig is LoopConfig
