"""Email notification tool."""
import smtplib
from email.message import EmailMessage

import config


def send_email(subject: str, body: str) -> dict:
    """Send an email containing the weather report."""
    missing = [
        name
        for name in ("SMTP_HOST", "EMAIL_SENDER", "EMAIL_PASSWORD", "EMAIL_RECEIVER")
        if not getattr(config, name)
    ]
    if missing:
        raise RuntimeError(f"Lipsesc din .env: {', '.join(missing)}")

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = config.EMAIL_SENDER
    message["To"] = config.EMAIL_RECEIVER
    message.set_content(body)

    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=30) as server:
        server.starttls()
        server.login(config.EMAIL_SENDER, config.EMAIL_PASSWORD)
        server.send_message(message)

    return {"status": "success"}
