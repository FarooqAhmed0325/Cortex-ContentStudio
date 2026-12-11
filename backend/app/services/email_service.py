"""Email sending behind a small interface.

Two providers exist:
  * SmtpEmailProvider      - really sends mail through the SMTP server configured in .env
  * DisabledEmailProvider  - used when SMTP is not configured. It sends NOTHING and says so,
                             so the app never pretends an email went out.

Adding another provider (SendGrid, SES, ...) means writing one more subclass of EmailProvider."""

import logging
import smtplib
import ssl
from abc import ABC, abstractmethod
from dataclasses import dataclass
from email.message import EmailMessage

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class EmailResult:
    sent: bool
    error: str | None = None


class EmailProvider(ABC):
    @abstractmethod
    def send(self, *, to: str, subject: str, text_body: str) -> EmailResult:
        """Return EmailResult. Must never raise for delivery problems."""


class DisabledEmailProvider(EmailProvider):
    def send(self, *, to: str, subject: str, text_body: str) -> EmailResult:
        logger.warning("Email is not configured (SMTP_HOST is empty); nothing was sent to %s", to)
        return EmailResult(sent=False, error="Email is not configured on this server (SMTP_HOST is empty).")


class SmtpEmailProvider(EmailProvider):
    def __init__(self, settings: Settings):
        self.settings = settings

    def send(self, *, to: str, subject: str, text_body: str) -> EmailResult:
        cfg = self.settings
        message = EmailMessage()
        message["From"] = cfg.smtp_from or cfg.smtp_username
        message["To"] = to
        message["Subject"] = subject
        message.set_content(text_body)
        try:
            with smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=15) as server:
                if cfg.smtp_use_tls:
                    server.starttls(context=ssl.create_default_context())
                if cfg.smtp_username:
                    server.login(cfg.smtp_username, cfg.smtp_password)
                server.send_message(message)
        except (smtplib.SMTPException, OSError) as exc:
            logger.error("Sending email to %s failed: %s", to, exc.__class__.__name__)
            return EmailResult(sent=False, error=f"The email could not be sent ({exc.__class__.__name__}).")
        return EmailResult(sent=True)


def get_email_provider() -> EmailProvider:
    """FastAPI dependency. Tests override it with a capturing fake."""
    settings = get_settings()
    if settings.smtp_host.strip():
        return SmtpEmailProvider(settings)
    return DisabledEmailProvider()
