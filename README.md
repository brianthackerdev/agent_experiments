# Agent Experiments

## Local setup

Clone the repository and enter the project folder:

```bash
git clone https://github.com/brianthackerdev/agent_experiments.git
cd agent_experiments
```

From the project root, use Python 3.10 or newer to create a virtual environment:

```bash
python3 -m venv .venv
```

Activate it on macOS or Linux:

```bash
source .venv/bin/activate
```

Install the pinned dependencies:

```bash
python -m pip install -r requirements.txt
```

Verify that the development application factory loads:

```bash
flask --app "app:create_app('dev')" routes
```

The command should finish without errors and list Flask's built-in static route.
The main blueprint has no application routes yet.

### Run the development server

With the virtual environment active, start the development app:

```bash
flask --app "app:create_app('dev')" run --port 5004
```

The server listens at `http://127.0.0.1:5004`. There are no application routes
yet, so a request to `/` currently returns 404. Stop the server with Ctrl+C.

## Environment variables

Before running the app, copy the example file to your local configuration:

```bash
cp .env.example .env
```

Replace the placeholders in `.env` with values for your environment:

- `JWT_SECRET` is the signing secret for JWT authentication. Use a strong random
  value and keep it private; authentication routes have not been added yet.
- `DATABASE_URL` tells SQLAlchemy which database to connect to. For local
  development, `sqlite:///dev.db` stores the database under Flask's `instance/`
  folder. A connection URL can include credentials, so treat real URLs as
  sensitive. Development falls back to this SQLite URL when the variable is
  missing; test and production require an explicit URL. Supply a separate test
  database when selecting the test configuration.
- `APP_LABEL` is a non-secret application label. A value such as
  `Agent Experiments Local` is safe to share; it defaults to `Agent Experiments`.

The app loads the project-root `.env` before loading its config classes. Restart
it after editing these values. Existing shell environment variables take
precedence over `.env` values.

Keep `.env` local: it is listed in `.gitignore` and must never be committed.
Commit `.env.example` with placeholders so other developers know which settings
are available without receiving your secrets.

## Database migrations

Flask-Migrate is initialized in the application factory, but this project does
not have models, a `migrations/` folder, or migration revisions yet. There is
nothing to apply right now; do not run the upgrade command at this stage.

Once migration history has been created and committed, it will live in the
project-root `migrations/` folder. From the project root, with your virtual
environment active and `.env` configured, apply those migrations in development
with:

```bash
flask --app "app:create_app('dev')" db upgrade
```

This command targets this project's `dev` configuration and its configured
database. Developers cloning the project will apply the committed migration
history rather than initialize a new migration directory themselves.
