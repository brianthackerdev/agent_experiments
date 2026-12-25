# Agent Experiments

A Flask API for authenticated users to record AI agent experiment runs.
Users own their runs; the API supports registration, JWT login, profile reads
and email updates, owner-only run CRUD, bounded pagination, and an admin check.

## Clone

```bash
git clone https://github.com/brianthackerdev/agent_experiments.git
cd agent_experiments
```

## Run with Docker Compose

### Prerequisites and environment

Install Docker with the Compose plugin and start the Docker engine. On macOS
with this Colima profile, use `colima start workboots-phase1`. Verify:

```bash
docker info
docker compose version
cp .env.example .env
```

Edit `.env` before starting. Replace the sample PostgreSQL password and JWT
secret with strong random values. Keep PostgreSQL credentials consistent with
`DATABASE_URL`; URL-encode special characters in its username and password.

- `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`: initialize PostgreSQL.
- `DATABASE_URL`: use `postgresql+psycopg://<user>:<encoded-password>@db:5432/<database>`
  for Compose. `db` is the database service name, not your laptop's localhost.
- `JWT_SECRET`: private JWT signing secret, required by every app configuration.
- `WEB_PORT`: optional published host port, default `5004`.
- `APP_LABEL`: optional, non-secret application label.

`.env` is ignored by Git and excluded from the image. Commit only safe examples.
Changing PostgreSQL initialization variables does not change credentials in an
already-initialized volume.

### Build, start, and migrate

```bash
docker compose up --build -d --wait
docker compose exec -T web flask --app "app:create_app('prod')" db upgrade
docker compose ps
```

Compose starts PostgreSQL 16 with a health check, then starts Gunicorn using
`create_app('prod')`. Container port 8000 is published on host port 5004 by
default. Startup readiness does not replace the migration step. Migration
history lives in `migrations/`; apply it rather than running `db init` again.

### Verify health, authentication, and a run

These commands assume the default host port. Use a fresh synthetic account
email if the example account already exists. The sample password is for local
testing only.

```bash
curl -i http://127.0.0.1:5004/health

curl -i http://127.0.0.1:5004/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"compose-demo@example.invalid","password":"Synthetic local test password!"}'

curl -sS http://127.0.0.1:5004/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"compose-demo@example.invalid","password":"Synthetic local test password!"}'
```

Expect health 200 with `{"status":"ok"}`, registration 201 with public user
fields, and login 200 with `access_token`. Copy the token without committing it:

```bash
TOKEN='<access_token from login>'

curl -i -X POST http://127.0.0.1:5004/runs \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"task":"Verify persistence","prompt":"Keep this run across a Compose restart."}'
```

Expect 201 with the run and its server-assigned owner. Save the returned ID:

```bash
RUN_ID='<id from create response>'
curl -i "http://127.0.0.1:5004/runs/$RUN_ID" \
  -H "Authorization: Bearer $TOKEN"
curl -i 'http://127.0.0.1:5004/runs?page=1&per_page=20' \
  -H "Authorization: Bearer $TOKEN"
```

The detail read returns 200; list returns owner-scoped `items` and
`page`, `per_page`, `total`, `pages` metadata. Maximum page size is 50.

### Verify persistence

```bash
docker compose down
docker compose up --build -d --wait
```

Log in with the same account again, update `TOKEN` with the returned JWT, and
repeat `GET /runs/$RUN_ID`. Expect the same stored run. The named
`postgres_data` volume preserves database files when containers are replaced.
**Do not run `docker compose down -v` unless you intend to delete the database
volume and its data.**

For troubleshooting:

```bash
docker compose logs --tail=50 web db
```

## Local Python setup (SQLite alternative)

Use Python 3.13, matching the container and the verified development environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Configure a private `JWT_SECRET` in `.env`. For this host-run alternative,
change `DATABASE_URL` to `sqlite:///dev.db` (stored under `instance/`) rather
than using Compose's `db` hostname. Test and production require an explicit
URL; development has a SQLite fallback if the variable is absent. Use an
isolated database URL for tests.

```bash
flask --app "app:create_app('dev')" db upgrade
flask --app "app:create_app('dev')" routes
flask --app "app:create_app('dev')" run --port 5004
```

Stop Compose's web service before binding the same host port locally. Stop the
local development server with Ctrl+C. Existing shell environment variables take
precedence over `.env`; restart the app after changing config. The route map
includes health, auth/profile, admin ping, and run CRUD. The root `/` has no
application route and returns the JSON routing 404.
