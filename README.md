# Agent Experiments

## Local setup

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
