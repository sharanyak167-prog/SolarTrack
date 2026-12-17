"""Email delivery helper for password reset links."""
from email.message import EmailMessage
import logging
import os
import smtplib

from . import config

logger = logging.getLogger("solartrack.mailer")


def send_password_reset_email(to_email: str, username: str, reset_url: str) -> bool:
    """Send a password reset email via SMTP, or log the link in local/dev mode."""
    smtp = config.smtp_settings()
    if not smtp["host"] or not smtp["user"] or not smtp["password"] or os.getenv("PYTEST_CURRENT_TEST"):
        logger.warning(
            "SMTP not configured (or running in test mode). Password reset link for %s (%s): %s",
            username,
            to_email,
            reset_url,
        )
        print(f"[SolarTrack Email Fallback] Reset link for {username} ({to_email}): {reset_url}")
        return False

    msg = EmailMessage()
    msg["Subject"] = "SolarTrack — Password Reset Request"
    msg["From"] = smtp["from_addr"] or smtp["user"]
    msg["To"] = to_email
    msg.set_content(
        f"Hello {username},\n\n"
        "A password reset was requested for your SolarTrack account.\n"
        "Open the link below to set a new password (valid for 15 minutes):\n\n"
        f"{reset_url}\n\n"
        "If you did not request this, you can safely ignore this email.\n"
    )

    if smtp["port"] == 465:
        with smtplib.SMTP_SSL(smtp["host"], smtp["port"], timeout=15) as server:
            server.login(smtp["user"], smtp["password"])
            server.send_message(msg)
    else:
        with smtplib.SMTP(smtp["host"], smtp["port"], timeout=15) as server:
            server.starttls()
            server.login(smtp["user"], smtp["password"])
            server.send_message(msg)
    return True
