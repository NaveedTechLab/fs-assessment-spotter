"""WSGI entry point shared by the two stateless Vercel functions."""
import os
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
if os.environ.get("VERCEL"):
    # No sessions, signed URLs or persistent tokens in this API.
    # Set a shared DJANGO_SECRET_KEY before introducing any of those features.
    os.environ.setdefault("DJANGO_SECRET_KEY", secrets.token_urlsafe(64))
    hosts = [os.getenv(key) for key in (
        "VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL"
    )]
    hosts.append("fs-assessment-spotter.vercel.app")
    os.environ.setdefault("ALLOWED_HOSTS", ",".join(filter(None, hosts)))

from config.wsgi import application as app
