"""The agent: an LLM (Ollama) + tools discovered from an MCP server.

Before MCP:  agent.py imported the tool functions directly.
With MCP:    agent.py knows NOTHING about weather. It connects to a server,
             asks which tools exist, shows them to the LLM, and forwards
             the LLM's tool calls to the server.
"""
import asyncio
import json
import logging
import os
import sys

from mcp import Client, StdioServerParameters

import config
from llm import call_llm
from prompts import build_system_prompt

log = logging.getLogger("agent")

# Which MCP server to use:
# - MCP_SERVER_URL set -> connect over HTTP to a running server (Docker / cloud)
# - otherwise          -> start mcp_server.py ourselves as a subprocess (stdio)
SERVER = config.MCP_SERVER_URL or StdioServerParameters(
    command=sys.executable,
    args=[os.path.join(os.path.dirname(os.path.abspath(__file__)), "mcp_server.py")],
)


def to_ollama_tool(tool) -> dict:
    """Convert an MCP tool description into the format Ollama expects.
    Both use JSON Schema for parameters, so it is mostly renaming fields."""
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description or "",
            "parameters": tool.input_schema,
        },
    }


async def execute_tool(client: Client, name: str, arguments: dict) -> dict:
    """Forward one tool call to the MCP server.
    Errors are returned to the model, never raised, so the agent can recover."""
    try:
        result = await client.call_tool(name, arguments)
    except Exception as e:  # server crashed, connection lost, ...
        return {"error": f"{type(e).__name__}: {e}"}

    text = "\n".join(block.text for block in result.content if block.type == "text")
    if result.is_error:
        # Unknown tool, invalid arguments, ToolError("city not found"), ...
        return {"error": text}
    return {"result": text}


async def run_agent_async(user_input: str, server=SERVER) -> str:
    log.info("question: %s", user_input)
    async with Client(server) as client:
        # 1. Discover tools from the server (the agent did not know them).
        mcp_tools = (await client.list_tools()).tools
        tools = [to_ollama_tool(t) for t in mcp_tools]
        log.info("[mcp] server: %s", server if isinstance(server, str) else "local (stdio)")
        log.info("[mcp] tools from server: %s", [t.name for t in mcp_tools])

        messages = [
            {"role": "system", "content": build_system_prompt()},
            {"role": "user", "content": user_input},
        ]

        # 2. The same agent loop as before.
        for _ in range(config.MAX_AGENT_STEPS):
            # call_llm is blocking; run it in a thread so the MCP connection stays alive.
            response = await asyncio.to_thread(call_llm, messages=messages, tools=tools)
            messages.append(response)

            if not response.tool_calls:
                # qwen3 ignores think=False after a tool call and leaks its
                # reasoning, ending it with "</think>". Keep only the final answer.
                return response.content.split("</think>")[-1].strip()

            for tool_call in response.tool_calls:
                name = tool_call.function.name
                arguments = tool_call.function.arguments or {}

                log.info("[tool] %s(%s)", name, arguments)

                # 3. The tool runs on the MCP server, not here.
                result = await execute_tool(client, name, arguments)

                if "error" in result:
                    log.warning("[tool] error: %s", result["error"])

                messages.append({
                    "role": "tool",
                    "tool_name": name,
                    "content": json.dumps(result, ensure_ascii=False),
                })

        raise RuntimeError("Maximum agent iterations reached.")


def run_agent(user_input: str) -> str:
    """Sync wrapper so main.py does not need to know about asyncio."""
    return asyncio.run(run_agent_async(user_input))
