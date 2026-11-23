# CouponMart Architecture

## Overview
CouponMart is a secure marketplace for buying and selling unused coupons/rewards. It employs a modular monolith architecture, designed to be scalable and secure.

## Tech Stack
- **Frontend**: Next.js, React, TypeScript, Tailwind CSS
- **Backend**: FastAPI, Python
- **Database**: PostgreSQL (Neon)
- **ORM**: SQLAlchemy 2.0
- **Migrations**: Alembic
- **Deployment**: Docker, Vercel (Frontend), Render (Backend)

## Core Principles
1. **Security**: Reward credentials are encrypted at rest. The platform must never expose credentials unnecessarily.
2. **Modular Monolith**: Business logic is separated into specific modules (`auth`, `rewards`, `marketplace`, `redemption`, etc.) allowing for future extraction into microservices if needed.
3. **Backend is Source of Truth**: The frontend is never trusted for authorization, pricing, or state logic.

## Directory Structure
- `frontend/`: Next.js application, organized by features.
- `backend/`: FastAPI application, with business logic inside `app/services/` and `app/modules/`.
- `docs/`: Documentation.
- `scripts/`: Development and deployment scripts.

## Database
- PostgreSQL is the primary store.
- Schema migrations are handled strictly through Alembic.
