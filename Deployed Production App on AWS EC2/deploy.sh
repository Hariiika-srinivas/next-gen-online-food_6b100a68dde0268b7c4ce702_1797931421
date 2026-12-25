#!/usr/bin/env bash
set -euo pipefail

# Idempotent Amazon Linux 2023 Deployment Script
# Target: AWS EC2 t3.micro (1 GB RAM), user ec2-user, group nginx, region ap-south-1
# IMPORTANT: Does NOT install Node.js or build React on EC2.
# Transfer the pre-built frontend/dist folder via SCP before running this script.

APP_ROOT="/opt/nextgen-food"
BACKEND_DIR="$APP_ROOT/Flask Backend & React UI Source Code/backend"
FRONTEND_DIR="$APP_ROOT/Flask Backend & React UI Source Code/frontend"
FRONTEND_DIST="$FRONTEND_DIR/dist"
DEPLOY_DIR="$APP_ROOT/Deployed Production App on AWS EC2"
ENV_FILE="$BACKEND_DIR/.env"
LOG_DIR="/var/log/nextgen-food"
NGINX_CONF_DEST="/etc/nginx/conf.d/nextgen-food.conf"
SYSTEMD_DEST="/etc/systemd/system/nextgen-food.service"

print_diagnostics() {
  echo "=== Diagnostic logs ===" >&2
  sudo systemctl status nextgen-food --no-pager -l >&2 || true
  echo "--- Recent journald logs ---" >&2
  sudo journalctl -u nextgen-food -n 50 --no-pager >&2 || true
  if [ -f "$LOG_DIR/error.log" ]; then
    echo "--- Gunicorn error.log (last 40 lines) ---" >&2
    sudo tail -n 40 "$LOG_DIR/error.log" >&2 || true
  fi
  if [ -f /var/log/nginx/error.log ]; then
    echo "--- Nginx error.log (last 20 lines) ---" >&2
    sudo tail -n 20 /var/log/nginx/error.log >&2 || true
  fi
}

echo "1/8 Validating Amazon Linux 2023 files, pre-built frontend, and production .env..."
for required_file in \
  "$ENV_FILE" \
  "$BACKEND_DIR/requirements.txt" \
  "$BACKEND_DIR/run.py" \
  "$DEPLOY_DIR/gunicorn.conf.py" \
  "$DEPLOY_DIR/nextgen-food.service" \
  "$DEPLOY_DIR/nginx.nextgen-food.conf"; do
  if [ ! -f "$required_file" ]; then
    echo "ERROR: Missing required file: $required_file" >&2
    exit 1
  fi
done

if [ ! -f "$FRONTEND_DIST/index.html" ]; then
  echo "ERROR: Pre-built React frontend not found at $FRONTEND_DIST/index.html" >&2
  echo "Do NOT build React on t3.micro (1 GB RAM). Transfer dist from Windows via SCP first." >&2
  exit 1
fi

# Validate required production env vars without printing secret values
python3 - "$ENV_FILE" <<'PYEOF'
import sys
from pathlib import Path

env_path = Path(sys.argv[1])
values = {}
for raw in env_path.read_text(encoding="utf-8").splitlines():
    line = raw.strip()
    if not line or line.startswith("#") or "=" not in line:
        continue
    k, v = line.split("=", 1)
    values[k.strip()] = v.strip().strip('"').strip("'")

errors = []
if values.get("FLASK_ENV") != "production":
    errors.append("FLASK_ENV must be 'production'")
if values.get("DATA_BACKEND") != "dynamodb":
    errors.append("DATA_BACKEND must be 'dynamodb'")
if values.get("NOTIFICATION_BACKEND") != "sns":
    errors.append("NOTIFICATION_BACKEND must be 'sns'")
if not values.get("AWS_REGION"):
    errors.append("AWS_REGION is required (expected ap-south-1)")
if not values.get("DYNAMODB_TABLE_PREFIX"):
    errors.append("DYNAMODB_TABLE_PREFIX is required (expected nextgen_food_)")
arn = values.get("SNS_ORDER_TOPIC_ARN", "")
if not arn.startswith("arn:aws:sns:"):
    errors.append("SNS_ORDER_TOPIC_ARN must be a valid arn:aws:sns:... ARN")
if values.get("SEED_DEMO_DATA", "false").lower() != "false":
    errors.append("SEED_DEMO_DATA must be 'false' in production")
for key in ("SECRET_KEY", "JWT_SECRET_KEY"):
    if len(values.get(key, "")) < 32:
        errors.append(f"{key} must be set and at least 32 characters")

if errors:
    for e in errors:
        print(f"ERROR: .env validation failed: {e}", file=sys.stderr)
    sys.exit(1)
print("Production .env validation passed (secrets not printed).")
PYEOF

