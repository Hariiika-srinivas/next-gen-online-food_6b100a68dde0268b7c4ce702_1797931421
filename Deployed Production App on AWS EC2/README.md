# Production Deployment on AWS EC2 (Amazon Linux 2023)

## Live Deployment Status
**Status: READY FOR AMAZON LINUX 2023 DEPLOYMENT (NOT LIVE-VERIFIED FROM THIS WORKSPACE)**

This deployment configuration targets your existing AWS EC2 instance:
- **OS:** Amazon Linux 2023 (64-bit x86)
- **Instance type:** `t3.micro` (1 GB RAM)
- **Region:** `ap-south-1` (Mumbai)
- **Public IP:** `65.0.176.238`
- **Linux user / web group:** `ec2-user:nginx`
- **IAM instance profile:** `FoodDeliveryEC2Role` (no AWS access keys on disk)
- **Database:** Amazon DynamoDB (7 tables, 12 GSIs — zero SQLite/mock fallback in production)
- **Notifications:** Amazon SNS (`arn:aws:sns:ap-south-1:469785781793:nextgen-food-order-events`)

---

## Architecture

```text
User Browser (http://65.0.176.238)
    |
    v  (HTTP :80 — port 5000 is blocked publicly)
Nginx (/etc/nginx/conf.d/nextgen-food.conf, group: nginx)
    |----> /          -> Pre-built React 19 SPA (frontend/dist, transferred via SCP)
    |----> /assets/   -> Immutable cached Vite JS/CSS bundles
    |----> /images/   -> Static food photography (7-day cache)
    |----> /api/      -> Gunicorn WSGI (127.0.0.1:5000, 1 sync worker, MemoryMax=512M)
                             |
                             v
                     Flask Application Factory (Python 3.9+)
                         |            |
                         v            v
                Amazon DynamoDB   Amazon SNS
             (via FoodDeliveryEC2Role IAM Instance Profile)
```

---

## Included Files
- `gunicorn.conf.py` — 1 sync worker for 1 GB RAM `t3.micro`, loopback `127.0.0.1:5000` only, periodic recycling (`max_requests=500`), logs to `/var/log/nextgen-food/`.
- `nextgen-food.service` — Hardened systemd unit (`User=ec2-user`, `Group=nginx`, `MemoryMax=512M`, `NoNewPrivileges=true`, `PrivateTmp=true`, `Restart=on-failure`).
- `nginx.nextgen-food.conf` — Amazon Linux 2023 config installed to `/etc/nginx/conf.d/nextgen-food.conf`. Serves `frontend/dist/`, caches `/assets/` and `/images/`, preserves security headers, supports SPA routing, and proxies `/api/` to `127.0.0.1:5000`.
- `deploy.sh` — Idempotent Amazon Linux 2023 deployment script (`dnf`, `ec2-user:nginx`, `/etc/nginx/conf.d/`). Validates `.env` and pre-built `frontend/dist` **without installing Node.js or building React on EC2**.

---

## Production Environment Variables (`backend/.env` on EC2)

Never commit `.env` or store AWS access keys. Generate strong secrets directly on EC2:
```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

```env
FLASK_ENV=production
DATA_BACKEND=dynamodb
NOTIFICATION_BACKEND=sns
AWS_REGION=ap-south-1
DYNAMODB_TABLE_PREFIX=nextgen_food_
DYNAMODB_ENDPOINT_URL=
SNS_TOPIC_NAME=nextgen-food-order-events
SNS_ORDER_TOPIC_ARN=arn:aws:sns:ap-south-1:469785781793:nextgen-food-order-events
SEED_DEMO_DATA=false
SECRET_KEY=<32+-char-random-secret>
JWT_SECRET_KEY=<32+-char-random-secret>
CORS_ORIGINS=http://65.0.176.238
```

---

## Why Pre-Built `frontend/dist` Is Transferred via SCP (Not GitHub)

GitHub HTTP pushes over unstable links frequently return `HTTP 408` or `curl 55` for ~29 MB binary/image bundles, and `t3.micro` (1 GB RAM) should not run `npm run build`. Compressing `dist` locally and uploading once via `scp` transfers the exact verified Vite build straight to EC2 without rewriting Git history or force-pushing.

### 1. Windows PowerShell — Archive & Transfer `dist` (plus updated configs)
```powershell
$Key = "C:\path\to\your-key.pem"
$Ec2 = "ec2-user@65.0.176.238"
tar -czf "$env:TEMP\frontend-dist.tar.gz" -C ".\Flask Backend & React UI Source Code\frontend" dist
scp -i $Key "$env:TEMP\frontend-dist.tar.gz" "${Ec2}:/tmp/frontend-dist.tar.gz"
scp -i $Key -r ".\Deployed Production App on AWS EC2" "${Ec2}:/opt/nextgen-food/"
```

### 2. EC2 (Amazon Linux 2023) — Extract `dist` & Run `deploy.sh`
```bash
rm -rf "/opt/nextgen-food/Flask Backend & React UI Source Code/frontend/dist"
tar -xzf /tmp/frontend-dist.tar.gz -C "/opt/nextgen-food/Flask Backend & React UI Source Code/frontend"
rm -f /tmp/frontend-dist.tar.gz
chmod +x "/opt/nextgen-food/Deployed Production App on AWS EC2/deploy.sh"
"/opt/nextgen-food/Deployed Production App on AWS EC2/deploy.sh"
```

### 3. Live Production Verification
```bash
curl -i http://127.0.0.1/api/health
curl -I http://65.0.176.238/
sudo systemctl status nextgen-food nginx --no-pager
sudo ss -tlnp | grep -E ':80|:5000'
```

Confirm:
- `http://127.0.0.1/api/health` returns HTTP `200` with `"dataBackend": "dynamodb"`, `"dynamodbConnected": true`, `"notificationBackend": "sns"`, and `"awsLive": true`.
- Port `5000` is bound **only** to `127.0.0.1:5000` (not `0.0.0.0:5000`).
- `http://65.0.176.238/` loads the React app and food images with HTTP `200`.

---

## Operations & Troubleshooting
- **View API logs:** `sudo journalctl -u nextgen-food -f` or `tail -f /var/log/nextgen-food/error.log`
- **View Nginx logs:** `sudo tail -f /var/log/nginx/error.log`
- **Restart API:** `sudo systemctl restart nextgen-food`
- **Validate Nginx:** `sudo nginx -t && sudo systemctl reload nginx`
- **Optional HTTPS (when you have a domain):** `sudo dnf install -y certbot python3-certbot-nginx && sudo certbot --nginx -d your-domain.example`
- **Cost safety:** Stop or terminate the EC2 instance after your demo to preserve Free Tier credits.
