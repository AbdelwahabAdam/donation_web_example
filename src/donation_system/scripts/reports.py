"""Generate scheduled reports, save PDFs, and optionally email them."""

import argparse
import os
import sys

from donation_system.services.env import load_env

load_env()

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from donation_system.services.email import is_configured, send_report_email
from donation_system.services.export import report_to_pdf, save_report_pdf
from donation_system.services.reports import daily_report, monthly_report, weekly_report


def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate donation system reports")
    parser.add_argument(
        "report_type",
        choices=["daily", "weekly", "monthly", "all"],
    )
    parser.add_argument(
        "--database-url",
        default=os.environ.get(
            "DATABASE_URL", "sqlite:////opt/donation-system/data/donations.db"
        ),
    )
    parser.add_argument(
        "--output-dir",
        default=os.environ.get("REPORT_DIR", "/opt/donation-system/reports"),
    )
    parser.add_argument(
        "--email",
        action="store_true",
        help="Email generated reports to REPORT_EMAIL_TO recipients",
    )
    args = parser.parse_args(argv)

    engine = create_engine(args.database_url)
    Session = sessionmaker(bind=engine)
    session = Session()

    types = ["daily", "weekly", "monthly"] if args.report_type == "all" else [args.report_type]

    for report_type in types:
        if report_type == "daily":
            data = daily_report(session)
        elif report_type == "weekly":
            data = weekly_report(session)
        else:
            data = monthly_report(session)

        path = save_report_pdf(data, report_type, args.output_dir)
        print(f"Generated {report_type} report: {path}")

        if args.email:
            _email_report(session, data, report_type, path)

    session.close()
    return 0


def _email_report(session, report_data, report_type, pdf_path):
    if not is_configured():
        print("SMTP not configured; skipping email.", file=sys.stderr)
        return

    with open(pdf_path, "rb") as f:
        pdf_bytes = f.read()

    subject = f"Donation System - {report_data['title']}"
    body = (
        f"Attached is the {report_type} donation report.\n\n"
        f"Total donations: {report_data['stats']['count']}\n"
        f"Total amount: {report_data['stats']['total']:.2f}\n"
    )
    try:
        to_addr, cc_addrs = send_report_email(
            session,
            subject,
            body,
            attachments=[{"filename": os.path.basename(pdf_path), "data": pdf_bytes}],
        )
        cc_msg = f", CC: {', '.join(cc_addrs)}" if cc_addrs else ""
        print(f"Emailed {report_type} report to {to_addr}{cc_msg}")
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
