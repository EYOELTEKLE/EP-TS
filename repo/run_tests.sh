#!/bin/bash
echo "Starting test database explicitly to run tests..."
docker-compose up -d db

echo "Waiting for PostgreSQL engine..."
sleep 3

echo "Running Pytest test suite inside API container..."
docker-compose run --rm -e TEST_MODE=true api pytest tests/ -v
