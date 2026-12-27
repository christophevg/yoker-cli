"""End-to-end test with the demo plugin through the chat command registry.

Relocated from yoker-core's ``tests/test_issue_fixes.py`` class
``TestEndToEndDemoPlugin`` (DEC-22: the registry lives in yoker-cli now).
"""

import asyncio
from unittest.mock import Mock

from yoker.agents import AgentDefinition
from yoker.config import Config
from yoker.core import Agent
from yoker.core.thinking import ThinkingMode

from yoker_cli.ui.commands.tools import create_command as create_tools_command


def test_tool_availability_command_output() -> None:
  """Tool availability should show correct markers."""
  agent_def = AgentDefinition(
    simple_name="test",
    description="Test",
    model=None,
    system_prompt="Test",
    tools=("yoker:read",),
  )

  core = Agent(config=Config(), thinking_mode=ThinkingMode.ON, agent_definition=agent_def)

  # Create tools command
  cmd = create_tools_command()
  output = asyncio.run(cmd.handler("", core, Mock()))

  # Check output format
  lines = output.split("\n")

  # Built-in section should show read available
  built_in_section = False
  for line in lines:
    if "Built-in:" in line:
      built_in_section = True
    elif built_in_section and "read" in line:
      # read should be marked as available
      assert "✓ read" in line or "read" in line
      break

  # Agent section should show allowed tools
  assert "Agent: test" in output
  assert "yoker:read" in output
