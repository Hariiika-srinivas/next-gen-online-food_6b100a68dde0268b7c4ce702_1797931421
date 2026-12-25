"""Gunicorn production WSGI configuration for Next-Gen Online Food Flask API.

Binds strictly to loopback (127.0.0.1:5000) behind Nginx so the Flask process
is never exposed directly to the public internet.
"""

import os

bind = os.getenv("GUNICORN_BIND", "127.0.0.1:5000")
workers = int(os.getenv("GUNICORN_WORKERS", "2"))
worker_class = "sync"
timeout = 60
keepalive = 5
accesslog = "/var/log/nextgen-food/access.log"
errorlog = "/var/log/nextgen-food/error.log"
loglevel = os.getenv("GUNICORN_LOG_LEVEL", "info")
proc_name = "nextgen-food-api"
