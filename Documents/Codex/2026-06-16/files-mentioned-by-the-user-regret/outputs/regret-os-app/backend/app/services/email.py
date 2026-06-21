from __future__ import annotations

import smtplib
from email.message import EmailMessage

from app.core.config import settings


def smtp_configured() -> bool:
    return bool(settings.smtp_host and settings.smtp_username and settings.smtp_password)


def send_password_reset_email(to_email: str, reset_url: str) -> bool:
    if not smtp_configured():
        return False

    message = EmailMessage()
    message["Subject"] = "Reset your Regret OS password"
    message["From"] = settings.smtp_from_email
    message["To"] = to_email
    message.set_content(
        "Use this link to reset your Regret OS password:\n\n"
        f"{reset_url}\n\n"
        "If you did not request this, ignore this email."
    )

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
        server.starttls()
        server.login(settings.smtp_username, settings.smtp_password)
        server.send_message(message)
    return True
