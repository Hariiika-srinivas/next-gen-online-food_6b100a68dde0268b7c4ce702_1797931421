"""Gunicorn production WSGI configuration for Next-Gen Online Food Flask API.

Tuned for AWS EC2 t3.micro (1 GB RAM) on Amazon Linux 2023:
- Single sync worker to stay well within 1 GB RAM alongside Nginx.
- Binds strictly to loopback (127.0.0.1:5000) behind Nginx so port 5000 is never public.
- Periodic worker recycling prevents gradual memory growth over long uptimes.
"""

import os

bind = os.getenv("GUNICORN_BIND", "127.0.0.1:5000")
workers = int(os.getenv("GUNICORN_WORKERS", "1"))
worker_class = "sync"
timeout = 60
graceful_timeout = 30
keepalive = 5
max_requests = 500
max_requests_jitter = 50

accesslog = "/var/log/nextgen-food/access.log"
errorlog = "/var/log/nextgen-food/error.log"
loglevel = os.getenv("GUNICORN_LOG_LEVEL", "info")
capture_output = True
proc_name = "nextgen-food-api"
