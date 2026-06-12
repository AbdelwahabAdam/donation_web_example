"""Sync donor records from existing donation data."""

import argparse
import os
import sys

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from donation_system.services.donors import link_donations_to_donors
from donation_system.services.schema import ensure_donor_schema


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build donor records from donations")
    parser.add_argument(
        "--database-url",
        default=os.environ.get("DATABASE_URL", "sqlite:///./data/donations.db"),
    )
    args = parser.parse_args(argv)

    engine = create_engine(args.database_url)
    ensure_donor_schema(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    link_donations_to_donors(session)
    session.commit()

    from donation_system.models import Donor

    count = session.query(Donor).count()
    session.close()
    print(f"Synced {count} donor records from donations.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
