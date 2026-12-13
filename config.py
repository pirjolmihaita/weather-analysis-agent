"""Application settings loaded from the environment (.env)."""
import os

from dotenv import load_dotenv

load_dotenv()

# LLM
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:4b")

# Default location, used when the user does not name a city
DEFAULT_CITY = os.getenv("DEFAULT_CITY", "Timisoara")
TIMEZONE = os.getenv("WEATHER_TIMEZONE", "Europe/Bucharest")

# Agent
MAX_AGENT_STEPS = int(os.getenv("MAX_AGENT_STEPS", "6"))

# MCP server: empty = start mcp_server.py locally (stdio);
# a URL = connect to an already running server, e.g. http://localhost:8000/mcp
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "")

# Email
SMTP_HOST = os.getenv("SMTP_HOST")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
EMAIL_SENDER = os.getenv("EMAIL_SENDER")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
EMAIL_RECEIVER = os.getenv("EMAIL_RECEIVER")
