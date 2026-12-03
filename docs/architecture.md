# CouponMart Architecture

## Overview
CouponMart is a secure marketplace for buying and selling unused coupons/rewards. It employs a modular monolith architecture designed to be scalable, auditable, and secure.

## Tech Stack
- **Frontend**: Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS 4, Axios
- **Backend**: FastAPI, Python 3.13
- **Database**: PostgreSQL 15 (local/Docker) / Neon (production)
- **ORM & Migrations**: SQLAlchemy 2.0 + Alembic
- **Security**: Argon2id (`argon2-cffi`), JWT (`joserfc`), HMAC-SHA256 hashed OTPs and refresh tokens, PostgreSQL-backed rate limiting
- **Email Delivery**: Configurable transactional provider (`resend`, `brevo`, or `smtp`)
- **Deployment**: Docker Compose (dev), Vercel (Frontend), Render (Backend)

## Core Principles
1. **Backend is Source of Truth**: Frontend state never governs authentication, email verification, account status, or RBAC permissions.
2. **Defense in Depth**: Passwords are hashed with Argon2id; OTPs and refresh tokens are stored only as keyed HMAC-SHA256 hashes; short-lived JWT access tokens are held in client memory alongside rotating `HttpOnly` refresh cookies (`auth_sessions`).
3. **Database-Enforced Integrity**: Normalized lowercase emails, partial unique index preventing multiple active OTPs per user/purpose, row-level locking (`SELECT ... FOR UPDATE`) for concurrent verification/resend/refresh safety, and persistent security audit logs (`auth_audit_events`).
4. **Role-Based Access Control (RBAC) Foundation**: Normalized `roles` (`BUYER`, `SELLER`, `ADMIN`, `SUPER_ADMIN`) and `user_roles` with explicit permission mapping. Public registration strictly defaults to `BUYER`.

## Implementation Status
- **Authentication & RBAC Foundation**: COMPLETE (Argon2id, salted HMAC-SHA256 6-digit OTPs, `joserfc` HS256 JWTs, rotating `HttpOnly` refresh cookies, Google OAuth 2.0 / OIDC login via `Authlib` + verified email linking, `BUYER`/`SELLER`/`ADMIN`/`SUPER_ADMIN` RBAC).
- **Marketplace, Buyer Discovery, Guest Cart, Self-Service Seller & Razorpay Payments**: COMPLETE (`/` commercial storefront sourced cleanly from persisted listings, categories/brands/search/sort, persistent DB-backed guest & user shopping carts with `/cart/merge`, self-service Become a Seller onboarding retaining `BUYER`, Seller Workspace with `cryptography.fernet` encrypted inventory at rest, wishlist/notifications, and full Razorpay Checkout + HMAC signature/webhook verification + reservation expiration cleanup + gated coupon code release).
- **Future Phases (Planned)**: Seller payout ledger, full Admin/Super-Admin moderation consoles, and merchant validation/KYC workflows.

## Directory Structure
- `frontend/`: Next.js application organized by `app/`, `components/`, `features/`, and `services/`.
- `backend/`: FastAPI application with `app/core/`, `app/models/`, `app/schemas/`, `app/services/`, `app/api/`, `migrations/`, and `tests/`.
- `docs/`: Architecture and system documentation.
- `scripts/`: Development, migration, and Docker verification scripts.
