#!/usr/bin/env bash
set -euo pipefail

# Idempotent EC2 Deployment Script for Next-Gen Online Food Delivery Platform
# Run on Ubuntu EC2 after completing Milestone 4 IAM + Security Group setup.

APP_ROOT="/opt/nextgen-food"
BACKEND_DIR="$APP_ROOT/Flask Backend & React UI Source Code/backend"
FRONTEND_DIR="$APP_ROOT/Flask Backend & React UI Source Code/frontend"
DEPLOY_DIR="$APP_ROOT/Deployed Production App on AWS EC2"

if [ ! -f "$BACKEND_DIR/.env" ]; then
  echo "ERROR: Missing $BACKEND_DIR/.env. Copy .env.example to .env and configure production values first." >&2
  exit 1
fi

echo "1/5 Preparing Python virtual environment..."
python3 -m venv "$APP_ROOT/venv"
"$APP_ROOT/venv/bin/pip" install --upgrade pip
"$APP_ROOT/venv/bin/pip" install -r "$BACKEND_DIR/requirements.txt"

echo "2/5 Building React production frontend..."
cd "$FRONTEND_DIR"
if [ -f package-lock.json ]; then
  npm ci --no-audit --no-fund
else
  npm install --no-audit --no-fund
fi
npm run build

echo "3/5 Creating log directory..."
sudo mkdir -p /var/log/nextgen-food
sudo chown -R ubuntu:www-data /var/log/nextgen-food

echo "4/5 Installing systemd service and Nginx config..."
sudo cp "$DEPLOY_DIR/nextgen-food.service" /etc/systemd/system/nextgen-food.service
sudo cp "$DEPLOY_DIR/nginx.nextgen-food.conf" /etc/nginx/sites-available/nextgen-food
sudo ln -sf /etc/nginx/sites-available/nextgen-food /etc/nginx/sites-enabled/nextgen-food
sudo rm -f /etc/nginx/sites-enabled/default

sudo nginx -t
sudo systemctl daemon-reload
sudo systemctl enable --now nextgen-food
sudo systemctl restart nextgen-food
sudo systemctl reload nginx

echo "5/5 Verifying health endpoint..."
HEALTH_OK=0
for i in $(seq 1 10); do
  if curl -fsS http://127.0.0.1/api/health; then
    echo ""
    HEALTH_OK=1
    break
  fi
  sleep 2
done
if [ "$HEALTH_OK" -ne 1 ]; then
  echo "ERROR: Health check failed after waiting for Gunicorn. Inspect: sudo journalctl -u nextgen-food -n 50" >&2
  exit 1
fi
echo "Deployment verified locally via Nginx -> Gunicorn -> Flask."
