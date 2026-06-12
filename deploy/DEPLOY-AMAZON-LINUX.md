# Deploy Donation System on AWS EC2 (Amazon Linux 2023)

This guide deploys the Donation Management System on **Amazon Linux 2023** with **t3.micro** (free tier eligible), Nginx, Gunicorn, Let's Encrypt SSL, optional S3 backups, and cron jobs.

The app requires **Python 3.10+**. Amazon Linux 2023 ships Python 3.9 as default, so this guide installs **Python 3.11**.

---

## Architecture

```
Internet → Security Group (22, 80, 443)
         → Nginx (443) → Gunicorn (127.0.0.1:8000)
         → SQLite (/opt/donation-system/data/donations.db)
         → Cron: backups + scheduled reports
```

---

## 1. Launch EC2 Instance

### Instance settings

| Setting | Value |
|---------|-------|
| AMI | **Amazon Linux 2023 AMI** (64-bit x86) |
| Instance type | **t3.micro** (free tier) or **t3.small** (more RAM) |
| Key pair | Create or select an existing `.pem` key |
| Storage | 20–30 GB gp3 (default 8 GB works but is tight) |

### Security group (inbound)

| Type | Port | Source | Purpose |
|------|------|--------|---------|
| SSH | 22 | Your IP | Admin access |
| HTTP | 80 | 0.0.0.0/0 | Certbot + redirect to HTTPS |
| HTTPS | 443 | 0.0.0.0/0 | Application |

Restrict SSH to your IP when possible.

### Connect

```bash
ssh -i /path/to/your-key.pem ec2-user@<EC2_PUBLIC_IP>
```

Default user on Amazon Linux is **`ec2-user`**.

---

## 2. Install System Packages

```bash
sudo dnf update -y

sudo dnf install -y \
  python3.11 \
  python3.11-devel \
  python3.11-pip \
  git \
  rsync \
  nginx \
  policycoreutils-python-utils
```

Verify Python version:

```bash
python3.11 --version   # should be 3.11.x
```

---

## 3. Copy Application to the Server

Choose one method.

### Option A — Git clone (if repo is on GitHub)

```bash
cd ~
git clone https://github.com/YOUR_ORG/donation-system.git
cd donation-system
```

### Option B — Upload from your PC (Windows PowerShell)

```bash
scp -i C:\path\to\your-key.pem -r "G:\Devops_Hopa\Live example donation" ec2-user@<EC2_PUBLIC_IP>:~/donation-system
```

Then on the server:

```bash
cd ~/donation-system
```

---

## 4. Run the Install Script

From the project root on the server:

```bash
cd ~/donation-system
chmod +x deploy/install.sh
sudo bash deploy/install.sh
```

The script automatically uses **Python 3.11** when available, creates `/opt/donation-system/.env`, and runs all app commands from `/opt/donation-system`.

If you already ran an older install script manually, sync the updated code and run:

```bash
cd ~/donation-system
sudo rsync -a --exclude venv --exclude data --exclude .git ./ /opt/donation-system/
sudo chown -R donation:donation /opt/donation-system
sudo -u donation bash -c 'cd /opt/donation-system && /opt/donation-system/venv/bin/pip install -e /opt/donation-system'
sudo -u donation bash -c 'cd /opt/donation-system && /opt/donation-system/venv/bin/donation-init-db \
  --database-url "sqlite:////opt/donation-system/data/donations.db"'
sudo systemctl restart donation-system
```

**Important:** Always run `donation-*` commands as the `donation` user **from `/opt/donation-system`**, not from your home directory. Otherwise `sudo -u donation` may try to read `.env` in `/home/ec2-user/...` and fail with `Permission denied`.

### t3.micro memory tip

With 1 GB RAM, reduce Gunicorn workers to 1:

```bash
sudo sed -i 's/workers = 2/workers = 1/' /opt/donation-system/production.ini
sudo systemctl restart donation-system
```

Check the service:

```bash
sudo systemctl status donation-system
curl -I http://127.0.0.1:8000/
```

---

## 5. Configure Environment (`.env`)

```bash
sudo cp /opt/donation-system/.env.example /opt/donation-system/.env
sudo chown donation:donation /opt/donation-system/.env
sudo nano /opt/donation-system/.env
```

Set at minimum:

```ini
SECRET=<long-random-string>
SESSION_SECRET=<another-long-random-string>
DATABASE_URL=sqlite:////opt/donation-system/data/donations.db
DB_PATH=/opt/donation-system/data/donations.db
BACKUP_DIR=/opt/donation-system/backups
REPORT_DIR=/opt/donation-system/reports

SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_FROM=your-email@gmail.com
SMTP_USE_TLS=true
```

