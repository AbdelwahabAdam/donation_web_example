#!/usr/bin/env bash
set -euo pipefail

APP_DIR="/opt/donation-system"
VENV="$APP_DIR/venv"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

PYTHON=python3
if command -v python3.11 &>/dev/null; then
  PYTHON=python3.11
fi

echo "==> Creating directories"
sudo mkdir -p "$APP_DIR"/{data,reports,backups,logs,static}
sudo useradd -r -s /sbin/nologin donation 2>/dev/null || true

echo "==> Copying application from $SOURCE_DIR"
sudo rsync -a --exclude venv --exclude data --exclude .git "$SOURCE_DIR/" "$APP_DIR/"
sudo chown -R donation:donation "$APP_DIR"

echo "==> Installing environment file (edit before going live)"
if [ ! -f "$APP_DIR/.env" ]; then
  sudo cp "$APP_DIR/.env.example" "$APP_DIR/.env"
  sudo chown donation:donation "$APP_DIR/.env"
  echo "Created $APP_DIR/.env from .env.example - update secrets and SMTP settings"
fi

echo "==> Setting up Python virtual environment ($PYTHON)"
sudo -u donation "$PYTHON" -m venv "$VENV"
sudo -u donation "$VENV/bin/pip" install --upgrade pip
sudo -u donation "$VENV/bin/pip" install -e "$APP_DIR"

echo "==> Initializing database"
sudo -u donation bash -c "cd '$APP_DIR' && '$VENV/bin/donation-init-db' \
  --database-url 'sqlite:///$APP_DIR/data/donations.db'"

echo "==> Installing systemd service"
sudo cp "$APP_DIR/deploy/donation-system.service" /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable donation-system
sudo systemctl restart donation-system

echo "==> Copying static assets"
sudo -u donation cp -r "$APP_DIR/src/donation_system/static/"* "$APP_DIR/static/"

echo "==> Restarting application"
sudo systemctl restart donation-system 2>/dev/null || true

echo "Deployment complete. Configure Nginx and SSL separately."
