"""Daily SQLite backup with optional S3 upload and tiered retention."""

import argparse
import gzip
import os
import shutil
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta


def main(argv=None):
    parser = argparse.ArgumentParser(description="Backup donation system database")
    parser.add_argument(
        "--db-path",
        default=os.environ.get("DB_PATH", "/opt/donation-system/data/donations.db"),
    )
    parser.add_argument(
        "--backup-dir",
        default=os.environ.get("BACKUP_DIR", "/opt/donation-system/backups"),
    )
    parser.add_argument(
        "--s3-bucket",
        default=os.environ.get("S3_BUCKET", ""),
        help="Optional S3 bucket for upload (e.g. s3://donation-backups/)",
    )
    args = parser.parse_args(argv)

    if not os.path.exists(args.db_path):
        print(f"Database not found: {args.db_path}", file=sys.stderr)
        return 1

    now = datetime.now()
    daily_dir = os.path.join(args.backup_dir, "daily")
    weekly_dir = os.path.join(args.backup_dir, "weekly")
    monthly_dir = os.path.join(args.backup_dir, "monthly")

    for directory in (daily_dir, weekly_dir, monthly_dir):
        os.makedirs(directory, exist_ok=True)

    timestamp = now.strftime("%Y%m%d_%H%M%S")
    backup_name = f"donations_{timestamp}.db"
    backup_path = os.path.join(daily_dir, backup_name)
    gz_path = f"{backup_path}.gz"

    conn = sqlite3.connect(args.db_path)
    backup_conn = sqlite3.connect(backup_path)
    conn.backup(backup_conn)
    backup_conn.close()
    conn.close()

    with open(backup_path, "rb") as f_in:
        with gzip.open(gz_path, "wb") as f_out:
            shutil.copyfileobj(f_in, f_out)
    os.remove(backup_path)

    print(f"Daily backup created: {gz_path}")

    if now.weekday() == 0:
        weekly_path = os.path.join(weekly_dir, os.path.basename(gz_path))
        shutil.copy2(gz_path, weekly_path)
        print(f"Weekly backup created: {weekly_path}")

    if now.day == 1:
        monthly_path = os.path.join(monthly_dir, os.path.basename(gz_path))
        shutil.copy2(gz_path, monthly_path)
        print(f"Monthly backup created: {monthly_path}")

    if args.s3_bucket:
        for subdir in ("daily", "weekly", "monthly"):
            folder = os.path.join(args.backup_dir, subdir)
            for name in os.listdir(folder):
                if name.endswith(".gz"):
                    local = os.path.join(folder, name)
                    dest = args.s3_bucket.rstrip("/") + f"/{subdir}/" + name
                    result = subprocess.run(
                        ["aws", "s3", "cp", local, dest],
                        capture_output=True,
                        text=True,
                    )
                    if result.returncode != 0:
                        print(f"S3 upload failed for {name}: {result.stderr}", file=sys.stderr)
                        return result.returncode
        print("Uploaded backups to S3")

    _apply_retention(daily_dir, days=30)
    _apply_retention(weekly_dir, days=12 * 7)
    _apply_retention(monthly_dir, days=24 * 30)

    return 0


def _apply_retention(backup_dir, days):
    cutoff = datetime.now() - timedelta(days=days)
    for name in os.listdir(backup_dir):
        path = os.path.join(backup_dir, name)
        if os.path.isfile(path):
            mtime = datetime.fromtimestamp(os.path.getmtime(path))
            if mtime < cutoff:
                os.remove(path)
                print(f"Removed old backup: {path}")


if __name__ == "__main__":
    sys.exit(main())