Generate secrets:

```bash
python3.11 -c "import secrets; print(secrets.token_urlsafe(48))"
```

Restart after editing:

```bash
sudo systemctl restart donation-system
```

---

## 6. Configure Nginx

Replace `example.org` with your domain (or use the public IP temporarily for testing).

```bash
sudo cp /opt/donation-system/deploy/nginx.conf /etc/nginx/conf.d/donation-system.conf
sudo sed -i 's/example.org/YOUR_DOMAIN/g' /etc/nginx/conf.d/donation-system.conf
```

For initial HTTP-only testing (before SSL), use the bundled config — **no separate `/static/` folder**; CSS is served by the app:

```bash
sudo cp /opt/donation-system/deploy/nginx-http.conf /etc/nginx/conf.d/donation-system.conf
```

Or paste equivalent:

```bash
sudo tee /etc/nginx/conf.d/donation-system.conf <<'EOF'
server {
    listen 80;
    server_name _;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
EOF
```

### SELinux (Amazon Linux default: enforcing)

Allow Nginx to proxy to Gunicorn:

```bash
sudo setsebool -P httpd_can_network_connect 1
```

Test and start Nginx:

```bash
sudo nginx -t
sudo systemctl enable nginx
sudo systemctl start nginx
```

Open `http://<EC2_PUBLIC_IP>` in a browser. Log in with:

- **Username:** `admin`
- **Password:** `admin12345`

Change the password immediately via **Profile**.

---

## 7. SSL with Let's Encrypt (Certbot)

Point your domain's **A record** to the EC2 public IP first.

Install Certbot:

```bash
sudo dnf install -y augeas-libs
sudo python3.11 -m venv /opt/certbot
sudo /opt/certbot/bin/pip install --upgrade pip
sudo /opt/certbot/bin/pip install certbot certbot-nginx
sudo ln -sf /opt/certbot/bin/certbot /usr/bin/certbot
```

Create webroot for ACME challenges:

```bash
sudo mkdir -p /var/www/certbot
```

If you used the HTTP-only Nginx config above, obtain a certificate:

```bash
sudo certbot --nginx -d YOUR_DOMAIN
```

Or switch to the full HTTPS config from the repo:

```bash
sudo cp /opt/donation-system/deploy/nginx.conf /etc/nginx/conf.d/donation-system.conf
sudo sed -i 's/example.org/YOUR_DOMAIN/g' /etc/nginx/conf.d/donation-system.conf
sudo certbot --nginx -d YOUR_DOMAIN
sudo nginx -t && sudo systemctl reload nginx
```

Certbot auto-renewal is installed as a systemd timer. Test renewal:

```bash
sudo certbot renew --dry-run
```

---

## 8. Optional — S3 Backups

### Create bucket and IAM role

1. Create an S3 bucket (e.g. `donation-backups-yourorg`).
2. Attach an IAM role to the EC2 instance with `s3:PutObject`, `s3:GetObject`, `s3:ListBucket` on that bucket.
3. Install AWS CLI:

```bash
sudo dnf install -y aws-cli
```

4. Add to `/opt/donation-system/.env`:

```ini
S3_BUCKET=s3://donation-backups-yourorg/
```

5. Test backup manually:

```bash
sudo -u donation /opt/donation-system/venv/bin/donation-backup \
  --db-path /opt/donation-system/data/donations.db \
  --backup-dir /opt/donation-system/backups \
  --s3-bucket s3://donation-backups-yourorg/
```

---

## 9. Cron Jobs (Backups + Reports)

Edit crontab for the `donation` user:

```bash
sudo crontab -u donation -e
```

Paste (adjust S3 bucket or remove `--s3-bucket` if not using S3):

```cron
# Daily backup at 01:00
0 1 * * * /opt/donation-system/venv/bin/donation-backup --db-path /opt/donation-system/data/donations.db --backup-dir /opt/donation-system/backups --s3-bucket s3://donation-backups-yourorg/ >> /opt/donation-system/logs/backup.log 2>&1

# Daily report at 06:00
0 6 * * * /opt/donation-system/venv/bin/donation-report daily --email >> /opt/donation-system/logs/reports.log 2>&1

# Weekly report — Monday 06:30
30 6 * * 1 /opt/donation-system/venv/bin/donation-report weekly --email >> /opt/donation-system/logs/reports.log 2>&1

# Monthly report — 1st of month 07:00
0 7 1 * * /opt/donation-system/venv/bin/donation-report monthly --email >> /opt/donation-system/logs/reports.log 2>&1
```

