# Spotter — Weather-aware truck routing

React dashboard and Django API implementing the supplied assessment. Includes three sample corridors, live OSRM route alternatives, Open-Meteo geocoding/forecast adapters, arrival-time checkpoints, load-sensitive risk, ranked recommendations, clickable geographic route visualization, 49-hour corridor heatmap, and JSON trip export.

![Spotter sample route comparison](docs/planner.png)

## Run locally

Requires Node 22.12+ and Python 3.11+.

```sh
npm ci
npm run build
python -m venv .venv
# Activate .venv using your shell
pip install -r backend/requirements.txt
```

Set `DEBUG=true`, then run `python backend/manage.py runserver`. Open http://127.0.0.1:8000. For frontend development run `npm run dev` alongside Django; Vite proxies `/api` to port 8000.

PowerShell: `$env:DEBUG='true'`. Production requires `DJANGO_SECRET_KEY` and `ALLOWED_HOSTS` (comma-separated hostnames).

`python backend/preview.py` is a dependency-free local QA adapter serving the same domain code and built UI. It is explicitly **not Django** and is not the production server.

## Tests

```sh
python -m unittest discover -s backend/tests -v
npm run build
```

## Correctness decisions

- Checkpoints include departure and destination, with 10/25/50-mile intermediate spacing. Provider annotation distances/durations are normalized to route totals. ETAs use cumulative segment durations.
- Wind uses continuous boundaries 25, 35, 45, 55 mph. Overlapping rain/snow boundaries use the more conservative category. Exactly 1 in/hr rain and 3 in/hr snow remain Severe; higher means No Travel.
- Strict load comparisons preserve 30,000 and 40,000 lb boundary behavior.
- Segment risk is the worse of its endpoint readings. Risk miles partition the entire route; average risk is distance weighted.
- No Travel routes are excluded. Rank remaining routes lexicographically by Severe miles, High miles, average risk, duration. All blocked returns no recommendation.
- Weather requests use UTC and metric precipitation. Rain plus showers converts mm to inches; snowfall converts cm to inches. Arrival uses the hourly interval ending at/after ETA. Missing values or unavailable forecast coverage fail explicitly.
- Heatmap samples a two-dimensional band around routes with 49 hourly frames. Slider changes corridor weather only; route risk remains tied to the original arrival times.
- Routing requests alternatives, then attempts distinct waypoint corridors. Fewer than three genuinely distinct returned routes are disclosed rather than duplicated.
- Bounded ten-minute provider cache, 20-second HTTP timeout, input size limits, finite numeric validation, and maximum checkpoint count.

## Limitations and delivery status

The default Chicago–Nashville sample is explicitly simulated, including its illustrative geometry. Live mode requires outbound internet and public-provider availability. OSRM driving does not enforce truck height, road load limits, traffic or rest periods. The sample map is illustrative and works offline. Live mode uses OpenStreetMap tiles with Web Mercator projection. Drag the map to pan, zoom with the controls, and use Fit routes to reset. Click a route or its card to see its checkpoints. Activate a checkpoint with Enter or use the table. The heatmap shows a sampled risk band, not radar. Its forecast starts at the current UTC hour.

## Verification

The local production build, Django system checks and 12 unit tests passed. Chrome exercised the Django app at 1366 and 390 pixels wide, including checkpoint inspection, route selection, zoom/reset, the 48-hour forecast and a 42,000 lb recalculation. Provider tests use synthetic OSRM and Open-Meteo payloads. The December 12, 2026 live check on Windows returned HTTP 200, three routes with 20, 19 and 21 checkpoints, all 49 forecast frames and a valid map tile. Repeat with python backend/check_live.py. Hosted checks and CI are separate.

For an online smoke test, select Live routing, enter Chicago, IL and Nashville, TN, use a departure one hour ahead, then compare. Check that the map tiles load, the reported origin and destination match, and the final checkpoint ETA agrees with the route card. If a provider fails, an error must appear and any prior results must remain labeled. A provider may return fewer than three unique routes.

## Deployment

The Dockerfile builds React and serves the app through Django/Gunicorn/WhiteNoise on one origin. Deploy it to a Docker-capable host with `DJANGO_SECRET_KEY`, `ALLOWED_HOSTS`, and optionally `PORT`. Set `SECURE_SSL_REDIRECT=true` behind a correctly configured HTTPS reverse proxy. Public API services have usage limits; provision suitable providers before production use.

For Render, create a Blueprint from render.yaml after pushing this repository. Django includes RENDER_EXTERNAL_HOSTNAME automatically. For a custom domain set ALLOWED_HOSTS without scheme or path. The blueprint generates a secret. Verify GET /api/health returns HTTP 200 and load the root page before sharing. No account credentials belong in this repository.

## Walkthrough outline (5–10 minutes)

1. Open the deployed app. Introduce the assignment and clearly identify sample mode (45 seconds).
2. Enter origin/destination, UTC departure, load and spacing; compare routes (1 minute).
3. Compare the western and central routes. Read the reason above the cards, then show the severe and high mileage, average score and ETA. Explain why a shorter trip can lose (1 minute).
4. Click checkpoints, inspect ETA/weather, change the 0–48-hour corridor slider (1 minute).
5. Change load to 42,000 lb and spacing to 10 miles. Compare again. Check No Travel exclusions and show the wind thresholds in Risk guide (1 minute).
6. Demonstrate live mode on a network-enabled host and discuss provider failures (1 minute).
7. Show pure risk/geometry modules and tests; explain threshold choices (1 minute).
8. Show deployment URL/repository and current limitations (45 seconds).

## Provider documentation

- https://project-osrm.org/docs/v5.24.0/api/
- https://open-meteo.com/en/docs
- https://open-meteo.com/en/docs/geocoding-api
