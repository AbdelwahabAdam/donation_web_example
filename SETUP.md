# Donation System

Lightweight web-based donation management system built with Python Pyramid and SQLite.

## Quick Start (Development)

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux/macOS

pip install -e ".[dev]"

donation-init-db --database-url sqlite:///./data/donations.db

pserve development.ini
```

Open http://localhost:6543 and sign in with:

- **Username:** admin
- **Password:** admin12345

Change the default password via **Profile** after first login.

## Configure SMTP (report emails)

1. Copy the example file:

```bash
copy .env.example .env        # Windows
# cp .env.example .env        # Linux/macOS
```

2. Edit `.env` and set at minimum:

```ini
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_FROM=your-email@gmail.com
SMTP_USE_TLS=true
```

3. Restart the app (`pserve development.ini`). The app loads `.env` automatically on startup.

4. Log in as **admin** → **Report Emails** tab → add recipients (one admin **To**, others **CC**).

### Gmail example

- Use an [App Password](https://myaccount.google.com/apppasswords), not your normal Gmail password
- `SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`, `SMTP_USE_TLS=true`
- `SMTP_FROM` should match the Gmail address

### Production (EC2)

Systemd loads `/opt/donation-system/.env` automatically (see `deploy/donation-system.service`).

**Important:** Never commit `.env` to git — it is in `.gitignore`.

## Features

- User login/logout with role-based access (Admin, Manager, Viewer)
- User profile and self-service password change
- Donation CRUD with search and filtering
- Daily, weekly, and monthly reports with web charts and PDF export
- CSV export for donation data
- Custom records UI (campaigns, beneficiaries, events, projects, expenses)
- Audit logging for key actions
- SMTP email delivery for scheduled reports
- Tiered backups (daily/weekly/monthly retention)
- Background scripts for automated backups and report generation

## Running Tests

```bash
pip install -e ".[dev]"
pytest
```

## Project Structure

```
src/donation_system/
  models/          SQLAlchemy models
  views/           Pyramid views
  templates/       Jinja2 HTML templates
  services/        Business logic (search, reports, export, audit, email)
  scripts/         CLI tools (init_db, backup, reports)
deploy/            Nginx, systemd, cron configuration
tests/             Pytest test suite
```

## Production Deployment

Copy `.env.example` to `/opt/donation-system/.env` and fill in values before deploying.

See **`deploy/DEPLOY-AMAZON-LINUX.md`** for full AWS EC2 setup (Amazon Linux 2023, t3.micro, Gunicorn, Nginx, SSL, cron).

See `deploy/install.sh` for the automated install script used on the server.

Environment variables (production):

| Variable | Description |
|----------|-------------|
| `SECRET` | Application secret key |
| `SESSION_SECRET` | Session cookie signing key |
| `DATABASE_URL` | SQLAlchemy database URL |
| `DB_PATH` | SQLite file path for backups |
| `S3_BUCKET` | S3 bucket for backups |
| `REPORT_DIR` | Report output directory |
| `BACKUP_DIR` | Local backup directory |
| `SMTP_HOST` | SMTP server hostname |
| `SMTP_PORT` | SMTP port (default 587) |
| `SMTP_USER` | SMTP username |
| `SMTP_PASSWORD` | SMTP password |
| `SMTP_FROM` | Sender email address |
| `SMTP_USE_TLS` | Enable TLS (true/false) |
| `REPORT_EMAIL_TO` | Comma-separated report recipients |

## CLI Commands

```bash
donation-init-db                          Initialize database and admin user
donation-backup                           SQLite backup with tiered retention
donation-report daily                     Generate PDF report
donation-report weekly --email            Generate and email weekly report
```

## Backup Retention

| Tier | Retention |
|------|-----------|
| Daily | 30 days |
| Weekly | 12 weeks |
| Monthly | 24 months |

## Roles

| Role | Permissions |
|------|-------------|
| Admin | Full access including user management and audit logs |
| Manager | Manage donations, records, view reports, export data |
| Viewer | Read-only access to donations, records, and reports |
