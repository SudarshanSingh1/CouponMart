<p align="center">
  <img src="frontend/public/CouponMart Shopping Logo.png" alt="CouponMart" width="320" />
</p>

<h1 align="center">CouponMart</h1>
<h3 align="center">Turn unused coupons into value.</h3>

<p align="center">
  CouponMart is a marketplace concept where users can discover, buy, and list eligible unused
  coupons and rewards. The platform aims to connect people who have rewards they don't need with
  buyers who can make use of them — creating value on both sides of the transaction.
</p>

---

## Table of Contents

- [About](#about)
- [Problem Statement](#problem-statement)
- [Product Goals](#product-goals)
- [Current Project Status](#current-project-status)
- [System Architecture](#system-architecture)
- [Technology Stack](#technology-stack)
- [Repository Structure](#repository-structure)
- [Getting Started](#getting-started)
- [Environment Variables](#environment-variables)
- [Database and Migrations](#database-and-migrations)
- [API Documentation](#api-documentation)
- [Authentication](#authentication)
- [Security and Privacy](#security-and-privacy)
- [Roadmap](#roadmap)
- [Development Standards](#development-standards)
- [Testing and Verification](#testing-and-verification)
- [Contributing](#contributing)
- [Deployment](#deployment)
- [License](#license)

---

## About

CouponMart provides a structured marketplace for transferable unused coupons and rewards. The intended user journey is:

1. A user holds an unused reward or coupon they cannot use.
2. The user applies to list it on CouponMart.
3. Eligible listings are reviewed and published to the marketplace.
4. Buyers browse available rewards and discover relevant deals.
5. Buyers initiate a purchase or redemption workflow.
6. The platform facilitates the ownership transfer securely.

The product vision includes merchant-verified redemptions, secure credential handling, and trust mechanisms for both sides of the market. These capabilities are planned for future stages and are not yet implemented.

---

## Problem Statement

Unused rewards and coupons are a common and silent form of waste. Users accumulate loyalty points, gift vouchers, and promotional codes that expire without being redeemed. At the same time, other users are actively looking for discounts they cannot easily find.

The specific problems CouponMart aims to address:

- Eligible rewards that go unused due to lack of a suitable buyer or marketplace.
- No structured, trusted platform where users can safely list and sell transferable coupons.
- Buyers unable to access relevant discounts in a reliable, discoverable way.
- Risk of coupon fraud in informal peer-to-peer transactions.

---

## Product Goals

| Goal | Status |
|---|---|
| A discoverable marketplace for eligible rewards | Planned |
| Structured seller listing and submission process | Planned |
| Transparent reward information and pricing | Planned |
| Secure ownership and credential handling | Planned |
| Trusted buyer and seller profiles | Planned |
| Authorized redemption workflow with merchant verification | Planned |
| Responsible payment settlement and seller payouts | Planned |
| Fraud prevention and compliance mechanisms | Planned |

---

## Current Project Status

> **Stage 1 — Foundation.** The repository is in its initial build phase. Infrastructure, frontend shell, and backend skeleton are in place. No marketplace, authentication, or business logic is fully operational.

| Area | Status | Notes |
|---|---|---|
| Landing page | Implemented | Full marketing page with hero, categories, deals, how-it-works, seller CTA, and footer sections. Static content only — no live data. |
| Login UI | Implemented | Login page with email/password form, Google sign-in button, password visibility toggle, client-side validation, and accessible error states. |
| Registration UI | Implemented | Registration page with full name, email, password fields, Google sign-in option, client-side validation, and accessible error states. |
| Backend authentication endpoints | Not implemented | `/api/v1/auth/login` and `/api/v1/auth/register` routes are referenced by the frontend service but do not exist on the backend. Submitting credentials returns a 404. |
| Google OAuth | Not implemented | Configuration variables (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`) are defined but OAuth routes are not implemented in the backend. The frontend displays a notice when the client ID is unconfigured. |
| Session management / JWT | Not implemented | `security.py` contains placeholder functions only. No token issuance or validation exists. |
| Password hashing | Not implemented | `security.py` contains a stub that appends the string `"hash"` — not production-safe. |
| User profiles | Not implemented | The `users` table schema is provisioned; no profile endpoints exist. |
| Seller onboarding | Not implemented | — |
| Seller verification / KYC | Not implemented | Approach is under review; no implementation started. |
| Reward listing | Not implemented | — |
| Marketplace and browse | Not implemented | Deal cards and category sections on the landing page are static UI only. |
| Reward validation | Not implemented | — |
| Payment integration | Not implemented | — |
| Admin review | Not implemented | — |
| API beyond health check | Not implemented | The only functional API endpoint is `GET /health`. |
| Production deployment | Not configured | Local Docker Compose environment only. No CI/CD, Vercel, Render, or cloud deployment is configured. |

---

## System Architecture

CouponMart uses a standard client-server architecture with a containerized local development environment.

```mermaid
flowchart LR
    Browser["Browser\n(Next.js App)"]
    Frontend["Frontend Container\nNext.js :3000"]
    Backend["Backend Container\nFastAPI :8000"]
    DB["Database Container\nPostgreSQL :5432"]

    Browser --> Frontend
    Frontend --> Backend
    Backend --> DB
```

**Design principles (from `docs/architecture.md`):**

- **Backend is the source of truth.** The frontend is never trusted for authorization, pricing, or state decisions.
- **Modular structure.** Business logic is separated into distinct modules (`auth`, `rewards`, `marketplace`, `redemption`) in the backend, intended to be independently testable and potentially extracted in future.
- **Security by design.** Reward credentials are intended to be encrypted at rest. The platform must never expose sensitive credential information through the API or frontend.

---

## Technology Stack

| Layer | Technology | Version | Responsibility |
|---|---|---|---|
| Frontend framework | Next.js | 16.4.6 | Server-side rendering, routing, page composition |
| UI library | React | 19.3.0 | Component model and reactivity |
| Language (frontend) | TypeScript | 5.x | Static typing across the frontend codebase |
| Styling | Tailwind CSS | 4.x | Utility-first styling with Turbopack integration |
| HTTP client | Axios | 1.x | Frontend API requests to backend |
| Backend framework | FastAPI | latest | REST API, request routing, OpenAPI generation |
| Language (backend) | Python | 3.13 | Backend business logic and data layer |
| ORM | SQLAlchemy | 2.x | Database session management and model mapping |
| Migrations | Alembic | latest | Schema versioning and migration management |
| Validation | Pydantic / pydantic-settings | v2 | Request validation and settings management |
| Database | PostgreSQL | 15 | Primary data store |
| Database driver | psycopg (v3) | latest | Async-compatible PostgreSQL driver |
| Containerization | Docker + Docker Compose | — | Local development environment |
| Linter (backend) | Ruff | — | Python linting and formatting |

---

## Repository Structure

```
CouponMart/
├── backend/                      # FastAPI application
│   ├── app/
│   │   ├── api/
│   │   │   ├── dependencies/     # FastAPI dependency injection
│   │   │   │   └── auth.py       # Auth dependency placeholder
│   │   │   └── routes/
│   │   │       └── api.py        # Main API router (routes registered here)
│   │   ├── core/
│   │   │   ├── config.py         # Application settings (pydantic-settings)
│   │   │   ├── exceptions.py     # Global exception handlers
│   │   │   ├── logging.py        # Structured logging setup
│   │   │   └── security.py       # Security helpers (placeholder)
│   │   ├── db/
│   │   │   ├── base.py           # SQLAlchemy declarative base + model imports
│   │   │   └── session.py        # Engine and session factory
│   │   ├── models/
│   │   │   └── user.py           # User SQLAlchemy model
│   │   ├── modules/              # Future business modules (empty)
│   │   ├── repositories/         # Future data access layer (empty)
│   │   ├── schemas/              # Future Pydantic schemas (empty)
│   │   ├── services/             # Future service layer (empty)
│   │   ├── utils/                # Future shared utilities (empty)
│   │   └── main.py               # FastAPI app entrypoint, CORS, router registration
│   ├── migrations/
│   │   ├── env.py                # Alembic environment configuration
│   │   └── versions/             # Migration scripts
│   ├── alembic.ini               # Alembic configuration
│   ├── Dockerfile                # Backend container image
│   ├── pyproject.toml            # Ruff linter configuration
│   └── requirements.txt          # Python dependencies
│
├── frontend/                     # Next.js application
│   ├── app/                      # Next.js App Router
│   │   ├── layout.tsx            # Root HTML layout, fonts, global metadata
│   │   ├── globals.css           # Global CSS and Tailwind base
│   │   ├── page.tsx              # Landing page (/)
│   │   ├── login/
│   │   │   └── page.tsx          # Login page (/login)
│   │   └── register/
│   │       └── page.tsx          # Registration page (/register)
│   ├── components/
│   │   ├── layout/
│   │   │   ├── Navbar.tsx        # Main navigation bar
│   │   │   └── Footer.tsx        # Site footer
│   │   └── ui/
│   │       ├── Button.tsx        # Shared button component
│   │       └── GoogleIcon.tsx    # Google brand SVG icon
│   ├── features/
│   │   ├── auth/
│   │   │   ├── LoginForm.tsx     # Login form component (client)
│   │   │   ├── RegisterForm.tsx  # Registration form component (client)
│   │   │   └── authService.ts    # Auth API service (login, register, Google check)
│   │   └── landing/              # Landing page section components
│   │       ├── HeroSection.tsx
│   │       ├── TrustStrip.tsx
│   │       ├── PopularCategories.tsx
│   │       ├── FeaturedDeals.tsx
│   │       ├── HowItWorks.tsx
│   │       ├── SellerCTA.tsx
│   │       ├── WhyCouponMart.tsx
│   │       └── FinalCTA.tsx
│   ├── services/
│   │   └── api.ts                # Axios client base configuration
│   ├── public/                   # Static assets
│   ├── Dockerfile                # Frontend container image
│   ├── next.config.ts            # Next.js configuration
│   ├── tsconfig.json             # TypeScript configuration
│   └── package.json              # Node.js dependencies and scripts
│
├── docs/
│   └── architecture.md           # Architecture overview
├── scripts/
│   ├── dev.sh                    # Start the full development environment
│   ├── db_migrate.sh             # Apply database migrations
│   └── verify_docker.sh          # Health and connectivity verification
│
├── docker-compose.yml            # Local development service definitions
├── .env.example                  # Environment variable template
├── .gitignore                    # Git ignore rules
└── PROJECT_RULES.md              # Engineering constitution and standards
```

---

## Getting Started

### Prerequisites

| Requirement | Version |
|---|---|
| Docker | 24.x or later |
| Docker Compose | V2 (bundled with Docker Desktop) |
| Node.js | 24.x (for local frontend work outside Docker) |
| Python | 3.13+ (for local backend work outside Docker) |

### 1. Clone the repository

```bash
git clone https://github.com/your-org/couponmart.git
cd couponmart
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and fill in the required values. At minimum, the `DATABASE_URL` and `SESSION_SECRET` should be set. See the [Environment Variables](#environment-variables) section for details.

### 3. Start the development environment

```bash
./scripts/dev.sh
```

This builds and starts three containers: `db` (PostgreSQL), `backend` (FastAPI with hot reload), and `frontend` (Next.js with Turbopack).

Alternatively, run directly with Docker Compose:

```bash
docker compose up --build
```

### 4. Apply database migrations

In a separate terminal, after the containers are running:

```bash
./scripts/db_migrate.sh
```

Or directly:

```bash
docker compose exec backend alembic upgrade head
```

### 5. Verify everything is running

```bash
./scripts/verify_docker.sh
```

This script checks frontend accessibility, backend-to-database connectivity, Alembic migration state, and database schema.

| Service | URL |
|---|---|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| Backend health | http://localhost:8000/health |
| API documentation (Swagger) | http://localhost:8000/docs |
| API documentation (ReDoc) | http://localhost:8000/redoc |
| OpenAPI schema | http://localhost:8000/api/v1/openapi.json |

### 6. Stop containers

```bash
docker compose stop
```

> **Do not use `docker compose down -v`** unless you intentionally want to destroy the database volume and all stored data.

---

## Environment Variables

Copy `.env.example` to `.env` and configure the following variables.

| Variable | Component | Purpose | Required |
|---|---|---|---|
| `PROJECT_NAME` | Backend | Application name in health response and OpenAPI spec | No (defaults to `CouponMart`) |
| `VERSION` | Backend | Application version | No (defaults to `0.1.0`) |
| `DATABASE_URL` | Backend | PostgreSQL connection string | **Yes** |
| `GOOGLE_CLIENT_ID` | Backend / Frontend | Google OAuth client ID | No (Google login disabled if absent) |
| `GOOGLE_CLIENT_SECRET` | Backend | Google OAuth client secret | No (Google login disabled if absent) |
| `SESSION_SECRET` | Backend | Secret for session signing | Yes (required for future auth) |
| `ENCRYPTION_KEY` | Backend | Key for encrypting sensitive reward data at rest | Yes (required for future auth) |
| `API_BASE_URL` | Frontend (server) | Backend URL for server-side Next.js requests | No (defaults to `http://localhost:8000/api/v1`) |
| `NEXT_PUBLIC_API_URL` | Frontend (client) | Backend URL for browser-side requests | No (defaults to `http://localhost:8000/api/v1`) |

> **Important:** Never commit your `.env` file. It is included in `.gitignore`. The `.env.example` file is the only safe reference.

---

## Database and Migrations

**Database:** PostgreSQL 15 (via `postgres:15-alpine` Docker image)

**ORM:** SQLAlchemy 2.0 with synchronous sessions (`SessionLocal`)

**Migration tool:** Alembic

**Current schema:** A single `users` table with the following columns:

| Column | Type | Constraints |
|---|---|---|
| `id` | Integer | Primary key, indexed |
| `email` | String | Unique, indexed, not null |
| `is_active` | Boolean | Defaults to `true` |
| `is_superuser` | Boolean | Defaults to `false` |

### Common migration commands

All migration commands must be run inside the `backend` container:

```bash
# Apply all pending migrations
docker compose exec backend alembic upgrade head

# Check the current migration revision
docker compose exec backend alembic current

# View migration history
docker compose exec backend alembic history

# View available heads
docker compose exec backend alembic heads
```

> **Schema changes must always go through Alembic.** Never modify the database schema directly. Generate a new migration, review it, and commit it with its parent migration intact.

---

## API Documentation

The backend exposes an interactive API documentation interface via FastAPI's built-in Swagger UI.

| Resource | URL |
|---|---|
| Swagger UI | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| OpenAPI JSON | http://localhost:8000/api/v1/openapi.json |

### Implemented endpoints

| Method | Path | Description | Status |
|---|---|---|---|
| `GET` | `/health` | Returns application name, version, and status `ok` | Implemented |

### Planned endpoints (not yet implemented)

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/v1/auth/register` | User registration |
| `POST` | `/api/v1/auth/login` | User login |
| `GET` | `/api/v1/auth/google` | Initiate Google OAuth |
| `GET` | `/api/v1/users/me` | Authenticated user profile |
| `GET` | `/api/v1/rewards/` | Browse available rewards |
| `POST` | `/api/v1/rewards/` | Create a new listing |
| `GET` | `/api/v1/marketplace/` | Marketplace discovery |

> The frontend's `authService.ts` calls `/api/v1/auth/login` and `/api/v1/auth/register`. These routes do not currently exist on the backend. Submitting the login or registration form will return an error response.

---

## Authentication

**Current state:** Authentication is not operational.

The frontend includes complete login and registration UI with client-side validation, accessible error handling, and a Google sign-in button. These screens are fully functional from a UI perspective.

However:

- The backend has **no `/auth/login` or `/auth/register` endpoints**. The API router in `api.py` has no registered routes beyond the health check.
- `security.py` contains stub placeholder functions. The `get_password_hash` function appends the string `"hash"` — this is not a production-safe implementation.
- `auth.py` (dependency) contains a placeholder `get_current_user` function that does nothing.
- Google OAuth is not implemented on the backend. The `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` settings are defined but unused.
- No session management, JWT token issuance, or token validation exists.

Authentication will be implemented as part of **Stage 2** of the roadmap.

---

## Security and Privacy

### Current controls

- **Secrets excluded from version control:** `.env` is excluded via `.gitignore`. `.env.example` contains only placeholder values.
- **CORS configured:** The backend restricts cross-origin requests to `http://localhost:3000` and `http://127.0.0.1:3000` by default.
- **Global exception handler:** Unhandled backend exceptions return a generic message without exposing internal stack traces.
- **Structured logging:** Backend errors are logged to stdout with consistent formatting.
- **Frontend-only validation is not trusted:** The backend is designed to be the authoritative source of truth for all authorization and business logic.

### Planned controls (not yet implemented)

- Proper password hashing using a library such as `bcrypt` or `argon2`.
- JWT-based authentication with expiry and rotation.
- Authorization checks on all protected endpoints.
- Encryption of reward credentials at rest using the `ENCRYPTION_KEY`.
- Rate limiting on authentication and sensitive endpoints.
- Audit logging for important ownership and redemption actions.
- HTTPS enforcement in production.
- Input sanitization and validation at the API layer (Pydantic schemas).

> This project has not undergone a security audit. It is not suitable for production use in its current state.

---

## Roadmap

| Stage | Focus | Status |
|---|---|---|
| 1 | Infrastructure, containerization, frontend shell, database schema, backend skeleton | **In progress** |
| 2 | User authentication — registration, login, password hashing, JWT, Google OAuth | Planned |
| 3 | User profiles, seller onboarding, and seller identity verification | Planned — approach under review |
| 4 | Reward listings — submission, review workflow, and marketplace browse | Planned |
| 5 | Reward security — credential encryption, ownership verification, secure storage | Planned |
| 6 | Authorized merchant validation and redemption workflow | Planned |
| 7 | Payments, refunds, and seller payouts | Planned |
| 8 | Trust mechanisms, fraud prevention, and compliance | Planned |
| 9 | Production deployment, monitoring, and observability | Planned |

> **Note on seller verification:** KYC approach (including any identity document collection) is under review and has not been designed or implemented. No seller verification workflow should be implemented until this decision is finalized.

---

## Development Standards

This project follows the standards defined in `PROJECT_RULES.md`. Key principles:

- **Inspect before modifying.** Understand the current codebase before making changes.
- **Reuse existing architecture.** Extend existing files rather than creating parallel implementations.
- **No versioned filenames.** Use semantic names (`auth_service.py`, not `auth_service_v2.py`).
- **No hardcoded fake data.** Features either work correctly or display an honest state.
- **Backend is source of truth.** Never trust the frontend for authorization, pricing, or state.
- **Clean migrations.** All schema changes go through Alembic. No direct schema edits.
- **Secrets never committed.** Use `.env.example` for templates; `.env` is always gitignored.
- **Accurate status reporting.** Never mark a feature complete without end-to-end verification.
- **Repository stays clean.** Remove temporary scripts, duplicate files, and dead code.

Read `PROJECT_RULES.md` before making any significant change.

---

## Testing and Verification

There are currently no automated unit or integration tests in this repository. The following manual verification commands are available.

### Frontend

```bash
# Run ESLint
cd frontend && npm run lint

# Run TypeScript type checking (no emit)
cd frontend && npx tsc --noEmit

# Run production build (verifies compilation succeeds)
cd frontend && npm run build
```

### Backend (inside the container)

```bash
# Check Alembic migration state
docker compose exec backend alembic current

# Check database connectivity
docker compose exec backend python -c "
from app.db.session import SessionLocal
from sqlalchemy import text
db = SessionLocal()
db.execute(text('SELECT 1'))
print('OK')
"
```

### Full stack verification

```bash
# Runs all connectivity checks automatically
./scripts/verify_docker.sh
```

> Passing `tsc --noEmit` or `npm run build` confirms the TypeScript compiles without errors. It does not validate runtime behavior or backend functionality.

---

## Contributing

1. **Fork or branch** from the main branch using a descriptive name (e.g., `feat/auth-login-endpoint`, `fix/cors-config`).
2. **Inspect the existing codebase** before writing any code. Understand what already exists.
3. **Keep changes focused.** One logical change per branch or pull request.
4. **Follow `PROJECT_RULES.md`** at all times.
5. **Avoid duplicate implementations.** If something already exists, extend it.
6. **Run checks before submitting:**
   ```bash
   cd frontend && npx tsc --noEmit && npm run lint && npm run build
   ```
7. **Document significant decisions** in comments or in `docs/`.
8. **Submit a pull request** with a clear title and description of what changed and why.

---

## Deployment

Production deployment has not been configured. The repository includes only a local Docker Compose development environment.

The planned deployment targets documented in `docs/architecture.md` are:

- **Frontend:** Vercel
- **Backend:** Render
- **Database:** Neon (hosted PostgreSQL)

No deployment configuration files (Vercel config, Render config, CI/CD pipelines, environment management) are present in this repository at this time.

---

## License

No license has been specified for this repository.

---

<p align="center">
  Built with intention.<br/>
  <strong>CouponMart</strong>
</p>
