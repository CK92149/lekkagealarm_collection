# LekkageAlarm Collector Backend & Web UI

Django-based backend, API, and web dashboard for collecting leak sensor events from the LekkageAlarm Home Assistant integration.

## Features
- Pairing workflow for Home Assistant clients using one-time codes.
- Token-authenticated API endpoints for pairing, event ingestion, and heartbeats.
- Web UI (Bootstrap + DataTables) for viewing events, managing devices, and generating pairing codes.
- CSV export for sensor history.
- Docker + Docker Compose setup with PostgreSQL.

## Prerequisites
- Docker and Docker Compose installed.
- A host reachable from your Tailscale network.
- Python tooling (optional) if running locally without Docker.

## Quick start (Docker)
1. Copy the sample env file and update secrets:
   ```bash
   cp .env.sample .env
   ```
2. Build and start the stack:
   ```bash
   docker-compose up --build -d
   ```
3. Run migrations and create a superuser:
   ```bash
   docker-compose exec web python manage.py migrate
   docker-compose exec web python manage.py createsuperuser
   docker-compose exec web python manage.py collectstatic --noinput
   ```
4. Open the app at `http://<tailscale-ip>:8000/`, log in with your user, and generate a pairing code from **Devices & Integrations**.
5. Use that pairing code in the LekkageAlarm Home Assistant integration to pair the client.

## Environment variables
See `.env.sample` for all variables. Key settings:
- `SECRET_KEY`: Django secret key.
- `DEBUG`: `True`/`False`.
- `ALLOWED_HOSTS`: Comma-separated hostnames or `*` for tailnet-only access.
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`: PostgreSQL configuration.

If `DB_NAME` is omitted, the project falls back to SQLite for local development.

## API endpoints
- `POST /api/pair` — body `{ "code": "XXXX", "device_name": "optional" }` returns `token` and `integration_id`.
- `POST /api/event` — token header `Authorization: Token <token>`; body includes `device_id`/`sensor_id`, `state`, optional `timestamp`, `data`.
- `POST /api/heartbeat` — token header; updates `last_heartbeat`.
- `GET /api/devices` and `GET /api/events` — session-authenticated JSON lists for the logged-in user.

## Web UI
- Dashboard shows the 200 most recent events with search/sort via DataTables.
- Devices page lists integrations and devices, allows renaming/enabling devices, and generates pairing codes.
- CSV export available at `/export/events.csv` (requires login).

## Development tips
- Install dependencies locally: `pip install -r requirements.txt`.
- Run checks and migrations:
  ```bash
  python manage.py migrate
  python manage.py runserver
  ```
- Static files are served via WhiteNoise; run `python manage.py collectstatic` in production builds.

## Security notes
- Pairing codes expire after one hour and can be used once.
- Integration tokens are long, random strings stored per integration and required for all API calls after pairing.
- Keep `.env` out of version control and rotate credentials regularly.
