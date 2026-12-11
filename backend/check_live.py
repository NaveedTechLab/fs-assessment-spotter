"""Run from the project root with .venv\u005cScripts\u005cpython backend/check_live.py."""
import os
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen

os.environ.setdefault("DEBUG", "true")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()

from django.test import Client
from domain import providers

original = providers.fetch

def logged_fetch(url):
    host = url.split("/")[2]
    try:
        result = original(url)
    except providers.ProviderError as exc:
        print("FAIL", host, exc.__cause__ or exc)
        raise
    print("OK", host)
    return result

providers.fetch = logged_fetch
trip = dict(origin="Chicago, IL", destination="Nashville, TN", load=28000,
            mode="live", interval=25,
            departure=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat())
response = Client(HTTP_HOST="localhost").post("/api/plan", trip, content_type="application/json")
data = response.json()
routes = data.get("routes", [])
cells = data.get("corridor", [])
print("Django HTTP", response.status_code, data.get("error", ""))
print("Routes:", len(routes), "Recommended:", data.get("recommendedId"))
for route in routes:
    print(route["name"], len(route["checkpoints"]), "checkpoints", route["arrival"])
forecast_ok = bool(cells) and all(len(c["hours"]) == 49 for c in cells)
print("49-hour coverage:", forecast_ok)
for warning in data.get("warnings", []):
    print(warning)
tile_ok = False
try:
    req = Request("https://tile.openstreetmap.org/6/16/23.png", headers={"User-Agent":"SpotterAssessment/1.0 (local map check)"})
    with urlopen(req, timeout=12) as tile:
        tile_ok = tile.read(8) == bytes.fromhex("89504e470d0a1a0a")
    print("Map tile PNG:", tile_ok)
except OSError as exc:
    print("Map tile failed:", exc)
passed = response.status_code == 200 and len(routes) == 3 and forecast_ok and tile_ok
print("LIVE CHECK:", "PASS" if passed else "INCOMPLETE")
raise SystemExit(0 if passed else 1)
