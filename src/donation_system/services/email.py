"""SMTP email delivery for reports and notifications."""

import os
import re
import smtplib
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def smtp_config():
    return {
        "host": os.environ.get("SMTP_HOST", ""),
        "port": int(os.environ.get("SMTP_PORT", "587")),
        "user": os.environ.get("SMTP_USER", ""),
        "password": os.environ.get("SMTP_PASSWORD", ""),
        "from_addr": os.environ.get("SMTP_FROM", ""),
        "use_tls": os.environ.get("SMTP_USE_TLS", "true").lower() in ("1", "true", "yes"),
    }


def is_configured():
    cfg = smtp_config()
    return bool(cfg["host"] and cfg["from_addr"])


def validate_email(email):
    return bool(EMAIL_PATTERN.match(email.strip()))


def send_email(to_addrs, subject, body, attachments=None, cc_addrs=None):
    cfg = smtp_config()
    if not cfg["host"] or not cfg["from_addr"]:
        raise RuntimeError("SMTP is not configured (SMTP_HOST, SMTP_FROM required)")

    if isinstance(to_addrs, str):
        to_addrs = [a.strip() for a in to_addrs.split(",") if a.strip()]
    if cc_addrs and isinstance(cc_addrs, str):
        cc_addrs = [a.strip() for a in cc_addrs.split(",") if a.strip()]
    cc_addrs = cc_addrs or []

    msg = MIMEMultipart()
    msg["From"] = cfg["from_addr"]
    msg["To"] = ", ".join(to_addrs)
    if cc_addrs:
        msg["Cc"] = ", ".join(cc_addrs)
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    for attachment in attachments or []:
        part = MIMEApplication(attachment["data"], Name=attachment["filename"])
        part["Content-Disposition"] = f'attachment; filename="{attachment["filename"]}"'
        msg.attach(part)

    all_recipients = list(to_addrs) + list(cc_addrs)

    with smtplib.SMTP(cfg["host"], cfg["port"]) as server:
        if cfg["use_tls"]:
            server.starttls()
        if cfg["user"] and cfg["password"]:
            server.login(cfg["user"], cfg["password"])
        server.sendmail(cfg["from_addr"], all_recipients, msg.as_string())

    return True


def env_report_recipients():
    raw = os.environ.get("REPORT_EMAIL_TO", "")
    return [a.strip() for a in raw.split(",") if a.strip()]


def get_report_mailing_list(session):
    """Return (admin_to, cc_list) for report delivery."""
    from donation_system.models import ReportEmail

    entries = (
        session.query(ReportEmail)
        .order_by(ReportEmail.is_admin.desc(), ReportEmail.email)
        .all()
    )
    if entries:
        admin = next((e.email for e in entries if e.is_admin), None)
        cc = [e.email for e in entries if not e.is_admin]
        if admin:
            return admin, cc
        return entries[0].email, [e.email for e in entries[1:]]

    env_list = env_report_recipients()
    if env_list:
        return env_list[0], env_list[1:]
    return None, []


def send_report_email(session, subject, body, attachments):
    if not is_configured():
        raise RuntimeError("SMTP is not configured")

    to_addr, cc_addrs = get_report_mailing_list(session)
    if not to_addr:
        raise RuntimeError("No report email recipients configured")

    send_email([to_addr], subject, body, attachments=attachments, cc_addrs=cc_addrs)
    return to_addr, cc_addrs
