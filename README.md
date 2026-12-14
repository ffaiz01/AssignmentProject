# Piazza API

Piazza is a discussion platform backend. Registered users publish posts by
topic (Politics, Health, Sport, Tech), react to them and comment. Posts expire;
expired posts stay readable but accept no further interactions.

**Technologies:** Python, FastAPI, Pydantic, SQLAlchemy, SQLite, JWT, pytest,
Docker, Google Kubernetes Engine.

**Status:** initial setup. Only `GET /health` is available so far.

## Prerequisites

- Python 3.12 or later
- Git

## Install

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

`requirements.txt` holds the runtime dependencies; `requirements-dev.txt` adds
the testing tools.

## Configuration

These variables will be read once storage and authentication are added.
`.env.example` contains placeholders; never commit real values.

| Variable | Purpose | Example |
| --- | --- | --- |
| `DATABASE_URL` | SQLite database location | `sqlite:///./piazza.db` |
| `JWT_SECRET` | Token signing secret, at least 32 characters | placeholder only |

## Run locally

```bash
python -m uvicorn app.main:app --reload
```

- Health check: <http://127.0.0.1:8000/health>
- API documentation: <http://127.0.0.1:8000/docs>

## Run the tests

```bash
python -m pytest
```

## Docker and Kubernetes

Instructions will be added at the containerisation and deployment milestones.
