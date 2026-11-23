#!/bin/bash
set -e

echo "=== Docker Verify Script ==="

echo "1. Verify Frontend Accessibility..."
curl -s -o /dev/null -w "%{http_code}" http://localhost:3000 | grep -q "200"
echo "Frontend OK"

echo "2. Verify Backend Accessibility (from Frontend container)..."
docker compose exec frontend sh -c "wget -qO- http://backend:8000/health"
echo -e "\nBackend via Frontend OK"

echo "3. Verify Backend -> PostgreSQL connectivity..."
docker compose exec backend python -c "from app.db.session import SessionLocal; from sqlalchemy import text; db=SessionLocal(); db.execute(text('SELECT 1')); print('DB Connectivity OK')"

echo "4. Running Alembic migrations and checking state..."
docker compose exec backend alembic upgrade head
docker compose exec backend alembic current
docker compose exec backend alembic heads
docker compose exec backend alembic history

echo "5. Verifying Database Schema via psql..."
docker compose exec db psql -U postgres -d couponmart -c "\dt"

echo "=== All Docker Verifications Passed ==="
