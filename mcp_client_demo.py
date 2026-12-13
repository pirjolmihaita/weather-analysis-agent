"""Minimal MCP client - no LLM, just the protocol.

It does the 3 things every MCP client does:
  1. start/connect to the server
  2. list the tools  (the client did NOT know them in advance!)
  3. call a tool

Run:  python mcp_client_demo.py
"""
import asyncio
import json
import os
import sys

from mcp import Client, StdioServerParameters

SERVER = StdioServerParameters(
    command=sys.executable,  # the same python from .venv
    args=[os.path.join(os.path.dirname(os.path.abspath(__file__)), "mcp_server.py")],
)


async def main():
    # 1. Connect: this starts mcp_server.py as a subprocess.
    async with Client(SERVER) as client:
        print(f"Connected to server: {client.server_info.name}\n")

        # 2. Discover tools.
        tools = (await client.list_tools()).tools
        print("Tools offered by the server:")
        for tool in tools:
            print(f"  - {tool.name}: {tool.description.splitlines()[0]}")
            print(f"    input schema: {json.dumps(tool.input_schema['properties'], ensure_ascii=False)}")

        # 3. Call one tool.
        print("\nCalling get_current_weather(city='Timisoara') ...")
        result = await client.call_tool("get_current_weather", {"city": "Timisoara"})
        print(f"isError: {result.is_error}")
        for block in result.content:
            print(block.text)


if __name__ == "__main__":
    asyncio.run(main())
