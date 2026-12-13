# One image for the whole app. docker-compose.yml starts it twice with
# different commands:
#   mcp-server -> python mcp_server.py    (long-running HTTP server)
#   agent      -> python main.py --email  (runs once and exits)
#
# Standalone:  docker build -t weather-agent .
#              docker run --rm -p 8000:8000 weather-agent      (MCP server)

# 1. Start from an official image that already has Python 3.12 ("slim" = small).
FROM python:3.12-slim

# 2. Folder inside the container where our code lives.
WORKDIR /app

# 3. Install dependencies FIRST, in their own layer.
#    Docker caches each step: if requirements.txt did not change,
#    rebuilding after a code change skips this slow step.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 4. Copy the code (.dockerignore keeps out .env, .venv, logs, tests...).
COPY *.py ./
COPY tools/ ./tools/

# 5. Defaults; docker-compose.yml / the cloud host can override them.
#    Secrets (SMTP password) are NOT here: they come from .env at runtime.
ENV MCP_TRANSPORT=http \
    PORT=8000 \
    PYTHONUNBUFFERED=1

# 6. Documentation: the MCP server listens on this port.
EXPOSE 8000

# 7. Default command: the MCP server.
CMD ["python", "mcp_server.py"]
