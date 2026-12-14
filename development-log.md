# Development log

## Milestone 1: Initial setup

- **Date:** 2026-12-14
- **Work completed:** Project structure, pinned dependencies, placeholder
  configuration, README and a health endpoint with one test.
- **Key decision:** An application factory (`create_app`) separates building the
  app from running it, so tests can create their own instance.
- **Sources:** Cloud Computing teaching repository (warestack/cc), Week 3
  testing activity and Week 4 authentication project (dependency versions).
- **Commits:** [62eb6c7](https://github.com/ffaiz01/AssignmentProject/commit/62eb6c7)
- **Assistance:** Claude Code (Anthropic) was used to generate the initial
  project structure, health endpoint, test and documentation drafts.

## Milestone 2: Application development

- **Date:** 2026-12-14
- **Work completed:** Data models, registration and login, JWT protection, posts,
  reactions, comments, expiry and most-active ranking.
- **Key decisions:** Status is calculated per request, so no background job is
  needed. A unique constraint with an upsert keeps one reaction per user and
  post. Timestamps are stored in UTC because SQLite does not keep timezones.
- **Sources:** Teaching repository Weeks 3, 4 and 6; assignment brief.
- **Commits:** [19b9047](https://github.com/ffaiz01/AssignmentProject/commit/19b9047)
- **Assistance:** Claude Code (Anthropic) was used to generate the application code.

## Milestone 3: Automated testing

- **Date:** 2026-12-14
- **Work completed:** 31 unit tests and 141 API tests, all passing. They cover
  TC01 to TC20 and the additional cases; see [docs/test-matrix.md](docs/test-matrix.md)
  and [docs/pytest-output.txt](docs/pytest-output.txt).
- **Problem found:** A bare Unix number was accepted as an expiry time although
  it states no timezone. The app now rejects it with 422.
- **Not tested:** simultaneous requests and maximum text lengths.
- **Commits:** [e122528](https://github.com/ffaiz01/AssignmentProject/commit/e122528)
- **Assistance:** Claude Code (Anthropic) was used to generate the tests and the fix.

## Milestone 4: Containerisation

- **Date:** 2026-12-14
- **Work completed:** Dockerfile, build exclusions and run instructions. The image
  was built and run locally with Docker Desktop, and a stored post was still
  readable after the container was replaced using the same named volume.
- **Key decision:** The container runs as a non-root user that owns `/data`.
- **Published:** `fareehafaiz/piazza-api:1.0.0` on Docker Hub, 2026-12-14.
- **Still to do:** run on the GCP VM.
- **Commits:** [8b870ff](https://github.com/ffaiz01/AssignmentProject/commit/8b870ff)
- **Assistance:** Claude Code (Anthropic) was used to generate these files.

## Milestone 5: Kubernetes deployment

- **Date:** 2026-12-14 (manifests only)
- **Work completed:** ConfigMap, PersistentVolumeClaim, Deployment and
  LoadBalancer Service manifests. They have not been applied to a cluster yet.
- **Key decision:** One replica with the `Recreate` strategy, because only one
  Pod should use the SQLite file at a time.
- **Still to do:** deploy to GKE, replace the Pod, update to 1.1.0, collect
  evidence and clean up.
- **Commits:** [ea72f5d](https://github.com/ffaiz01/AssignmentProject/commit/ea72f5d)
- **Assistance:** Claude Code (Anthropic) was used to generate the manifests.
