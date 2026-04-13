# Offline Retail Middle Platform API

A localized offline-first FastAPI backend designed mapped to ACID SQL constraints.

## Environment Setup

Before starting the containers, securely define your environment variables by replicating the example file:

```bash
cp .env.example .env
```
Ensure `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB` are properly configured inside `.env`. The `.env` file is intentionally excluded from version control for security.

## Docker Setup

To run the application via Docker Compose (includes API and PostgreSQL database):

```bash
docker-compose up --build
```
The API will be available at http://localhost:8000.

## Test Setup

Tests are isolated inside the Docker container mapped against the database. 

To execute the test suite (validates Authentication limits & locks natively):

```bash
bash run_tests.sh
```
This runs `pytest` within the containerized ecosystem gracefully.
