"""Entry point.

Examples:
    python main.py
    python main.py "Pot merge maine cu masina la Cluj?"
    python main.py --email
"""
import argparse

import config
from agent import run_agent
from tools.email_tool import send_email

DEFAULT_QUESTION = "Genereaza raportul meteo pentru maine."


def main():
    parser = argparse.ArgumentParser(description="Weather AI agent")
    # nargs="*" collects all words, so quotes are optional:
    #   python main.py cat este vremea azi
    parser.add_argument("question", nargs="*")
    parser.add_argument("--email", action="store_true", help="send the answer by email")
    args = parser.parse_args()

    question = " ".join(args.question) or DEFAULT_QUESTION
    report = run_agent(question)
    print(report)

    if args.email:
        send_email(subject=f"Raport meteo - {config.DEFAULT_CITY}", body=report)
        print("Email trimis.")


if __name__ == "__main__":
    main()
