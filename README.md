# Piazza API

Piazza is a discussion platform backend. Registered users publish posts by
topic (Politics, Health, Sport, Tech), react to them and comment. Posts expire;
expired posts stay readable but accept no further interactions.

**Technologies:** Python, FastAPI, Pydantic, SQLAlchemy, SQLite, JWT, pytest,
Docker, Google Kubernetes Engine.

## Prerequisites

- Python 3.12 or later and Git
- Docker, to build or run the container
- A Docker Hub account, a Google Cloud project, `gcloud` and `kubectl`, for deployment only

## Install

Run from the repository root.

PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

bash:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

`requirements.txt` holds the runtime dependencies; `requirements-dev.txt` adds
the testing tools.

## Configuration

| Variable | Required | Purpose | Example |
| --- | --- | --- | --- |
| `JWT_SECRET` | Yes | Token signing secret, at least 32 characters. The app does not start without it. | `replace-with-a-random-secret-of-at-least-32-characters` |
| `DATABASE_URL` | No | SQLite database location. Defaults to `piazza.db` in the current folder. | `sqlite:///./piazza.db` locally, `sqlite:////data/piazza.db` in containers |

`.env.example` lists the same placeholders. The app reads environment variables
and does not load `.env` files itself. Never commit real values.

## Run locally

PowerShell:

```powershell
$env:JWT_SECRET = python -c "import secrets; print(secrets.token_hex(32))"
$env:DATABASE_URL = "sqlite:///./piazza.db"
python -m uvicorn app.main:app --reload
```

bash:

```bash
export JWT_SECRET="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export DATABASE_URL="sqlite:///./piazza.db"
python -m uvicorn app.main:app --reload
```

A new secret invalidates earlier tokens, so log in again after generating one.
Tables are created at startup.

- API documentation: <http://127.0.0.1:8000/docs>
- Health check: <http://127.0.0.1:8000/health>

## Endpoints

All `/posts` and `/topics` endpoints need an `Authorization: Bearer <token>` header.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Status and application version |
| POST | `/auth/register` | Register with an email and password |
| POST | `/auth/login` | Log in and receive a bearer token |
| POST | `/posts` | Create a post |
| GET | `/posts` | Browse posts; optional `topic` and `status` (`Live` or `Expired`) filters |
| GET | `/posts/{post_id}` | Read one post |
| PUT | `/posts/{post_id}/reaction` | Set or switch a `like` or `dislike` |
| POST | `/posts/{post_id}/comments` | Add a comment |
| GET | `/topics/{topic}/most-active` | Most active live post for a topic |

## Run the tests

```bash
python -m pytest
```

The [test matrix](docs/test-matrix.md) maps requirements to tests.

## Docker

Set `JWT_SECRET` in the shell as shown above, then:

```bash
docker build -t piazza-api:1.0.0 .
docker run -d --name piazza -p 8000:8000 -e JWT_SECRET -e DATABASE_URL=sqlite:////data/piazza.db --mount type=volume,source=piazza-data,target=/data piazza-api:1.0.0
```

The database is stored in the `piazza-data` volume and survives container
replacement. To stop and remove the container, keeping the data:

```bash
docker stop piazza
docker rm piazza
```

Published image: [`fareehafaiz/piazza-api:1.0.0`](https://hub.docker.com/r/fareehafaiz/piazza-api/tags)
(`sha256:6882708c2267717a499031118c98cb6ce8f544a42fe35090a627da7625530a34`)

## Kubernetes

Connect `kubectl` to the cluster and run these commands in bash. Create the Secret once and reuse it for updates.

```bash
kubectl create secret generic piazza-secret --from-literal=JWT_SECRET="$(openssl rand -hex 32)"
kubectl apply -f k8s/
kubectl rollout status deployment/piazza
kubectl get service piazza
```

Clean up. This permanently deletes the stored data:

```bash
kubectl delete -f k8s/
kubectl delete secret piazza-secret
```

Then delete the cluster and check for leftover disks. The
[deployment guide](docs/deployment.md) covers this, the VM, Docker Hub, the
persistence checks and the update to a second version.
