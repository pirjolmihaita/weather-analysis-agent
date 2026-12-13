"""Entry point.

Examples:
    python main.py
    python main.py cat este vremea azi
    python main.py --email          # what the daily scheduled task runs

Logs go to the console AND to logs/agent.log, so you can see what happened
when the agent ran unattended (e.g. from Task Scheduler at 7:00).
"""
import argparse
import logging
import os
import sys
from logging.handlers import RotatingFileHandler

import config
from agent import run_agent
from tools.email_tool import send_email

DEFAULT_QUESTION = "Genereaza raportul meteo pentru maine."
LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")

log = logging.getLogger("main")


def setup_logging():
    os.makedirs(LOG_DIR, exist_ok=True)
    file_handler = RotatingFileHandler(
        os.path.join(LOG_DIR, "agent.log"),
        maxBytes=1_000_000, backupCount=3, encoding="utf-8",  # max ~4 MB of logs
    )
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.StreamHandler(), file_handler],
    )
    # The HTTP libraries are very chatty at INFO level.
    for noisy in ("httpx", "httpx2", "mcp"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def main() -> int:
    setup_logging()

    parser = argparse.ArgumentParser(description="Weather AI agent")
    # nargs="*" collects all words, so quotes are optional:
    #   python main.py cat este vremea azi
    parser.add_argument("question", nargs="*")
    parser.add_argument("--email", action="store_true", help="send the answer by email")
    args = parser.parse_args()

    question = " ".join(args.question) or DEFAULT_QUESTION

    try:
        report = run_agent(question)
    except Exception as e:
        # Unattended runs must never fail silently: log it and tell the user.
        log.exception("agent failed")
        if args.email:
            send_email(
                subject=f"[EROARE] Raport meteo - {config.DEFAULT_CITY}",
                body=(
                    "Agentul meteo nu a putut genera raportul.\n\n"
                    f"Eroare: {type(e).__name__}: {e}\n\n"
                    "Verifica daca Ollama ruleaza si vezi logs/agent.log."
                ),
            )
        return 1

    log.info("answer: %s", report)
    print(report)

    if args.email:
        send_email(subject=f"Raport meteo - {config.DEFAULT_CITY}", body=report)
        log.info("email sent")

    return 0


if __name__ == "__main__":
    sys.exit(main())
