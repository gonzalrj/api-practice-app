# API Practice (ready-to-run)

This is a practice API built with FastAPI + SQLModel with JWT auth example and Docker.

## Features
- Users, Products, Orders (CRUD & realistic responses)
- Header-based API Key auth + JWT login/token example
- File upload (CSV bulk product import)
- Rate limiting (in-memory example)
- OpenAPI docs at `/docs`

## Run with Docker

1. Build & run:
```bash
docker compose up --build
```
2. Access documentation via http://localhost:8000/docs#/
3. When container has already been built,
just start service when needed:
```bash
docker compose up
```
