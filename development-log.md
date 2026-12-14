# Development log

## Milestone 1: Initial setup

- **Date:** 2026-12-14
- **Work completed:** Project structure, pinned dependencies, placeholder
  configuration, README and a health endpoint with one test.
- **Key decision:** An application factory (`create_app`) separates building the
  app from running it, so tests can create their own instance.
- **Commits:** to be added after the first push.
- **Sources:** Cloud Computing teaching repository (warestack/cc), Week 3
  testing activity and Week 4 authentication project (dependency versions).
- **Assistance:** Claude Code (Anthropic) was used to generate the initial
  project structure, health endpoint, test and documentation drafts.

## Milestone 2: Application development

- **Date:** 2026-12-14
- **Work completed:** Data models, registration and login, JWT protection, posts,
  reactions, comments, expiry and most-active ranking.
- **Key decisions:** Status is calculated per request, so no background job is
  needed. A unique constraint with an upsert keeps one reaction per user and
  post. Timestamps are stored in UTC because SQLite does not keep timezones.
- **Commits:** to be added after the push.
- **Sources:** Teaching repository Weeks 3, 4 and 6; assignment brief.
- **Assistance:** Claude Code (Anthropic) was used to generate the application code.
