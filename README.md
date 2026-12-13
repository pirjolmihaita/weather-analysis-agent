# Weather AI Agent

Local weather agent (Python 3.12) built without frameworks. A local Ollama
model (`qwen3:4b`) decides which tool to call and with which arguments; the
tools fetch data from Open-Meteo and compute risks deterministically.

## How it works

```text
user question
   -> agent.py connects to mcp_server.py (MCP over stdio) and lists its tools
   -> agent loop: LLM picks a tool + arguments
   -> agent forwards the call to the MCP server
   -> tool runs (tools/weather.py), risks computed in Python (tools/risk_analysis.py)
   -> result (or error) goes back to the LLM
   -> repeat until the LLM answers without calling a tool
```

The same MCP server can be used by other clients, e.g. Claude Code:

```powershell
claude mcp add weather -- C:\Users\pirjo\AI-agent\.venv\Scripts\python.exe C:\Users\pirjo\AI-agent\mcp_server.py
```

Tools available to the model:

| Tool | Use |
|------|-----|
| `get_weather_forecast(city, days)` | daily forecast with risks: frost, black ice, heavy precipitation, strong wind |
| `get_current_weather(city)` | weather right now |

## Layout

```text
AI-agent/
├── main.py              # CLI entry point
├── agent.py             # agent loop, MCP client
├── mcp_server.py        # MCP server exposing the weather tools
├── run_daily.bat        # started by Windows Task Scheduler (daily report by email)
├── Dockerfile           # one image for agent + MCP server
├── docker-compose.yml   # ollama + mcp-server + agent
├── llm.py               # Ollama client
├── config.py            # settings from .env
├── prompts.py           # system prompt (includes today's date)
├── tools/
│   ├── weather.py       # Open-Meteo tools (geocoding + forecast + current)
│   ├── risk_analysis.py # deterministic risk rules
│   └── email_tool.py    # SMTP email
└── tests/               # unit tests (no network, no LLM)
```

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
ollama pull qwen3:4b
```

## Run

```powershell
python main.py                                        # tomorrow's report for DEFAULT_CITY
python main.py "Pot merge maine cu masina la Cluj?"   # any question
python main.py --email                                # also send the answer by email
python -m unittest -v                                 # tests
```

Logs are written to `logs/agent.log`. If a run with `--email` fails, an
`[EROARE]` email is sent instead of the report.

## Docker

The whole system runs as 3 containers (`docker-compose.yml`):
`ollama` (the model), `mcp-server` (the tools, HTTP on port 8000) and
`agent` (runs once and exits). One image (`Dockerfile`) is used for both
`agent` and `mcp-server`.

```powershell
docker compose up -d --build                       # start ollama + mcp-server (first time downloads the model)
docker compose run --rm agent python main.py <q>   # ask something, no email
docker compose run --rm agent                      # daily report, with email
docker compose down                                # stop (the model stays in the volume)
```

Secrets come from `.env` at runtime and are never copied into the image.

Without Docker, the agent starts `mcp_server.py` itself (stdio). With
`MCP_SERVER_URL=http://localhost:8000/mcp` it connects to a running server instead.

## Daily schedule (Windows)

```powershell
schtasks /create /tn "WeatherAgent" /tr "C:\Users\pirjo\AI-agent\run_daily.bat" /sc daily /st 07:00
```

On a laptop, in the task's properties: enable "Run task as soon as possible
after a scheduled start is missed" and disable "Start the task only if the
computer is on AC power".
