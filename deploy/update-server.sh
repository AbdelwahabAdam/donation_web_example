#!/usr/bin/env bash
# Run ON THE EC2 SERVER after uploading new code to ~/donation_web_example (or pass a path).
set -euo pipefail

SOURCE_DIR="${1:-$HOME/donation_web_example}"
APP_DIR="/opt/donation-system"
VENV="$APP_DIR/venv"

if [ ! -d "$SOURCE_DIR/src/donation_system" ]; then
  echo "ERROR: $SOURCE_DIR does not look like the donation-system project."
  echo "Upload from your PC first, e.g.:"
  echo '  scp -i key.pem -r "G:\Devops_Hopa\Live example donation" ec2-user@IP:~/donation_web_example'
  exit 1
fi

echo "==> Source: $SOURCE_DIR"
echo "==> Target: $APP_DIR"

sudo rsync -a \
  --exclude venv \
  --exclude data \
  --exclude .git \
  --exclude __pycache__ \
  --exclude '*.pyc' \
  "$SOURCE_DIR/" "$APP_DIR/"

sudo chown -R donation:donation "$APP_DIR"

echo "==> Reinstalling Python package (editable)"
sudo -u donation bash -c "cd '$APP_DIR' && '$VENV/bin/pip' install -e '$APP_DIR'"

echo "==> Restarting Gunicorn (reloads templates and code)"
sudo systemctl restart donation-system

sleep 2
if curl -sf -o /dev/null http://127.0.0.1:8000/; then
  echo "==> App responding on :8000"
else
  echo "WARN: App not responding — check: sudo journalctl -u donation-system -n 30"
fi

if curl -sf "http://127.0.0.1:8000/static/style.css?v=3" | grep -q nav-toggle-icon; then
  echo "==> CSS includes mobile nav (nav-toggle-icon)"
else
  echo "WARN: CSS may be old — check source folder has latest style.css"
fi

if grep -q nav-toggle "$APP_DIR/src/donation_system/templates/layout.html" 2>/dev/null; then
  echo "==> layout.html includes mobile nav button"
else
  echo "WARN: layout.html missing nav-toggle — upload newer code from your PC"
fi

echo "Done. Hard-refresh your browser (Ctrl+Shift+R)."
