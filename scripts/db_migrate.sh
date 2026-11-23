#!/bin/bash
echo "Running Alembic migrations..."
docker-compose exec backend alembic upgrade head