echo "2/8 Ensuring required system packages (nginx, python3, curl) via dnf..."
MISSING_PKGS=()
command -v nginx >/dev/null 2>&1 || MISSING_PKGS+=(nginx)
command -v python3 >/dev/null 2>&1 || MISSING_PKGS+=(python3)
command -v curl >/dev/null 2>&1 || MISSING_PKGS+=(curl)
if [ "${#MISSING_PKGS[@]}" -gt 0 ]; then
  sudo dnf install -y "${MISSING_PKGS[@]}"
fi

echo "3/8 Preparing Python virtual environment (memory-safe, --no-cache-dir)..."
if [ ! -d "$APP_ROOT/venv" ]; then
  python3 -m venv "$APP_ROOT/venv"
fi
"$APP_ROOT/venv/bin/pip" install --no-cache-dir --upgrade pip
"$APP_ROOT/venv/bin/pip" install --no-cache-dir -r "$BACKEND_DIR/requirements.txt"

echo "4/8 Verifying pre-built React frontend (skipping Node.js / npm build on EC2)..."
IMAGE_COUNT=0
if [ -d "$FRONTEND_DIST/images" ]; then
  IMAGE_COUNT=$(find "$FRONTEND_DIST/images" -type f | wc -l | tr -d ' ')
fi
echo "Found $FRONTEND_DIST/index.html and $IMAGE_COUNT static image files."

echo "5/8 Configuring log directory and filesystem permissions for ec2-user:nginx..."
sudo mkdir -p "$LOG_DIR"
sudo chown -R ec2-user:nginx "$LOG_DIR"
sudo chmod 775 "$LOG_DIR"
# Ensure nginx can traverse directories and read frontend/dist static files
sudo chmod 755 "$APP_ROOT" "$APP_ROOT/Flask Backend & React UI Source Code" "$FRONTEND_DIR" "$FRONTEND_DIST"
sudo find "$FRONTEND_DIST" -type d -exec chmod 755 {} +
sudo find "$FRONTEND_DIST" -type f -exec chmod 644 {} +

echo "6/8 Installing systemd unit and Amazon Linux 2023 Nginx config (/etc/nginx/conf.d/)..."
sudo cp "$DEPLOY_DIR/nextgen-food.service" "$SYSTEMD_DEST"
sudo cp "$DEPLOY_DIR/nginx.nextgen-food.conf" "$NGINX_CONF_DEST"
sudo chmod 644 "$SYSTEMD_DEST" "$NGINX_CONF_DEST"

# On Amazon Linux 2023, /etc/nginx/nginx.conf ships with an inline default_server block on port 80
# that conflicts with /etc/nginx/conf.d/nextgen-food.conf. Disable it safely once (with backup).
if sudo grep -qE '^\s*listen\s+(\[::\]:)?80\s+default_server' /etc/nginx/nginx.conf; then
  if [ ! -f /etc/nginx/nginx.conf.orig.bak ]; then
    sudo cp /etc/nginx/nginx.conf /etc/nginx/nginx.conf.orig.bak
  fi
  sudo python3 - <<'PYEOF'
from pathlib import Path
import re

p = Path("/etc/nginx/nginx.conf")
text = p.read_text(encoding="utf-8")
# Comment out the stock inline `server { ... }` block listening on 80 inside http {}
lines = text.splitlines(keepends=True)
out = []
in_default_server = False
brace_depth = 0
for line in lines:
    if not in_default_server and re.match(r"^\s*server\s*\{\s*$", line):
        in_default_server = True
        brace_depth = line.count("{") - line.count("}")
        out.append("# [disabled by nextgen-food deploy.sh] " + line)
        continue
    if in_default_server:
        brace_depth += line.count("{") - line.count("}")
        out.append("# [disabled by nextgen-food deploy.sh] " + line)
        if brace_depth <= 0:
            in_default_server = False
        continue
    out.append(line)
p.write_text("".join(out), encoding="utf-8")
print("Disabled stock inline server block in /etc/nginx/nginx.conf (backup at /etc/nginx/nginx.conf.orig.bak).")
PYEOF
fi

echo "7/8 Validating Nginx syntax and starting services..."
if ! sudo nginx -t; then
  echo "ERROR: Nginx configuration test failed." >&2
  exit 1
fi
sudo systemctl daemon-reload
sudo systemctl enable nextgen-food nginx
if ! sudo systemctl restart nextgen-food; then
  echo "ERROR: Failed to restart nextgen-food service." >&2
  print_diagnostics
  exit 1
fi
sudo systemctl reload nginx || sudo systemctl restart nginx

echo "8/8 Verifying health endpoint through Nginx (http://127.0.0.1/api/health)..."
HEALTH_OK=0
for i in $(seq 1 12); do
  if BODY=$(curl -fsS http://127.0.0.1/api/health 2>/dev/null); then
    echo "$BODY"
    HEALTH_OK=1
    break
  fi
  sleep 2
done
if [ "$HEALTH_OK" -ne 1 ]; then
  echo "ERROR: Health check failed through Nginx after waiting for Gunicorn." >&2
  print_diagnostics
  exit 1
fi
echo "Deployment verified locally via Nginx -> Gunicorn (127.0.0.1:5000) -> Flask."
