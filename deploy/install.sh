#!/usr/bin/env bash
set -euo pipefail

APP_DIR="/opt/donation-system"
VENV="$APP_DIR/venv"

echo "==> Creating directories"
sudo mkdir -p "$APP_DIR"/{data,reports,backups,logs,static}
sudo useradd -r -s /sbin/nologin donation 2>/dev/null || true

echo "==> Copying application"
sudo rsync -a --exclude venv --exclude data --exclude .git ./ "$APP_DIR/"
sudo chown -R donation:donation "$APP_DIR"

echo "==> Setting up Python virtual environment"
sudo -u donation python3 -m venv "$VENV"
sudo -u donation "$VENV/bin/pip" install --upgrade pip
sudo -u donation "$VENV/bin/pip" install -e "$APP_DIR"

echo "==> Initializing database"
sudo -u donation "$VENV/bin/donation-init-db" \
  --database-url "sqlite:///$APP_DIR/data/donations.db"

echo "==> Installing environment file (edit before going live)"
if [ ! -f "$APP_DIR/.env" ]; then
  sudo cp .env.example "$APP_DIR/.env"
  sudo chown donation:donation "$APP_DIR/.env"
  echo "Created $APP_DIR/.env from .env.example - update secrets and SMTP settings"
fi

echo "==> Installing systemd service"
sudo cp deploy/donation-system.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable donation-system
sudo systemctl restart donation-system

echo "==> Copying static assets"
sudo -u donation cp -r src/donation_system/static/* "$APP_DIR/static/"

echo "Deployment complete. Configure Nginx and SSL separately."
