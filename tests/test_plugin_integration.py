"""Integration tests for plugin system with skill commands.

Uses the synthetic fixture plugin (yoker_plugin_synthetic — core's
tests/fixtures/plugins/synthetic, linked DEV-ONLY) instead of the
yoker-plugin-demo reference skeleton: fixtures test machinery, the demo
teaches plugin authors, and the two must not couple (DEC-22/23 ruling —
the demo's `yoker[cli]` runtime dep also created a dev-resolution loop).
"""

from unittest.mock import AsyncMock, Mock, patch

import pytest
from yoker.config import Config, PluginsConfig
from yoker.core import Agent

from yoker_cli.ui.commands import create_default_registry
from yoker_cli.ui.commands.tools import create_command as create_tools_command


@pytest.fixture
def synthetic_plugin_config():
  """Create configuration for synthetic-fixture plugin testing."""
  return Config(
    plugins=PluginsConfig(
      enabled=True,
      trusted={"yoker_plugin_synthetic": True},
    )
  )


@pytest.fixture
def agent_with_synthetic_plugin(synthetic_plugin_config):
  """Create agent with the synthetic fixture plugin loaded."""
  return Agent(config=synthetic_plugin_config, plugins=["yoker_plugin_synthetic"])


class TestPluginSkillCommands:
  """Test that plugin skills are invoked dynamically."""

  def test_plugin_skill_is_registered(self, agent_with_synthetic_plugin):
    """Plugin skill should be registered in skill registry."""
    assert agent_with_synthetic_plugin.skills is not None
    assert len(agent_with_synthetic_plugin.skills) == 1

    skills = agent_with_synthetic_plugin.skills.skills
    assert len(skills) == 1
    skill = skills[0]
    assert skill.name == "yoker_plugin_synthetic:synth_skill"
    assert skill.namespace == "yoker_plugin_synthetic"

  @pytest.mark.asyncio
  async def test_plugin_skill_dynamic_dispatch(self, agent_with_synthetic_plugin):
    """Plugin skill should be dispatchable dynamically (namespaced form)."""
    registry = create_default_registry()
    agent = agent_with_synthetic_plugin

    with (
      patch.object(agent, "inject_skill_context") as mock_inject,
      patch.object(agent, "process", new_callable=AsyncMock) as mock_process,
    ):
      result = await registry.dispatch(
        "/yoker_plugin_synthetic:synth_skill",
        agent,
        Mock(),
      )

    assert result is None
    mock_inject.assert_called_once_with("yoker_plugin_synthetic:synth_skill", "")
    mock_process.assert_awaited_once_with("Execute the skill as requested.")

  @pytest.mark.asyncio
  async def test_plugin_skill_bare_name_dispatch(self, agent_with_synthetic_plugin):
    """Plugin skill dispatch by BARE name resolves via SkillRegistry.resolve().

    The dispatcher must use the core resolver (bare `synth_skill` →
    `yoker_plugin_synthetic:synth_skill`), not a raw registry-key test —
    plugin skills register under namespaced keys only. This is the
    regression test for the /greeting → "Unknown command" bug (DEC-22
    wave, fixed 2026-12-27).
    """
    registry = create_default_registry()
    agent = agent_with_synthetic_plugin

    with (
      patch.object(agent, "inject_skill_context") as mock_inject,
      patch.object(agent, "process", new_callable=AsyncMock) as mock_process,
    ):
      result = await registry.dispatch(
        "/synth_skill",
        agent,
        Mock(),
      )

    assert result is None
    mock_inject.assert_called_once_with("yoker_plugin_synthetic:synth_skill", "")
    mock_process.assert_awaited_once_with("Execute the skill as requested.")

  @pytest.mark.asyncio
  async def test_plugin_skill_dynamic_dispatch_with_args(self, agent_with_synthetic_plugin):
    """Plugin skill dispatch forwards arguments."""
    registry = create_default_registry()
    agent = agent_with_synthetic_plugin

    with (
      patch.object(agent, "inject_skill_context") as mock_inject,
      patch.object(agent, "process", new_callable=AsyncMock) as mock_process,
    ):
      result = await registry.dispatch(
        "/yoker_plugin_synthetic:synth_skill hello world",
        agent,
        Mock(),
      )

    assert result is None
    mock_inject.assert_called_once_with("yoker_plugin_synthetic:synth_skill", "hello world")
    mock_process.assert_awaited_once_with("hello world")

  @pytest.mark.asyncio
  async def test_full_command_registry_flow(
    self, agent_with_synthetic_plugin, synthetic_plugin_config
  ):
    """Test the complete UI-layer command registry flow."""
    registry = create_default_registry()

    command_names = registry.names

    # Built-in commands
    assert "help" in command_names
    assert "skills" in command_names
    assert "think" in command_names
    assert "context" in command_names

    # Plugin skill is not registered as an explicit command; it is invoked
    # dynamically via the skill registry.
    assert "yoker_plugin_synthetic:synth_skill" not in command_names

    from yoker_cli.ui import BatchUIHandler

    ui = BatchUIHandler()

    # Test dispatch
    help_result = await registry.dispatch("/help", agent_with_synthetic_plugin, ui)
    assert help_result is not None

    skills_result = await registry.dispatch("/skills", agent_with_synthetic_plugin, ui)
    assert skills_result is not None
    assert "yoker_plugin_synthetic:synth_skill" in skills_result

    # Test dynamic skill invocation
    with (
      patch.object(agent_with_synthetic_plugin, "inject_skill_context") as mock_inject,
      patch.object(agent_with_synthetic_plugin, "process", new_callable=AsyncMock) as mock_process,
    ):
      result = await registry.dispatch(
        "/yoker_plugin_synthetic:synth_skill hello",
        agent_with_synthetic_plugin,
        ui,
      )

    assert result is None
    mock_inject.assert_called_once_with("yoker_plugin_synthetic:synth_skill", "hello")
    mock_process.assert_awaited_once_with("hello")

  @pytest.mark.asyncio
  async def test_plugin_tool_namespace_in_tools_command(self, agent_with_synthetic_plugin):
    """Plugin tools should show namespaced names in /tools command."""
    agent = agent_with_synthetic_plugin
    command = create_tools_command()

    # Dispatch command
    result = await command.handler("", agent, Mock())

    # Plugin tool should show namespaced name
    assert "yoker_plugin_synthetic:synth_tool" in result
    # Should NOT show un-namespaced version
    assert "✗ synth_tool " not in result  # Un-namespaced would be "✗ synth_tool "

  @pytest.mark.asyncio
  async def test_tools_command_case_insensitive_builtin_tools(self):
    """/tools marks built-in tools available even with uppercase names."""
    from yoker.agents import AgentDefinition
    from yoker.config import Config
    from yoker.core import Agent

    agent_def = AgentDefinition(
      simple_name="test",
      description="Test",
      tools=("Read", "List", "WRITE"),
      system_prompt="Test",
    )
    agent = Agent(config=Config(), agent_definition=agent_def)
    command = create_tools_command()

    result = await command.handler("", agent, Mock())

    # Tools are displayed with yoker: namespace prefix
    assert "✓ yoker:read" in result
    assert "✓ yoker:list" in result
    assert "✓ yoker:write" in result
