"""Initialize database and create default admin user."""

import argparse
import os
import sys

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from donation_system.models import Base, User
from donation_system.services.passwords import hash_password


def main(argv=None):
    parser = argparse.ArgumentParser(description="Initialize donation system database")
    parser.add_argument(
        "--database-url",
        default=os.environ.get(
            "DATABASE_URL", "sqlite:///./data/donations.db"
        ),
    )
    parser.add_argument("--admin-username", default="admin")
    parser.add_argument("--admin-password", default="admin12345")
    parser.add_argument("--admin-name", default="System Administrator")
    args = parser.parse_args(argv)

    db_path = args.database_url.replace("sqlite:///", "")
    if db_path.startswith("./"):
        os.makedirs(os.path.dirname(db_path) or "data", exist_ok=True)
    elif args.database_url.startswith("sqlite:///"):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)

    engine = create_engine(args.database_url)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    existing = session.query(User).filter_by(username=args.admin_username).first()
    if existing:
        print(f"Admin user '{args.admin_username}' already exists.")
    else:
        admin = User(
            username=args.admin_username,
            full_name=args.admin_name,
            role="admin",
            password_hash=hash_password(args.admin_password),
        )
        session.add(admin)
        session.commit()
        print(f"Created admin user '{args.admin_username}'.")

    session.close()
    print("Database initialized.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
