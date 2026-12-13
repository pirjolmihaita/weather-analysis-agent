"""MCP server that exposes the weather tools.

What MCP is, in one sentence: a standard way for ANY AI app (your agent,
Claude Code, Claude Desktop, ...) to discover and call tools that live in
a separate program - this one.

How it works here:
- The client starts this file as a subprocess.
- They talk JSON-RPC over stdin/stdout ("stdio" transport).
- The client asks "what tools do you have?" (tools/list) and then
  "call get_weather_forecast with these arguments" (tools/call).

IMPORTANT: never print() in a stdio server - stdout is the protocol channel.

Run standalone (it will just wait for a client):  python mcp_server.py
"""
import os
import sys

# Make "import tools..." work even when a client starts us from another folder.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mcp.server.mcpserver import MCPServer  # noqa: E402

from tools.weather import get_current_weather, get_weather_forecast  # noqa: E402

mcp = MCPServer(
    name="weather",
    instructions="Weather forecasts and current weather for any place, with road risks.",
)

# Same functions the agent already uses. MCPServer reads the type hints and
# docstring to build the tool schema - exactly like Ollama did.
mcp.tool()(get_weather_forecast)
mcp.tool()(get_current_weather)


if __name__ == "__main__":
    mcp.run()  # default transport: stdio
