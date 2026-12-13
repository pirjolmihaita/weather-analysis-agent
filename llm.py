"""Local LLM client for Ollama."""
from ollama import Client

import config

_client = Client(host=config.OLLAMA_HOST)


def call_llm(messages, tools=None):
    response = _client.chat(
        model=config.OLLAMA_MODEL,
        messages=messages,
        tools=tools,
        think=False,
        keep_alive="30m",
    )
    return response.message
