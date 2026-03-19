"""E-Mail-Service fuer die IBE-Lernplattform.

Stellt SMTP-Versand und IMAP-Abruf bereit.
Konfiguration ueber Umgebungsvariablen.
"""

from __future__ import annotations

import email as email_stdlib
import imaplib
import logging
import smtplib
import ssl
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr, formatdate, parseaddr
from pathlib import Path
from typing import Any

import os

from jinja2 import Environment, FileSystemLoader

logger = logging.getLogger("email_service")

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"


class EmailService:
    """Singleton-E-Mail-Service fuer SMTP-Versand und IMAP-Abruf."""

    _instance: EmailService | None = None

    # -- Singleton --------------------------------------------------------

    def __new__(cls) -> EmailService:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialised = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialised:
            return
        self._initialised = True

        # SMTP
        self.smtp_host: str = os.environ.get("SMTP_HOST", "localhost")
        self.smtp_port: int = int(os.environ.get("SMTP_PORT", "587"))
        self.smtp_user: str = os.environ.get("SMTP_USER", "")
        self.smtp_pass: str = os.environ.get("SMTP_PASS", "")
        self.smtp_from: str = os.environ.get("SMTP_FROM", "schulung@ibe-innovativ.info")
        self.smtp_tls: bool = os.environ.get("SMTP_TLS", "true").lower() == "true"

        # IMAP
        self.imap_host: str = os.environ.get("IMAP_HOST", "localhost")
        self.imap_port: int = int(os.environ.get("IMAP_PORT", "993"))
        self.imap_user: str = os.environ.get("IMAP_USER", "")
        self.imap_pass: str = os.environ.get("IMAP_PASS", "")
        self.imap_ssl: bool = os.environ.get("IMAP_SSL", "true").lower() == "true"

        # Jinja2 fuer E-Mail-Templates
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(TEMPLATES_DIR / "email")),
            autoescape=True,
        )

        logger.info(
            "EmailService initialisiert – SMTP=%s:%s, IMAP=%s:%s",
            self.smtp_host,
            self.smtp_port,
            self.imap_host,
            self.imap_port,
        )

    # -- SMTP -------------------------------------------------------------

    def _get_smtp_connection(self) -> smtplib.SMTP | smtplib.SMTP_SSL:
        """Erstellt und authentifiziert eine SMTP-Verbindung."""
        if self.smtp_tls:
            server = smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=15)
            server.ehlo()
            server.starttls(context=ssl.create_default_context())
            server.ehlo()
        else:
            server = smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=15)

        if self.smtp_user and self.smtp_pass:
            server.login(self.smtp_user, self.smtp_pass)

        return server

    def send_email(
        self,
        to: str | list[str],
        subject: str,
        body_html: str,
        body_text: str | None = None,
        attachments: list[tuple[str, bytes]] | None = None,
    ) -> bool:
        """Sendet eine E-Mail via SMTP.

        Args:
            to: Empfaenger-Adresse(n).
            subject: Betreff.
            body_html: HTML-Inhalt.
            body_text: Optionaler Klartext-Inhalt.
            attachments: Liste von (dateiname, bytes)-Tupeln.

        Returns:
            True bei Erfolg, False bei Fehler.
        """
        recipients = [to] if isinstance(to, str) else list(to)

        msg = MIMEMultipart("mixed")
        msg["From"] = formataddr(("I.B.E. Innovative Bauelemente", self.smtp_from))
        msg["To"] = ", ".join(recipients)
        msg["Subject"] = subject
        msg["Date"] = formatdate(localtime=True)

        # Text-Alternativen
        alt_part = MIMEMultipart("alternative")
        if body_text:
            alt_part.attach(MIMEText(body_text, "plain", "utf-8"))
        alt_part.attach(MIMEText(body_html, "html", "utf-8"))
        msg.attach(alt_part)

        # Anhaenge
        if attachments:
            for filename, data in attachments:
                part = MIMEApplication(data, Name=filename)
                part["Content-Disposition"] = f'attachment; filename="{filename}"'
                msg.attach(part)

        try:
            server = self._get_smtp_connection()
            server.sendmail(self.smtp_from, recipients, msg.as_string())
            server.quit()
            logger.info("E-Mail gesendet an %s – Betreff: %s", recipients, subject)
            return True
        except Exception as exc:
            logger.error("Fehler beim E-Mail-Versand an %s: %s", recipients, exc)
            return False

    def send_template_email(
        self,
        to: str | list[str],
        subject: str,
        template_name: str,
        context: dict[str, Any] | None = None,
    ) -> bool:
        """Rendert ein Jinja2-Template und sendet die E-Mail.

        Args:
            to: Empfaenger.
            subject: Betreff.
            template_name: Name des Templates (z.B. "welcome.html").
            context: Template-Variablen.

        Returns:
            True bei Erfolg.
        """
        ctx = context or {}
        ctx.setdefault("firma_name", "I.B.E. Innovative Bauelemente")
        ctx.setdefault("firma_email", "info@ibe-innovativ.de")
        ctx.setdefault("subject", subject)

        try:
            template = self.jinja_env.get_template(template_name)
            body_html = template.render(**ctx)
        except Exception as exc:
            logger.error("Fehler beim Rendern des Templates '%s': %s", template_name, exc)
            return False

        return self.send_email(to=to, subject=subject, body_html=body_html)

    # -- IMAP -------------------------------------------------------------

    def _get_imap_connection(self) -> imaplib.IMAP4 | imaplib.IMAP4_SSL:
        """Erstellt und authentifiziert eine IMAP-Verbindung."""
        if self.imap_ssl:
            conn = imaplib.IMAP4_SSL(self.imap_host, self.imap_port)
        else:
            conn = imaplib.IMAP4(self.imap_host, self.imap_port)

        if self.imap_user and self.imap_pass:
            conn.login(self.imap_user, self.imap_pass)

        return conn

    def fetch_emails(
        self,
        folder: str = "INBOX",
        limit: int = 10,
        unread_only: bool = True,
    ) -> list[dict[str, Any]]:
        """Holt E-Mails via IMAP.

        Args:
            folder: IMAP-Ordner.
            limit: Maximale Anzahl.
            unread_only: Nur ungelesene.

        Returns:
            Liste von E-Mail-Dicts mit from, to, subject, date, body.
        """
        results: list[dict[str, Any]] = []

        try:
            conn = self._get_imap_connection()
            conn.select(folder, readonly=True)

            search_criteria = "(UNSEEN)" if unread_only else "ALL"
            status, data = conn.search(None, search_criteria)
            if status != "OK":
                logger.warning("IMAP-Suche fehlgeschlagen: %s", status)
                conn.logout()
                return results

            msg_ids = data[0].split()
            if not msg_ids:
                conn.logout()
                return results

            # Neueste zuerst, begrenzt auf limit
            for msg_id in reversed(msg_ids[-limit:]):
                status, msg_data = conn.fetch(msg_id, "(RFC822)")
                if status != "OK" or not msg_data or not msg_data[0]:
                    continue

                raw = msg_data[0][1]
                parsed = email_stdlib.message_from_bytes(raw)

                # Body extrahieren
                body = ""
                if parsed.is_multipart():
                    for part in parsed.walk():
                        ctype = part.get_content_type()
                        if ctype == "text/plain":
                            payload = part.get_payload(decode=True)
                            if payload:
                                body = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
                                break
                else:
                    payload = parsed.get_payload(decode=True)
                    if payload:
                        body = payload.decode(parsed.get_content_charset() or "utf-8", errors="replace")

                results.append(
                    {
                        "from": parseaddr(parsed.get("From", ""))[1],
                        "from_name": parseaddr(parsed.get("From", ""))[0],
                        "to": parseaddr(parsed.get("To", ""))[1],
                        "subject": parsed.get("Subject", ""),
                        "date": parsed.get("Date", ""),
                        "body": body[:2000],
                    }
                )

            conn.logout()
            logger.info("IMAP: %d E-Mails abgerufen aus %s", len(results), folder)
        except Exception as exc:
            logger.error("Fehler beim IMAP-Abruf: %s", exc)

        return results

    # -- Verbindungstest --------------------------------------------------

    def test_connection(self) -> dict[str, Any]:
        """Testet SMTP- und IMAP-Verbindung.

        Returns:
            Dict mit smtp_ok, imap_ok und ggf. Fehlermeldungen.
        """
        result: dict[str, Any] = {"smtp_ok": False, "imap_ok": False}

        # SMTP
        try:
            server = self._get_smtp_connection()
            server.quit()
            result["smtp_ok"] = True
            logger.info("SMTP-Verbindungstest erfolgreich.")
        except Exception as exc:
            result["smtp_error"] = str(exc)
            logger.error("SMTP-Verbindungstest fehlgeschlagen: %s", exc)

        # IMAP
        try:
            conn = self._get_imap_connection()
            conn.logout()
            result["imap_ok"] = True
            logger.info("IMAP-Verbindungstest erfolgreich.")
        except Exception as exc:
            result["imap_error"] = str(exc)
            logger.error("IMAP-Verbindungstest fehlgeschlagen: %s", exc)

        return result