Configure report recipients in the app: **Admin → Report Emails**.

---

## 10. Post-Deploy Checklist

- [ ] Changed default admin password
- [ ] `.env` secrets set (not defaults)
- [ ] HTTPS working and HTTP redirects to HTTPS
- [ ] SMTP configured and test email sent (Reports → generate or wait for cron)
- [ ] `sudo systemctl status donation-system` shows **active (running)**
- [ ] Cron jobs installed for backup and reports
- [ ] Security group: SSH restricted to your IP
- [ ] EC2 instance has an IAM role if using S3 (no hard-coded AWS keys in `.env`)

---

## Useful Commands

```bash
# App logs
sudo tail -f /opt/donation-system/logs/app.log

# Gunicorn / systemd
sudo systemctl restart donation-system
sudo journalctl -u donation-system -f

# Nginx
sudo nginx -t
sudo systemctl reload nginx

# Manual report
sudo -u donation /opt/donation-system/venv/bin/donation-report daily \
  --database-url sqlite:////opt/donation-system/data/donations.db \
  --output-dir /opt/donation-system/reports

# Seed sample data (optional, non-production)
sudo -u donation /opt/donation-system/venv/bin/donation-seed \
  --database-url sqlite:////opt/donation-system/data/donations.db
```

---

## Updating the Application

There are **two machines** involved:

| Location | Path | Role |
|----------|------|------|
| Your PC | `G:\Devops_Hopa\Live example donation` | Where you edit code in Cursor |
| EC2 home | `~/donation_web_example` | Staging copy on the server |
| EC2 production | `/opt/donation-system` | What Gunicorn actually runs |

**`rsync` on EC2 only copies `~/donation_web_example` → `/opt/donation-system`.**  
It does **not** pull changes from your Windows PC. If you edit locally but never upload, the server stays on the old version.

### Step 1 — Upload from Windows (required after local changes)

PowerShell on your PC:

```powershell
scp -i C:\path\to\your-key.pem -r "G:\Devops_Hopa\Live example donation\*" ec2-user@51.20.60.210:~/donation_web_example/
```

Or use Git: push from PC, then `git pull` in `~/donation_web_example` on EC2.

### Step 2 — Apply on the server

```bash
cd ~/donation_web_example
chmod +x deploy/update-server.sh
./deploy/update-server.sh
```

Or manually:

```bash
cd ~/donation_web_example
sudo rsync -a --exclude venv --exclude data --exclude .git ./ /opt/donation-system/
sudo chown -R donation:donation /opt/donation-system
sudo -u donation bash -c 'cd /opt/donation-system && /opt/donation-system/venv/bin/pip install -e /opt/donation-system'
sudo systemctl restart donation-system
```

**Always restart `donation-system`** after template or Python changes — Gunicorn caches them until restart.

### Verify the source folder is actually new

On EC2:

```bash
grep nav-toggle ~/donation_web_example/src/donation_system/templates/layout.html
grep nav-toggle /opt/donation-system/src/donation_system/templates/layout.html
```

If the **home** folder has no `nav-toggle`, upload from your PC first (Step 1).  
If **home** has it but **/opt** does not, run Step 2 again.

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `Permission denied: '/home/ec2-user/.../.env'` | Run from app dir: `sudo -u donation bash -c 'cd /opt/donation-system && ...'` (see step 4) |
| 502 Bad Gateway | Check `systemctl status donation-system`; ensure Gunicorn listens on `127.0.0.1:8000` |
| Nginx serving stale CSS | Remove `location /static/` from Nginx; proxy everything to Gunicorn (see `deploy/nginx-http.conf`) |
| Nginx can't reach Gunicorn | `sudo setsebool -P httpd_can_network_connect 1` |
| Out of memory on t3.micro | Set `workers = 1` in `production.ini`; consider t3.small |
| Certbot fails | Confirm DNS A record points to EC2; port 80 open in security group |
| Report emails not sent | Verify SMTP in `.env`; add recipients under **Report Emails** (admin) |

---

## Cost Estimate (approximate)

| Resource | Monthly |
|----------|---------|
| EC2 t3.micro (free tier) | $0 first year, then ~$8–10 |
| EC2 t3.small | ~$15 |
| 20 GB EBS | ~$2 |
| S3 backups (light use) | ~$1 |
| **Total (after free tier)** | **~$10–20** |

---

## Why Amazon Linux instead of Rocky Linux?

The official **Rocky Linux 9** EC2 AMI does not support **t3.micro** / **t2.micro** instance types (Marketplace restriction). **Amazon Linux 2023** supports micro instances and is well suited for a single small EC2 deployment on the AWS free tier.
