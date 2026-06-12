"""Seed the database with sample donation data."""

import argparse
import os
import random
import sys
from calendar import monthrange
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import create_engine, delete
from sqlalchemy.orm import sessionmaker

from donation_system.models import Donation, User
from donation_system.services.donors import (
    PAYMENT_METHODS,
    SAMPLE_DONOR_PROFILES,
    get_or_create_donor,
    sync_all_donor_stats,
)
from donation_system.services.passwords import hash_password
from donation_system.services.schema import ensure_donor_schema

DONOR_NAMES = list(SAMPLE_DONOR_PROFILES.keys())

NOTES = [
    "",
    "",
    "Monthly contribution",
    "Zakat donation",
    "Ramadan campaign",
    "General fund",
    "Anonymous preference",
    "Repeat donor",
    "In memory of family member",
    "Corporate matching",
]


def main(argv=None):
    parser = argparse.ArgumentParser(description="Seed donation sample data")
    parser.add_argument(
        "--database-url",
        default=os.environ.get("DATABASE_URL", "sqlite:///./data/donations.db"),
    )
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--month", type=int, default=6, help="Single month to seed (default: 6)")
    parser.add_argument(
        "--months",
        type=int,
        nargs="+",
        metavar="MONTH",
        help="Seed multiple months (e.g. --months 6 7)",
    )
    parser.add_argument("--min-per-day", type=int, default=5)
    parser.add_argument("--max-per-day", type=int, default=15)
    parser.add_argument(
        "--clear",
        action="store_true",
        help="Remove existing donations before seeding",
    )
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    parser.add_argument(
        "--reports",
        action="store_true",
        help="Generate daily, weekly, and monthly PDF reports for the seeded month",
    )
    parser.add_argument(
        "--report-dir",
        default=os.environ.get("REPORT_DIR", "./reports"),
    )
    args = parser.parse_args(argv)

    months = args.months if args.months else [args.month]

    engine = create_engine(args.database_url)
    ensure_donor_schema(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    if args.clear:
        deleted = session.execute(delete(Donation)).rowcount
        session.commit()
        print(f"Cleared {deleted} existing donations.")

    users = _ensure_users(session)
    donors = [get_or_create_donor(session, name) for name in DONOR_NAMES]
    session.commit()
    grand_total = 0

    for month in months:
        month_args = argparse.Namespace(**{**vars(args), "month": month})
        grand_total += _seed_month(session, month_args, users=users, donors=donors)

    sync_all_donor_stats(session)
    session.commit()

    session.close()
    print(f"Seeded {grand_total} donations across {len(months)} month(s).")
    return 0


def _seed_month(session, args, users, donors):
    random.seed(args.seed + args.month)

    creator_ids = [u.id for u in users]

    days_in_month = monthrange(args.year, args.month)[1]
    total = 0

    for day in range(1, days_in_month + 1):
        donation_date = date(args.year, args.month, day)
        count = random.randint(args.min_per_day, args.max_per_day)

        for _ in range(count):
            hour = random.randint(8, 20)
            minute = random.randint(0, 59)
            donor = random.choice(donors)
            session.add(
                Donation(
                    donor_id=donor.id,
                    donor_name=donor.name,
                    amount=Decimal(str(random.choice(
                        [100, 150, 200, 250, 300, 350, 500, 750, 1000, 1500, 2000, 2500, 3000, 5000]
                    ))),
                    currency="EGP",
                    donation_date=donation_date,
                    payment_method=random.choice(PAYMENT_METHODS),
                    notes=random.choice(NOTES) or None,
                    created_by_id=random.choice(creator_ids),
                    created_at=datetime(
                        args.year, args.month, day, hour, minute,
                        tzinfo=timezone.utc,
                    ),
                )
            )
            total += 1

    session.commit()

    if args.reports:
        from donation_system.services.export import save_report_pdf
        from donation_system.services.reports import daily_report, monthly_report, weekly_report

        mid_month = date(args.year, args.month, min(15, days_in_month))
        last_day = date(args.year, args.month, days_in_month)

        reports = [
            ("daily", daily_report(session, mid_month)),
            ("weekly", weekly_report(session, last_day)),
            ("monthly", monthly_report(session, args.year, args.month)),
        ]
        for report_type, data in reports:
            path = save_report_pdf(data, report_type, args.report_dir)
            print(f"Generated {report_type} report: {path}")

    print(
        f"  {args.year}-{args.month:02d}: {total} donations "
        f"({args.min_per_day}-{args.max_per_day} per day)"
    )
    return total


def _ensure_users(session):
    defaults = [
        ("admin", "System Administrator", "admin", "admin12345"),
        ("sara", "Sara Ibrahim", "manager", "manager12345"),
        ("viewer1", "Viewer User", "viewer", "viewer12345"),
    ]
    users = []
    for username, full_name, role, password in defaults:
        user = session.query(User).filter_by(username=username).first()
        if not user:
            user = User(
                username=username,
                full_name=full_name,
                role=role,
                password_hash=hash_password(password),
            )
            session.add(user)
            session.flush()
            print(f"Created user: {username} ({role})")
        users.append(user)
    session.commit()
    return users


if __name__ == "__main__":
    sys.exit(main())
