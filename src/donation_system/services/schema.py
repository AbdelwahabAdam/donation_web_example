"""Schema helpers for SQLite migrations."""

from sqlalchemy import inspect, text


def ensure_donor_schema(engine):
    from donation_system.models import Base

    Base.metadata.create_all(engine)

    inspector = inspect(engine)
    if "donations" not in inspector.get_table_names():
        return

    columns = {col["name"] for col in inspector.get_columns("donations")}
    if "donor_id" not in columns:
        with engine.begin() as conn:
            conn.execute(
                text("ALTER TABLE donations ADD COLUMN donor_id INTEGER REFERENCES donors(id)")
            )
