# ONLINE COUPON MARKETPLACE

**MADE BY SUDARSHAN KUMAR AND MUKHAR**

**Subject:** Software Engineering and Testing (SET)  
**University:** Galgotias University — Department of Computer Science and Engineering  
**Project Type:** Web-Based Application (CouponMart)

---

## 1. Project Title and Introduction

**Online Coupon Marketplace** (implemented in the repository as **CouponMart**) is a web-based full-stack application designed as an academic project for **Software Engineering and Testing (SET)** at **Galgotias University, Department of Computer Science and Engineering**.

The application provides a centralized digital marketplace that connects coupon sellers and buyers through structured offer discovery, persistent shopping carts, encrypted voucher inventory storage, and verified online payment processing. Visitors can browse active deals by category, brand, coupon type, offer format, price range, and discount percentage without creating an account, while verified buyers can purchase coupons via Razorpay Checkout and unlock their credentials post-payment. Verified users can also activate seller capabilities through a self-service onboarding flow to publish listings, upload coupon codes individually or via validated CSV batches, and monitor order activity.

---

## 2. Group Members and Academic Information

**MADE BY SUDARSHAN KUMAR AND MUKHAR**

| Field | Details |
| --- | --- |
| Project Title | Online Coupon Marketplace |
| Project Type | Web-Based Application |
| Subject | Software Engineering and Testing (SET) |
| University | Galgotias University |
| Department | Computer Science and Engineering |
| Group Member 1 | SUDARSHAN KUMAR |
| Group Member 2 | MUKHAR |
| University Roll Number | 24SCSE1010655 |
| Academic Purpose | University Project and SET Evaluation |

---

## 3. Abstract

The **Online Coupon Marketplace** (CouponMart) addresses the inefficiencies and security risks associated with informal peer-to-peer coupon sharing and fragmented promotional discovery. Users frequently hold unused digital vouchers, gift cards, and promotional codes that expire unredeemed, while prospective buyers struggle to discover verified offers in a structured environment. Traditional manual distribution lacks centralized inventory tracking, automated stock locking during checkout, cryptographic credential protection, and payment verification before code delivery.

To resolve these challenges, the proposed system implements a modular client-server web application separating public catalog discovery, authenticated user workflows, seller inventory management, and payment settlement. Buyers can explore hierarchical categories, brands, and filtered search results, maintain guest or authenticated shopping carts, complete checkout using Razorpay Standard Checkout, and retrieve decrypted coupon credentials or redeem internal promotional entitlements after server-verified payment capture. Sellers onboard via self-service role activation while retaining buyer privileges, create coupon listings, and upload encrypted voucher units using validated CSV imports. Administrators are represented through a role-based access control (RBAC) foundation with protected workspace routes, while full moderation and KYC consoles remain deferred.

The implementation uses **Next.js 16**, **React 19**, **TypeScript**, **Tailwind CSS 4**, and **Axios** on the frontend, paired with **Python 3.13**, **FastAPI**, **SQLAlchemy 2.0**, **Alembic**, and **Neon PostgreSQL** on the backend. Security controls include **Argon2id** password hashing, **HS256 JWT** access tokens, rotating **HttpOnly** refresh sessions, **Google OAuth 2.0/OIDC**, **Fernet** symmetric encryption for stored coupon codes, PostgreSQL-backed rate limiting, and **Razorpay HMAC-SHA256** verification. System reliability and correctness are evaluated using **Pytest** automated integration tests, **Ruff**, **ESLint**, and **TypeScript** static checks.

---

## 4. Introduction

Digital gift cards, discount vouchers, subscription passes, and cashback coupons have become widespread promotional instruments across e-commerce, food delivery, travel, entertainment, and software platforms. Despite their monetary value, a significant portion of consumer-held coupons remains unused because recipients cannot utilize them before expiration or lack a trustworthy channel to transfer them.

Traditional coupon exchange typically occurs through ad-hoc messaging groups, social media posts, or informal peer-to-peer transfers. These unstructured channels suffer from critical software and operational limitations: absence of centralized search and categorization, inability to verify real-time unit availability, risk of exposing plaintext codes prior to payment, double-selling of the same coupon unit, and absence of auditable order and payment records.

A centralized web-based marketplace mitigates these issues by acting as an authoritative intermediary. In the Online Coupon Marketplace, backend services govern catalog visibility, stock reservation, payment confirmation, and gated credential release. Buyers interact with an organized storefront supported by server-rendered and client-interactive views, while sellers manage listings and encrypted voucher vaults from a dedicated workspace. From a Software Engineering and Testing perspective, the system demonstrates layered architecture, relational database normalization, state-machine integrity, defense-in-depth security controls, and automated verification of core workflows.

---

## 5. Problem Statement

The development of the Online Coupon Marketplace is motivated by the following documented problems within the project scope:

1. **Fragmented Coupon Availability:** Discount offers, gift cards, and promotional codes are scattered across disparate sellers and informal channels with no unified catalog taxonomy.
2. **Difficulty Discovering Relevant Offers:** Without structured filtering by category, brand, offer format, discount percentage, price ceiling, and expiration timeline, buyers struggle to locate valid offers efficiently.
3. **Manual Seller Management:** Individual sellers lack a structured workflow to create listings, track draft/active/paused/sold-out states, and validate bulk voucher inventories before publication.
4. **Lack of Centralized Coupon Inventory:** Without unit-level tracking (`AVAILABLE`, `RESERVED`, `SOLD`, `EXPIRED`), concurrent buyers risk purchasing out-of-stock or duplicate codes.
5. **Coupon Authenticity and Credential Security Concerns:** Exposing plaintext coupon codes in public API responses or storing unencrypted codes in the database creates immediate leakage and theft risks.
6. **Complicated and Unverified Purchasing Processes:** Unsynchronized checkout flows without atomic stock locking, idempotency protection, and server-side payment verification allow duplicate charges, expired holds, or premature code release.
7. **Administrative Monitoring Needs:** Multi-role platforms require strict role separation (`BUYER`, `SELLER`, `ADMIN`, `SUPER_ADMIN`) and configurable listing review controls (`SELLER_LISTINGS_REQUIRE_ADMIN_APPROVAL`) to prevent privilege escalation and unauthorized access.

---

## 6. Objectives of the Project

1. Develop a centralized web-based Online Coupon Marketplace connecting buyers and sellers through a modular full-stack architecture.
2. Implement role-aware buyer and seller functionality where verified buyers can browse, cart, and purchase coupons, and activate seller capabilities without losing buyer privileges.
3. Enable structured coupon discovery across hierarchical departments/subcategories, brands, full-text search, autocomplete suggestions, offer formats, and multi-criteria sorting.
4. Support seller listing creation, metadata updates, status toggling, CSV bulk inventory preview/confirmation, and showcase-to-purchasable conversion.
5. Enforce secure authentication and authorization using Argon2id password hashing, 6-digit email OTP verification, short-lived JWT access tokens, rotating `HttpOnly` refresh cookies, optional Google OAuth 2.0/OIDC, and RBAC permission dependencies.
6. Integrate Razorpay Standard Checkout with atomic inventory reservation, idempotency keys, HMAC-SHA256 signature verification, gateway status fetch confirmation, webhook reconciliation, and automatic expiration cleanup.
7. Establish an administrative RBAC foundation and configurable approval policy (`SELLER_LISTINGS_REQUIRE_ADMIN_APPROVAL`) for platform governance.
8. Protect sensitive coupon credentials at rest using Fernet symmetric encryption, HMAC-SHA256 deduplication hashes, masked hints, and strict post-capture release gating.
9. Apply formal software engineering principles including modular separation, Alembic schema migrations, structured logging, and environment validation.
10. Validate system correctness, security boundaries, and database integrity through automated Pytest suites and frontend static verification.

---

## 7. Scope of the Project

### 7.1 Included Scope

The following capabilities are implemented in the inspected repository:

- **Public Storefront and Discovery:** Homepage carousel and promotional banners, 9 parent departments with subcategories, 14 featured brands, trending/recent/new-arrival/deal-of-the-day sections, search suggestions, filtered catalog views (`/offers`, `/search`, `/categories/[slug]`, `/brands/[slug]`), and public listing detail pages (`/coupons/[slug]`) that never expose secret coupon codes.
- **Authentication and Session Lifecycle:** Registration (`BUYER` default role), 6-digit email OTP verification via Resend/Brevo/SMTP, login with Argon2id verification, rotating `HttpOnly` refresh cookies with token-family reuse detection, cross-tab logout synchronization, and Google OAuth 2.0/OIDC with PKCE (`S256`) and verified-email linking.
- **Persistent Guest and User Shopping Cart:** Unauthenticated guest carts backed by `HttpOnly` signed/hashed cookies (`couponmart_cart_session`), stock/price change validation, and automatic `/cart/merge` upon login.
- **Wishlist and Notifications:** Authenticated user wishlist management (`/dashboard/wishlist`) and read/unread notification feed in the marketplace header.
- **Self-Service Seller Onboarding and Workspace:** Verified buyers can activate a `SellerProfile` and obtain the `SELLER` role (`/dashboard/settings`), create/edit/publish/pause listings, inspect masked vault units, upload and validate up to 500 coupon rows per CSV batch (`/api/v1/seller/listings/{id}/inventory/csv-preview` and `csv-confirm`), and convert seeded entitlement offers into real vault listings.
- **Razorpay Checkout and Gated Delivery:** Atomic cart reservation (`AVAILABLE -> RESERVED`), Razorpay order creation, client/server HMAC verification + `payment.fetch()` confirmation, raw-body webhook handler (`/api/v1/payments/razorpay/webhook`), unpaid order cancellation, 15-minute background reservation expiration cleanup, one-time payment celebration tracking, and decrypted code release on `/dashboard/coupons`.
- **Internal Promotional Entitlements (Non-Production Policy Flag):** Controlled by `PROMO_ENTITLEMENTS_ENABLED` (blocked in `production`), supporting seeded `INTERNAL_ENTITLEMENT` showcase inventory and post-payment receipt-tracked redemption (`/api/v1/users/me/entitlements/{id}/redeem`).
- **RBAC Dashboard Foundation:** Backend permission guards and frontend panels for `/dashboard`, `/dashboard/seller`, `/dashboard/admin`, and `/dashboard/super-admin`.

### 7.2 Excluded Scope

The following features are **not implemented** in the current repository and remain outside the current project scope:

- **Full Admin and Super-Admin Moderation Consoles:** Dedicated APIs and UI workflows for reviewing `PENDING_REVIEW` listings, approving/rejecting seller listings, suspending/disabling user accounts, or managing brands/categories via UI are not implemented (explicitly noted as upcoming phases in `DashboardShell.tsx` and `docs/architecture.md`).
- **Seller KYC Document Collection:** Identity document upload and merchant KYC verification workflows are not designed or implemented.
- **Seller Payout Ledger and Automated Settlements:** Bank account onboarding, commission deduction payouts, and automated seller disbursements are not implemented (`platform_fee_amount` defaults to `0.00`).
- **Automated Browser E2E Suite (Playwright):** No Playwright configuration, scripts, or browser test specs exist in the repository.
- **Live Third-Party Merchant Validation APIs:** Coupon validity is enforced via seller transferability declarations, duplicate hash checks, expiry validation, and placeholder rejection rather than external merchant brand API calls.
- **Production Deployment / CI-CD Manifests:** No Vercel, Render, or GitHub Actions pipeline configuration files exist in the repository.

### 7.3 Intended Users

| User Role | Description | Key Capabilities |
| --- | --- | --- |
| **Guest Visitor** | Unauthenticated public visitor | Browse homepage, categories, brands, search, and offer details; maintain a persistent cookie-backed shopping cart. |
| **Buyer (`BUYER`)** | Registered and email-verified user (default role) | Manage profile, wishlist, notifications, persistent user cart, Razorpay checkout, order cancellation/retry, and view/redeem unlocked coupons. |
| **Seller (`SELLER`)** | Verified buyer who activated a `SellerProfile` | Retains all `BUYER` permissions plus creates/edits/publishes/pauses coupon listings, uploads CSV voucher batches, views masked inventory status, and monitors seller order lines. |
| **Administrator (`ADMIN` / `SUPER_ADMIN`)** | Privileged platform governance roles | Verified backend access to `/dashboard/admin` and `/dashboard/super-admin` panels and cross-user profile lookup (`GET /api/v1/users/{user_id}`); full moderation consoles are deferred. |

---

## 8. Existing System vs Proposed System

| Comparison Area | Existing / Traditional Systems | Proposed System (Online Coupon Marketplace) |
| --- | --- | --- |
| **Coupon Discovery** | Scattered across social media threads, chat groups, or static deal blogs without live stock data. | Centralized Next.js storefront backed by PostgreSQL queries supporting category trees, brand pages, keyword search, autocomplete, offer formats, price/discount filters, and sorting. |
| **Seller Onboarding** | Informal or manual spreadsheet coordination with no self-service workspace. | Authenticated self-service activation (`BecomeSellerPanel`) creating a `SellerProfile`, assigning `SELLER` role while preserving `BUYER`, and issuing an updated JWT. |
| **Inventory Management** | Manual tracking prone to overselling, expired vouchers, or duplicate sharing. | Unit-level database tracking (`coupon_inventory_items`) across `AVAILABLE`, `RESERVED`, `SOLD`, `VOIDED`, and `EXPIRED` states, plus CSV validation rejecting duplicates, expired dates, and placeholders. |
| **Payment Processing** | Direct peer-to-peer transfers with no escrow, reservation locking, or automated confirmation. | Razorpay Standard Checkout with idempotency keys, atomic 15-minute stock holds, HMAC-SHA256 signature verification, `payment.fetch()` verification, and webhook reconciliation. |
| **Administration** | Ad-hoc manual oversight without enforceable role boundaries. | Normalized RBAC (`roles`, `user_roles`, `Permission` enum) enforced at backend route dependencies, with configurable listing approval policy (`SELLER_LISTINGS_REQUIRE_ADMIN_APPROVAL`) and audit logging. (Full moderation UI deferred.) |
| **Security** | Plaintext coupon codes shared over chat; weak or missing authentication and audit trails. | Argon2id password hashing, salted HMAC-SHA256 OTPs, rotating `HttpOnly` refresh sessions with reuse detection, Fernet-encrypted coupon storage, and `auth_audit_events` logging. |
| **User Experience** | Disjointed browsing and purchasing steps; lost selections before login. | Unified warm storefront, guest cart cookie persistence with automatic post-login merge, real-time stock status, and post-purchase `/dashboard/coupons` vault. |
| **Centralized Management** | Fragmented records with no relational integrity or migration history. | Normalized 24-table Neon PostgreSQL schema governed by SQLAlchemy models and linear Alembic migrations. |

---

## 9. Requirement Analysis

### 9.1 Functional Requirements

| Req ID | Requirement Name | Detailed Description | Responsible User / Component | Implementation Status |
| --- | --- | --- | --- | --- |
| **FR-01** | User Registration & Email OTP | Users register with full name, email, and strong password; backend hashes password (Argon2id), assigns `BUYER`, creates salted HMAC-SHA256 6-digit OTP, and sends verification email. | Guest Visitor / `auth_service`, `email_service` | **Implemented** |
| **FR-02** | Email OTP Verification & Resend | Users verify email via 6-digit OTP (max 5 attempts, 10-min expiry) or request resend subject to 60s cooldown and rate limits. | Unverified User / `auth.py`, `auth_service` | **Implemented** |
| **FR-03** | Credential Login & Token Rotation | Verified `ACTIVE` users authenticate to receive an in-memory HS256 JWT (15 min) and rotating `HttpOnly` refresh cookie (`auth_sessions`) with reuse detection. | Registered User / `auth.py`, `AuthContext` | **Implemented** |
| **FR-04** | Google OAuth 2.0 / OIDC Login | Users sign in or register via Google OIDC (`openid email profile`) using PKCE `S256`, signed state cookie, and ID token validation; links existing verified emails without overwriting passwords. | Guest / `google_oauth_service`, `auth_service` | **Implemented** (requires Google credentials in `.env`) |
| **FR-05** | Public Marketplace Browsing & Search | Visitors browse homepage sections, 9 category trees, 14 brands, autocomplete suggestions, and filtered/sorted paginated listings without exposing secret codes. | Guest & Buyer / `marketplace.py`, `marketplace_service` | **Implemented** |
| **FR-06** | Guest & User Shopping Cart | Visitors add/update/remove cart items via `HttpOnly` cookie (`GUEST`) or account (`USER`), with automatic `/cart/merge` on authentication. | Guest & Buyer / `cart.py`, `cart_service`, `CartContext` | **Implemented** |
| **FR-07** | Wishlist & Notifications | Authenticated users save/remove favorite listings and read/mark account notifications (`ORDER_CONFIRMED`, `SELLER_ORDER_PAID`, `SELLER_ACTIVATED`, `ENTITLEMENT_REDEEMED`). | Buyer & Seller / `users.py`, `marketplace_service` | **Implemented** |
| **FR-08** | Self-Service Seller Activation | Verified `BUYER` submits store name, bio, and terms acceptance to create `SellerProfile`, gain `SELLER` role, and unlock `/dashboard/seller`. | Buyer / `seller.py`, `seller_service`, `BecomeSellerPanel` | **Implemented** |
| **FR-09** | Seller Listing & Vault Management | Sellers create listings with Fernet-encrypted coupon codes, edit details, toggle `ACTIVE`/`PAUSED`/`DRAFT`, inspect masked `code_hint` units, and track seller orders. | Seller / `seller.py`, `seller_service`, `SellerWorkspace` | **Implemented** |
| **FR-10** | Bulk CSV Inventory & Showcase Conversion | Sellers download CSV template, preview/validate up to 500 rows (1 MB max, rejecting duplicates/expired/placeholder codes), commit encrypted stock, and convert showcase entries. | Seller / `seller.py`, `seller_service`, `SellerCsvInventoryPanel` | **Implemented** |
| **FR-11** | Atomic Checkout & Order Reservation | Authenticated buyers initiate checkout; backend converts active cart to `PENDING_PAYMENT` order, locks `AVAILABLE` units to `RESERVED` for 15 minutes, and initializes Razorpay order. | Buyer / `payments.py`, `payment_service`, `order_service` | **Implemented** |
| **FR-12** | Payment Verification, Webhooks & Expiry Cleanup | Backend verifies Razorpay HMAC signature + `payment.fetch()`, processes raw-body webhooks idempotently, cancels unpaid orders on request, and auto-releases expired holds every 60s. | Buyer & Payment Gateway / `payment_service`, `order_service`, `main.py` | **Implemented** |
| **FR-13** | Coupon Delivery & Entitlement Redemption | After `CAPTURED` settlement, buyers decrypt and view voucher codes on `/dashboard/coupons`, view one-time payment celebration, and redeem `PROMO_ENTITLEMENT` vouchers with receipt codes. | Buyer / `users.py`, `orders.py`, `marketplace_service` | **Implemented** |
| **FR-14** | Role-Protected Admin Workspaces | Backend enforces `admin:access` / `super_admin:access` on `/api/v1/dashboard/{admin,super-admin}` and `/api/v1/users/{user_id}` cross-user lookup; frontend displays workspace shell. | Admin & Super Admin / `dashboard.py`, `users.py`, `DashboardShell` | **Foundation Only** |
| **FR-15** | Admin Listing Moderation & Seller KYC | Administrative UI/APIs to approve/reject `PENDING_REVIEW` listings, suspend accounts, and review seller KYC documents. | Administrator | **Not Implemented (Deferred)** |

### 9.2 Non-Functional Requirements

| Req ID | Category | Specification / Target | Implemented Controls vs Design Goals |
| --- | --- | --- | --- |
| **NFR-01** | **Performance** | Fast public catalog reads and bounded response latency across marketplace pages. | **Implemented:** In-process TTL `PublicMarketplaceCache` (20–120s TTL with mutation invalidation), `GZipMiddleware` (`>= 500` bytes), SQL window counts/CTEs, `next.config.ts` AVIF/WebP image optimization and static asset caching, and request timing header (`X-Process-Time-Ms`, slow query warning > 500ms). |
| **NFR-02** | **Security** | Zero plaintext storage of passwords, OTPs, refresh tokens, or coupon codes; strict authorization. | **Implemented:** Argon2id passwords, keyed HMAC-SHA256 OTP/refresh/cart/coupon hashes, Fernet encrypted coupon codes, `joserfc` HS256 JWT (`iss`/`aud`/`exp`/`sid`), Origin/`Sec-Fetch-Site` CSRF validation, PostgreSQL rate limiting, security headers (`nosniff`, `DENY`, `no-store` on private prefixes). **Goal:** Third-party penetration audit before public production launch. |
| **NFR-03** | **Reliability & Consistency** | Prevent overselling, duplicate orders, and orphaned reservations under concurrency. | **Implemented:** `SELECT ... FOR UPDATE` row locking on OTP verify, refresh rotation, checkout reservation, and payment fulfillment; unique `(buyer_id, idempotency_key)` and `provider_payment_id` partial unique index; 60s background task releasing expired holds. |
| **NFR-04** | **Usability & Accessibility** | Responsive navigation, clear validation feedback, keyboard/screen-reader support. | **Implemented:** Responsive layout with mobile drawer, ARIA live regions (`role="alert"`, `role="status"`), accessible form labels, `prefers-reduced-motion` support in `PaymentSuccessCelebration.tsx`, and step-by-step error notices. |
| **NFR-05** | **Maintainability** | Modular codebase with strict typing, schema versioning, and linting standards. | **Implemented:** Layered separation (`routes` -> `schemas` -> `services` -> `models`), Alembic linear migrations (12 versions), Ruff linting (`pyproject.toml`), ESLint, TypeScript strict checks, and `PROJECT_RULES.md` conventions. |
| **NFR-06** | **Scalability** | Stateless API tier capable of horizontal scaling behind shared PostgreSQL persistence. | **Implemented:** Persistent DB-backed sessions (`auth_sessions`) and rate limiters (`rate_limit_buckets`), Neon PostgreSQL pool (`pool_size=10`, `max_overflow=10`, `pool_pre_ping=True`). **Design Note:** `PublicMarketplaceCache` is in-process; multi-worker deployment would benefit from Redis (`REDIS_URL` config placeholder exists, Redis client not wired). |
| **NFR-07** | **Compatibility** | Cross-platform local execution (macOS/Linux/Docker) and modern browsers. | **Implemented:** Multi-arch compatible Dockerfiles (`python:3.13-slim`, `node:24-alpine`), standard web APIs (ES/React 19/CSS Tailwind 4). |
| **NFR-08** | **Data Integrity** | Database-enforced domain invariants regardless of client input. | **Implemented:** 20+ PostgreSQL `CHECK` constraints (lowercase email, positive prices, `face_value >= selling_price`, valid enum states), foreign keys with explicit `CASCADE`/`RESTRICT`/`SET NULL`, and partial unique indexes. |
| **NFR-09** | **Availability** | Honest dependency health reporting and graceful failure responses. | **Implemented:** `/health` executes real `SELECT 1` and reports HTTP `503` (`degraded`) when Neon is unreachable; missing email or Razorpay credentials return explicit HTTP `503` instead of faking success. |

### 9.3 Hardware Requirements

| Environment Category | Component | Suggested Development / Evaluation Specification | Verified Repository / Deployment Context |
| --- | --- | --- | --- |
| **Developer / Local Execution** | Processor | 64-bit multi-core CPU (Apple Silicon ARM64 or x86_64) | Verified running on macOS ARM64 (`darwin`) in local inspection. |
| **Developer / Local Execution** | Memory (RAM) | Minimum 8 GB RAM (16 GB recommended when running Docker Desktop + Next.js dev + Python) | Required for Next.js Turbopack dev build and Python processes. |
| **Developer / Local Execution** | Storage | Minimum 5 GB free disk space (for `node_modules`, Python packages, Docker images, and assets) | `frontend/node_modules`, `backend/venv`, and image layers reside locally. |
| **Network & External Services** | Connectivity | Reliable broadband internet connection | **Required** at runtime because `config.py` mandates a remote **Neon PostgreSQL** TLS connection (`*.neon.tech?sslmode=require`), and external integrations connect to Razorpay, Google OAuth, and Resend/Brevo/SMTP. |
| **Hosting Targets (Planned)** | Cloud Tiers | Managed serverless PostgreSQL (Neon) + Container/PaaS nodes (Vercel / Render) | Documented as planned targets in `docs/architecture.md`; no cloud IaC manifests committed yet. |

### 9.4 Software Requirements

| Layer | Software / Dependency | Verified Version / Requirement in Repository |
| --- | --- | --- |
| **Operating System** | macOS / Linux (or Windows with WSL2) | Verified on macOS (`darwin`); Docker containers use Debian (`python:3.13-slim`) and Alpine (`node:24-alpine`). |
| **Backend Runtime** | Python | `3.13` (`backend/Dockerfile`, `backend/pyproject.toml` `target-version = "py313"`). |
| **Frontend Runtime** | Node.js & npm | `Node.js 24` (`frontend/Dockerfile` `node:24-alpine`; Next.js `^16.4.6`). |
| **Database Engine** | Neon PostgreSQL (PostgreSQL 15+ protocol) | Enforced by `Settings.validate_database_configuration()` using `postgresql+psycopg` with TLS (`sslmode=require`). |
| **Backend Packages** | `fastapi`, `uvicorn[standard]`, `sqlalchemy`, `alembic`, `psycopg[binary]`, `pydantic`, `pydantic-settings`, `python-dotenv`, `argon2-cffi`, `joserfc`, `email-validator`, `httpx`, `authlib>=1.3.0`, `razorpay`, `python-multipart`, `pytest` (plus transitive `cryptography` / `requests`) | Listed in `backend/requirements.txt` (verified transitive imports in `security.py` and `payment_service.py`). |
| **Frontend Packages** | `next` (`^16.4.6`), `react` (`19.3.0`), `react-dom` (`19.3.0`), `axios` (`^1.20.0`), `tailwindcss` (`^4`), `@tailwindcss/turbopack` (`^4`), `typescript` (`^5`), `eslint` (`^9`), `eslint-config-next` (`^16.4.6`) | Verified in `frontend/package.json`. |
| **Code Quality Tools** | Ruff (Backend), ESLint & `tsc` (Frontend) | Configured in `backend/pyproject.toml` and `frontend/eslint.config.mjs`. |
| **Containerization** | Docker & Docker Compose V2 | Verified via `backend/Dockerfile`, `frontend/Dockerfile`, and `docker-compose.yml`. |
| **Web Browser** | Modern Chromium / Firefox / Safari / Edge | Required for Next.js frontend, `HttpOnly` cookie sessions, and Razorpay Checkout modal. |

---

## 10. Technology Stack

Every technology below has been verified directly against source files, dependency manifests, and configuration in the repository.

| Layer | Verified Technology | Repository Evidence | Verification Status |
| --- | --- | --- | --- |
| **Frontend Framework** | **Next.js (`^16.4.6`)** | `frontend/package.json`, `frontend/app/*`, `frontend/next.config.ts` | **Verified & Used** |
| **UI Framework** | **React (`19.3.0`)** | `frontend/package.json`, `frontend/features/*` | **Verified & Used** |
| **Frontend Language** | **TypeScript (`^5`)** | `frontend/tsconfig.json`, `*.ts` / `*.tsx` | **Verified & Used** |
| **Frontend Styling & HTTP** | **Tailwind CSS (`^4`) & Axios (`^1.20.0`)** | `frontend/package.json`, `frontend/app/globals.css`, `frontend/services/api.ts` | **Verified & Used** |
| **Backend Language** | **Python (`3.13`)** | `backend/Dockerfile`, `backend/pyproject.toml` | **Verified & Used** |
| **API Framework** | **FastAPI + Uvicorn + Pydantic v2** | `backend/requirements.txt`, `backend/app/main.py` | **Verified & Used** |
| **Database** | **PostgreSQL (`psycopg` v3)** | `backend/requirements.txt`, `backend/app/core/config.py`, `session.py` | **Verified & Used** |
| **Database Hosting** | **Neon (Serverless PostgreSQL)** | `.env.example`, `config.py` (`.neon.tech` + `sslmode`), `test_neon_integration.py` | **Verified & Used** |
| **ORM** | **SQLAlchemy (`2.0`)** | `backend/app/models/*`, `backend/app/db/session.py` | **Verified & Used** |
| **Database Migrations** | **Alembic** | `backend/alembic.ini`, `backend/migrations/versions/*` (12 revisions) | **Verified & Used** |
| **Authentication** | **JWT (`joserfc` HS256) + DB Sessions** | `backend/app/core/security.py`, `auth_sessions` model | **Verified & Used** |
| **Password Security** | **Argon2id (`argon2-cffi`)** | `backend/app/core/security.py` (`PasswordHasher`) | **Verified & Used** |
| **Social Authentication** | **Google OAuth 2.0 / OIDC (`Authlib`)** | `backend/app/services/google_oauth_service.py`, `routes/auth.py` | **Verified & Used** (credentials via `.env`) |
| **Transactional Email** | **Resend / Brevo / SMTP (`httpx`, `smtplib`)** | `backend/app/services/email_service.py` | **Verified & Used** (credentials via `.env`) |
| **Payment Gateway** | **Razorpay (`razorpay` SDK + Checkout JS)** | `backend/app/services/payment_service.py`, `frontend/app/checkout/page.tsx` | **Verified & Used** (credentials via `.env`) |
| **Coupon Encryption** | **Fernet (`cryptography.fernet`)** | `backend/app/core/security.py` (`encrypt_coupon_code` / `decrypt_coupon_code`) | **Verified & Used** |
| **Containerization** | **Docker** | `backend/Dockerfile`, `frontend/Dockerfile` | **Verified in Config** |
| **Container Orchestration** | **Docker Compose** | `docker-compose.yml` (`backend` & `frontend` services) | **Verified in Config** (daemon not run in audit) |
| **Backend Testing** | **Pytest** | `backend/pyproject.toml`, `backend/tests/*.py` (73 tests) | **Verified & Executed** |
| **Browser Testing** | **Playwright** | Absent from `package.json`, `requirements.txt`, and test files | **Not Implemented** |

### Role and Rationale of Verified Technologies

1. **Next.js (`^16.4.6` App Router):**
   - *What it is:* Full-stack React framework supporting Server Components, dynamic routing, Turbopack bundling, and image optimization.
   - *Why it is used:* Enables server-side data pre-fetching for public marketplace pages (`marketplaceServer.ts`) and clean URL-based route segmentation for storefront, checkout, and dashboards.
   - *Where used & Role:* All routes under `frontend/app/`; renders UI, manages SSR pre-loading, and serves static assets.
2. **React (`19.3.0`):**
   - *What it is:* Component-based declarative UI library.
   - *Why it is used:* Supports stateful client workflows such as `AuthContext`, `CartContext`, multi-tab `SellerWorkspace`, and interactive Razorpay checkout handling.
   - *Where used & Role:* `frontend/features/*` and `frontend/components/*`; drives client interactivity and state synchronization.
3. **TypeScript (`^5`):**
   - *What it is:* Statically typed superset of JavaScript.
   - *Why it is used:* Prevents schema mismatch bugs between FastAPI Pydantic responses and React component props.
   - *Where used & Role:* Entire `frontend/` codebase; validated via `npx tsc --noEmit`.
4. **Python (`3.13`) & FastAPI:**
   - *What it is:* High-productivity typed Python runtime and ASGI web framework with Pydantic v2 validation and automatic OpenAPI generation.
   - *Why it is used:* Provides rapid API development, strict request/response schema enforcement (`ConfigDict(extra="forbid")`), dependency injection for RBAC, and async background lifespan tasks.
   - *Where used & Role:* Entire `backend/app/`; serves REST APIs at `/api/v1/*` and `/health`.
5. **PostgreSQL & Neon (`psycopg` v3):**
   - *What it is:* ACID-compliant relational database hosted on Neon serverless PostgreSQL.
   - *Why it is used:* Enforces row-level locking (`SELECT ... FOR UPDATE`), partial unique indexes, `CHECK` constraints, and multi-instance rate limiting (`ON CONFLICT DO UPDATE`). `config.py` explicitly mandates Neon PostgreSQL (`sslmode=require`) outside `test` mode.
   - *Where used & Role:* `backend/app/db/session.py` and all persistence models; serves as the single authoritative data store.
6. **SQLAlchemy (`2.0`) & Alembic:**
   - *What it is:* Python SQL toolkit/ORM and database migration engine.
   - *Why it is used:* Maps Python domain models cleanly to relational tables and tracks incremental schema evolution without manual SQL edits.
   - *Where used & Role:* `backend/app/models/*` and `backend/migrations/versions/*` (single linear head `50c3f1f37210`).
7. **JWT (`joserfc`), Argon2id (`argon2-cffi`), & Google OAuth (`Authlib`):**
   - *What it is:* Cryptographic token library (`joserfc`), memory-hard password hashing (`argon2-cffi`), and OAuth/OIDC client (`Authlib`).
   - *Why it is used:* Separates short-lived stateless access tokens (15-min HS256 JWT in memory) from revocable `HttpOnly` refresh sessions in PostgreSQL, resists GPU password cracking, and enables federated Google login with PKCE.
   - *Where used & Role:* `backend/app/core/security.py`, `auth_service.py`, `google_oauth_service.py`.
8. **Razorpay SDK (`razorpay` + Standard Checkout JS):**
   - *What it is:* Indian online payment gateway SDK and browser checkout widget.
   - *Why it is used:* Handles INR subunit order creation, client payment modal, HMAC-SHA256 callback verification, server-side `payment.fetch()` confirmation, and raw-body webhook reconciliation.
   - *Where used & Role:* `backend/app/services/payment_service.py` and `frontend/app/checkout/page.tsx`.
9. **Fernet (`cryptography.fernet`):**
   - *What it is:* Authenticated symmetric encryption scheme (AES-128-CBC + HMAC-SHA256).
   - *Why it is used:* Encrypts seller coupon codes and promotional entitlement codes before database insertion so plaintext vouchers are never stored at rest.
   - *Where used & Role:* `backend/app/core/security.py`, `seller_service.py`, `marketplace_service.py`.
10. **Docker & Docker Compose:**
    - *What it is:* Container packaging and multi-service orchestration tools.
    - *Why it is used:* Standardizes local runtime environments for `backend` (port `8000`) and `frontend` (port `3000`) connected to Neon PostgreSQL.
    - *Where used & Role:* `docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile`.
11. **Pytest (Backend Testing):**
    - *What it is:* Python automated test framework.
    - *Why it is used:* Validates API contracts, OTP race conditions, refresh reuse detection, RBAC boundaries, cart merging, CSV validation, Alembic migrations, Razorpay state machines, and Neon integration.
    - *Where used & Role:* `backend/tests/*` (10 test modules, 73 tests).
12. **Playwright (Not Implemented):**
    - *Verification Note:* Playwright is **not** installed or configured in `frontend/package.json`, `backend/requirements.txt`, or any test directory. Browser-level UI automation remains a recommended future testing addition.

---

## 11. System Architecture

CouponMart follows a **layered modular monolith architecture** with strict separation between browser presentation, Next.js frontend orchestration, FastAPI REST API endpoints, transactional domain services, Neon PostgreSQL persistence, and external service providers.

```mermaid
flowchart TB
    User["User Browser\n(Guest / Buyer / Seller / Admin)"]

    subgraph Frontend["Frontend Tier — Next.js 16 + React 19 (:3000)"]
        SSR["App Router Server Components\n(marketplaceServer.ts)"]
        ClientUI["Client Features & Contexts\n(AuthContext, CartContext, SellerWorkspace, Checkout)"]
        AxiosClient["Axios API Client\n(services/api.ts + Single-Flight Refresh)"]
    end

    subgraph Backend["Backend Tier — FastAPI (:8000)"]
        Middleware["CORS, GZip & Security Headers Middleware\n(+ 60s Reservation Cleanup Task)"]
        Routers["REST Routers (/api/v1/* & /health)\nauth, users, dashboard, marketplace, cart, seller, orders, payments"]
        Deps["Auth & RBAC Dependencies\n(get_current_user, require_permissions, CSRF check)"]
        Services["Business Logic Services\nauth, google_oauth, marketplace, cart, seller, order, payment, audit, rate_limit"]
        Cache["In-Process TTL Cache\n(PublicMarketplaceCache)"]
        Security["Security & Crypto Core\n(Argon2id, joserfc JWT, HMAC-SHA256, Fernet)"]
    end

    subgraph Persistence["Database Tier — Neon PostgreSQL"]
        NeonDB[("Neon PostgreSQL\n24 Relational Tables\n(SQLAlchemy 2.0 + Alembic)")]
    end

    subgraph External["External Service Integrations"]
        Razorpay["Razorpay Gateway\n(Orders API, Checkout Modal, Webhooks)"]
        Google["Google OAuth 2.0 / OIDC\n(Discovery + PKCE Token Exchange)"]
        Email["Email Provider\n(Resend / Brevo / SMTP)"]
    end

    User -->|"HTTP / HTTPS"| SSR
    User -->|"Interactive UI + Cookies"| ClientUI
    User -->|"Checkout Modal"| Razorpay
    SSR -->|"Server Fetch"| Routers
    ClientUI --> AxiosClient
    AxiosClient -->|"JSON + Bearer JWT + HttpOnly Cookies"| Middleware
    Middleware --> Routers
    Routers --> Deps
    Deps --> Services
    Services --> Cache
    Services --> Security
    Services -->|"psycopg TLS (sslmode=require)"| NeonDB
    Services -->|"Order Create / Fetch"| Razorpay
    Razorpay -->|"Signed Webhook POST"| Routers
    Services -->|"OIDC + PKCE"| Google
    Services -->|"OTP Emails"| Email
```

### Layer Responsibilities

1. **Presentation Layer (Browser & UI Components):** Renders responsive storefronts, interactive filter bars, cart views, Razorpay payment modal triggers, and role-based workspace shells (`frontend/app/` and `frontend/components/`).
2. **Frontend Application Layer (Next.js 16 + React 19):** Performs SSR pre-fetching for public marketplace pages (`fetchHomepageServer`, `fetchListingsServer`), keeps JWT access tokens strictly in React memory (`AuthContext`), handles single-flight 401 token refresh (`services/api.ts`), and synchronizes cart state (`CartContext`).
3. **Backend API Layer (FastAPI Routers & Middleware):** Applies `GZipMiddleware`, strict `CORSMiddleware`, `security_headers_middleware` (`X-Content-Type-Options`, `X-Frame-Options`, `Cache-Control: no-store` on private prefixes), structured exception handlers, and routes under `/api/v1/*` plus `/health`.
4. **Business Logic Layer (Services & Security Core):** Encapsulates transactional workflows across `auth_service.py`, `google_oauth_service.py`, `marketplace_service.py`, `cart_service.py`, `seller_service.py`, `order_service.py`, `payment_service.py`, `rate_limit_service.py`, `audit_service.py`, and `email_service.py`.
5. **Database and Persistence Layer (SQLAlchemy 2.0 + Alembic + Neon PostgreSQL):** Enforces relational schema integrity, row-level locking (`FOR UPDATE`), partial unique constraints, check constraints, and schema migrations across 24 tables.
6. **External Service Integrations:** Connects to **Razorpay** (order creation, server `payment.fetch()`, webhook HMAC), **Google OAuth 2.0 / OIDC** (OIDC discovery and code exchange), and **Resend / Brevo / SMTP** (OTP verification email dispatch).

---

## 12. System Modules

### 12.1 Authentication Module

- **Purpose:** Manage user registration, email verification, credential sign-in, Google OAuth login, rotating sessions, and logout.
- **Main Responsibilities:** Validate passwords and email normalization, generate/verify 6-digit OTPs, hash passwords with Argon2id, issue HS256 JWTs and rotating `HttpOnly` refresh cookies, detect refresh token reuse, enforce PostgreSQL rate limits, and log audit events.
- **Input:** Registration details, 6-digit OTP, login credentials (`remember_me`), Google OAuth callback `code`/`state`, refresh cookie.
- **Processing:** Checks rate limits, validates password/OTP hashes using constant-time digest comparison, rotates `auth_sessions` inside `FOR UPDATE` transactions, revokes token family on reuse, and validates OIDC ID token claims (`iss`, `aud`, `nonce`, `exp`, `email_verified`).
- **Output:** Masked verification responses, `AuthResponse` (access JWT + serialized `UserOut`), `HttpOnly` cookies (`couponmart_refresh_token`, `couponmart_google_oauth_state`), and `cm_has_session` indicator cookie.
- **Related APIs & Frontend Pages:** `/api/v1/auth/{register,verify-email,resend-verification,login,refresh,logout,me,providers,google/login,google/callback}`; `/register`, `/verify-email`, `/login`.
- **Related Database Entities:** `users`, `roles`, `user_roles`, `email_verification_codes`, `auth_sessions`, `auth_audit_events`, `rate_limit_buckets`.

### 12.2 Buyer Module

- **Purpose:** Enable buyers to discover deals, curate wishlists, track notifications, manage account profile, and view purchased/unlocked coupons.
- **Main Responsibilities:** Browse homepage sections, filter/sort listings, save/remove wishlist items, fetch unread notifications, update display name, and view purchased orders/coupons.
- **Input:** Search queries, filter params (`category`, `brand`, `coupon_type`, `offer_format`, `min_discount`, `min_price`, `max_price`, `sort`, `page`), wishlist listing IDs, profile `full_name`.
- **Processing:** Queries active non-expired stock-bearing listings (merging `is_wishlisted` per user outside anonymous cache), validates ownership on personal notifications/orders/coupons.
- **Output:** Paginated `ListingSearchResponse`, `ListingDetailOut`, `WishlistItemOut`, `NotificationsListResponse`, `BuyerCouponEntryOut`.
- **Related APIs & Frontend Pages:** `/api/v1/marketplace/*`, `/api/v1/users/me*`; `/`, `/offers`, `/search`, `/categories/*`, `/brands/*`, `/coupons/[slug]`, `/dashboard`, `/dashboard/wishlist`, `/dashboard/settings`, `/dashboard/coupons`.
- **Related Database Entities:** `categories`, `brands`, `catalog_products`, `coupon_listings`, `wishlist_items`, `user_notifications`, `users`.

### 12.3 Seller Module

- **Purpose:** Allow verified buyers to onboard as sellers and manage coupon listings, encrypted inventory vaults, CSV bulk imports, and seller sales visibility.
- **Main Responsibilities:** Activate `SellerProfile` (`SELLER` role appended while preserving `BUYER`), create/update listings, upload CSV voucher batches, preview row validation, commit encrypted units, convert showcase listings, and list sales order lines.
- **Input:** Activation store profile, listing metadata + coupon codes (`list[str]`), CSV file (`multipart/form-data`, <= 1 MB, <= 500 rows) or JSON `csv_content`, listing updates.
- **Processing:** Enforces `SELLER_ACCESS` / `SELLER_MANAGE_LISTINGS` and listing ownership (`seller_id == user.id`), encrypts codes via Fernet, hashes codes via keyed HMAC-SHA256 for uniqueness, rejects placeholder/duplicate/expired CSV rows, and masks stored codes to `****XXXX`.
- **Output:** `SellerActivateResponse` (with refreshed JWT roles), `SellerDashboardSummaryOut`, `SellerListingOut`, `SellerInventoryUnitOut`, `SellerCsvPreviewOut`, `SellerCsvConfirmOut`, `SellerOrderLineOut`.
- **Related APIs & Frontend Pages:** `/api/v1/seller/{status,activate,profile,dashboard,listings*,orders,inventory/csv-template}`; `/dashboard/settings`, `/dashboard/seller`.
- **Related Database Entities:** `seller_profiles`, `user_roles`, `coupon_definitions`, `coupon_listings`, `coupon_inventory_items`, `order_items`, `orders`.

### 12.4 Admin Module

- **Purpose:** Provide the RBAC foundation, role-guarded workspace routes, and configurable listing approval policy (`SELLER_LISTINGS_REQUIRE_ADMIN_APPROVAL`) for platform administration.
- **Main Responsibilities:** Enforce `ADMIN_ACCESS` and `SUPER_ADMIN_ACCESS` permissions on protected dashboard verification routes and allow `ADMIN`/`SUPER_ADMIN` to inspect user profiles by ID (`GET /api/v1/users/{user_id}`); route newly published seller listings to `PENDING_REVIEW` if approval policy is enabled.
- **Input:** Bearer JWT targeting `/api/v1/dashboard/admin`, `/api/v1/dashboard/super-admin`, or `/api/v1/users/{user_id}`.
- **Processing:** Validates JWT session and checks `ROLE_PERMISSIONS` (`admin:access` / `super_admin:access`); logs `AUTHORIZATION_DENIED` to `auth_audit_events` on unauthorized attempts.
- **Output:** `DashboardPanelResponse` or `UserOut`; HTTP `403 FORBIDDEN` for non-admin roles.
- **Related APIs & Frontend Pages:** `/api/v1/dashboard/admin`, `/api/v1/dashboard/super-admin`, `/api/v1/users/{user_id}`; `/dashboard/admin`, `/dashboard/super-admin`.
- **Related Database Entities:** `roles`, `user_roles`, `users`, `auth_audit_events`.
- **Scope Note:** Full administrative moderation endpoints (listing approval/rejection UI, user suspension, KYC review) are **not yet implemented** and remain deferred to future phases.

### 12.5 Coupon Management Module

- **Purpose:** Model standardized catalog taxonomy, coupon definitions, listing lifecycles, offer formats, and two-mode encrypted inventory pools.
- **Main Responsibilities:** Maintain 2-level category trees, brand metadata, catalog products, 11 `offer_format` types, 4 `coupon_type` categories, active schedule windows (`starts_at`, `expires_at`), and strict isolation between `REAL` (`ENCRYPTED_CODE_VAULT`) and `INTERNAL_ENTITLEMENT` (`PROMO_ENTITLEMENT`) inventory.
- **Input:** Catalog taxonomy queries, listing creation/update payloads, promotional banner schedules.
- **Processing:** Computes discount percentage (`(face_value - selling_price) / face_value`), filters active inventory counts via SQL subqueries, invalidates `PublicMarketplaceCache` on mutations.
- **Output:** Public catalog views without plaintext codes and seller vault projections with masked `code_hint`.
- **Related APIs & Frontend Pages:** `/api/v1/marketplace/*`, `/api/v1/seller/listings*`; `/categories/*`, `/brands/*`, `/coupons/[slug]`.
- **Related Database Entities:** `categories`, `brands`, `catalog_products`, `promotional_banners`, `coupon_definitions`, `coupon_listings`, `coupon_inventory_items`.

### 12.6 Cart and Order Module

- **Purpose:** Manage guest and authenticated shopping carts, login cart merging, atomic inventory reservation, and order lifecycle state transitions.
- **Main Responsibilities:** Create guest carts with hashed cookie tokens (14-day expiry), enforce quantity cap (`CART_MAX_QUANTITY_PER_ITEM=10`), detect price/availability changes, merge guest carts into user carts on login, prevent self-purchase and mixed `REAL`/`INTERNAL_ENTITLEMENT` checkouts, convert carts into idempotent orders, cancel unpaid orders, and run background 60-second cleanup for expired 15-minute holds.
- **Input:** `listing_id`, `quantity`, `cart_item_id`, `idempotency_key`, `order_id`, celebration acknowledgment `phase`.
- **Processing:** Acquires `FOR UPDATE` row locks on carts, listings, and `AVAILABLE` inventory units, transitions units to `RESERVED`, updates `SOLD_OUT` status if zero units remain, and restores `AVAILABLE` + `ACTIVE` on cancellation or expiration.
- **Output:** `CartOut`, `CartMergeResponse`, `OrderOut`.
- **Related APIs & Frontend Pages:** `/api/v1/cart*`, `/api/v1/orders*`; `/cart`, `/checkout`, `/dashboard/orders`.
- **Related Database Entities:** `carts`, `cart_items`, `orders`, `order_items`, `coupon_inventory_items`.

### 12.7 Payment Module

- **Purpose:** Integrate Razorpay Standard Checkout securely with server-side validation, idempotency, and asynchronous webhook reconciliation.
- **Main Responsibilities:** Expose public gateway readiness (`GET /api/v1/payments/config` without leaking secrets), create/reuse Razorpay orders in integer paise subunits, verify callback HMAC-SHA256 signatures, confirm remote status via `client.payment.fetch()`, record user dismissals/failures, and reconcile `payment.captured`, `order.paid`, `payment.failed`, `refund.processed`, and `payment.refunded` webhooks.
- **Input:** `RazorpayCreateOrderRequest`, `RazorpayVerifyPaymentRequest`, `RazorpayFailureRequest`, raw webhook payload + `X-Razorpay-Signature` + `X-Razorpay-Event-Id`.
- **Processing:** Validates amount/currency against persisted order, performs cryptographic HMAC checks, avoids holding DB locks across Razorpay HTTP calls, deduplicates webhook events via `event_dedupe_key`, prevents resurrection of `CANCELLED` orders, and fulfills orders atomically (`RESERVED -> SOLD`, `PENDING_PAYMENT -> COMPLETED`).
- **Output:** `PaymentConfigOut`, `RazorpayCheckoutOrderOut`, `OrderOut`, `WebhookAckOut`.
- **Related APIs & Frontend Pages:** `/api/v1/payments/{config,razorpay/create-order,razorpay/verify,razorpay/fail,razorpay/webhook}`; `/checkout`, `/checkout/success`.
- **Related Database Entities:** `payment_records`, `payment_webhook_events`, `orders`, `coupon_inventory_items`, `user_notifications`, `auth_audit_events`.

### 12.8 Coupon Redemption Module

- **Purpose:** Deliver purchased coupon credentials safely post-settlement and manage on-platform redemption of internal promotional entitlements.
- **Main Responsibilities:** Gate decrypted voucher reveal strictly to orders with `order_status in ('PAID', 'COMPLETED')` and `payment_status == 'CAPTURED'`, decrypt `code_ciphertext` via Fernet for `/dashboard/coupons`, generate `PromoEntitlement` records during fulfillment of `INTERNAL_ENTITLEMENT` orders, and validate/record entitlement redemption with minimum-spend checks and unique receipt codes (`CM-RCPT-...`).
- **Input:** Authenticated buyer request (`GET /api/v1/users/me/coupons`), `RedeemEntitlementRequest` (`purchase_amount`, `reference`).
- **Processing:** Checks order capture status and entitlement ownership/expiry/`min_purchase_amount`, transitions entitlement `ISSUED -> REDEEMED`, creates receipt code and notification.
- **Output:** `list[BuyerCouponEntryOut]` (returning `SEALED_AWAITING_PAYMENT` with empty codes if unpaid, or `AVAILABLE_FOR_REDEMPTION` with decrypted codes if captured) and `PromoEntitlementOut`.
- **Related APIs & Frontend Pages:** `/api/v1/users/me/coupons`, `/api/v1/users/me/entitlements/{id}/redeem`; `/dashboard/coupons`, `/checkout/success`.
- **Related Database Entities:** `coupon_inventory_items`, `promo_entitlements`, `orders`, `order_items`, `payment_records`, `user_notifications`.

---

## 13. User Roles and Responsibilities

CouponMart enforces role-based access control (RBAC) in `backend/app/core/permissions.py` and `backend/app/api/dependencies/auth.py` using normalized `roles` and `user_roles` tables. Public registration and Google OAuth sign-up strictly assign only `BUYER`.

| Role | Assigned By | Granted Permissions (`Permission` Enum) | Primary Responsibilities & Access Scope |
| --- | --- | --- | --- |
| **Guest Visitor** | Unauthenticated | None (Public endpoints only) | Browse marketplace homepage, categories, brands, search, offer details; manage cookie-backed guest cart (`/api/v1/cart*`). |
| **`BUYER`** | Default on `/register` & Google OAuth | `buyer:access`, `profile:read`, `profile:update`, `wishlist:manage`, `cart:checkout` | Verify email, sign in, manage profile/wishlist/notifications, merge cart, complete Razorpay checkout, cancel/retry unpaid orders, view/redeem unlocked coupons (`/dashboard`, `/checkout`). |
| **`SELLER`** | Self-service `POST /api/v1/seller/activate` (retains `BUYER`) | All `BUYER` permissions + `seller:access`, `seller:manage_listings` | Manage `SellerProfile`, create/edit/publish/pause coupon listings, upload and validate CSV voucher batches, convert showcase listings, view masked vault units and seller sales (`/dashboard/seller`). |
| **`ADMIN`** | Database / administrative seed only | `buyer:access`, `admin:access`, `profile:read`, `profile:update`, `wishlist:manage`, `cart:checkout` | Access `/dashboard/admin` verification panel and read any user's profile via `GET /api/v1/users/{user_id}`. (Listing moderation & user suspension UI/APIs deferred.) |
| **`SUPER_ADMIN`** | Database / administrative seed (or legacy `is_superuser` migration) | All `BUYER`, `SELLER`, and `ADMIN` permissions + `super_admin:access` | Highest-privilege role; passes `/api/v1/dashboard/super-admin` and all role checks. (Governance UI/APIs deferred.) |

### RBAC Enforcement Mechanism

- Every protected FastAPI route injects `get_current_user` (which verifies the HS256 JWT signature, `iss`, `aud`, `exp`, `type="access"`, active non-revoked `AuthSession`, `is_email_verified=True`, and `account_status="ACTIVE"`).
- `require_permissions(...)` and `require_roles(...)` evaluate `resolve_permissions(current_user.role_names)` on the backend and write an `AUTHORIZATION_DENIED` entry into `auth_audit_events` on `403 FORBIDDEN`.
- Frontend `DashboardShell` checks permissions for UX feedback, while backend dependencies remain the authoritative enforcement boundary.

---

## 14. UML Use Case Diagram

Because GitHub Markdown Mermaid does not provide a native UML use-case stick-figure syntax, the following flowchart models actors, system boundary, and verified system use cases.

```mermaid
flowchart LR
    Guest["Guest Visitor"]
    Buyer["Buyer (BUYER)"]
    Seller["Seller (SELLER)"]
    Admin["Administrator (ADMIN / SUPER_ADMIN)"]
    Razorpay(["Razorpay Gateway"])
    Google(["Google OAuth / OIDC"])
    EmailSvc(["Email Provider"])

    subgraph System["Online Coupon Marketplace (CouponMart)"]
        UC1(("Register & Verify Email OTP"))
        UC2(("Sign In / Refresh / Logout"))
        UC3(("Sign In with Google OAuth"))
        UC4(("Browse, Filter & Search Coupons"))
        UC5(("Manage Guest / User Cart"))
        UC6(("Manage Wishlist & Notifications"))
        UC7(("Checkout & Pay via Razorpay"))
        UC8(("Cancel / Retry Unpaid Order"))
        UC9(("View Unlocked Codes & Redeem Entitlement"))
        UC10(("Activate Seller Profile"))
        UC11(("Create / Edit / Publish Listings"))
        UC12(("Upload & Validate CSV Inventory"))
        UC13(("Verify Admin Panel & Read User Profile"))
        UC14(("Listing Moderation & KYC [Deferred]"))
    end

    Guest --> UC1
    Guest --> UC3
    Guest --> UC4
    Guest --> UC5

    Buyer --> UC2
    Buyer --> UC3
    Buyer --> UC4
    Buyer --> UC5
    Buyer --> UC6
    Buyer --> UC7
    Buyer --> UC8
    Buyer --> UC9
    Buyer --> UC10

    Seller -.->|"inherits BUYER"| Buyer
    Seller --> UC11
    Seller --> UC12

    Admin --> UC2
    Admin --> UC13
    Admin -.-> UC14

    UC1 --- EmailSvc
    UC3 --- Google
    UC7 --- Razorpay
```

### Actors and Use Cases Explained

- **Guest Visitor:** Interacts with public discovery (`UC4`), cart (`UC5`), registration (`UC1`), and Google OAuth (`UC3`).
- **Buyer (`BUYER`):** Authenticated verified user managing wishlist/notifications (`UC6`), Razorpay checkout (`UC7`), order lifecycle (`UC8`), coupon retrieval/redemption (`UC9`), and seller onboarding (`UC10`).
- **Seller (`SELLER`):** Inherits all `BUYER` capabilities and owns listing management (`UC11`) and encrypted CSV inventory operations (`UC12`).
- **Administrator (`ADMIN` / `SUPER_ADMIN`):** Verified access to role-protected panels and user lookup (`UC13`); full listing moderation and KYC (`UC14`) are represented as deferred scope.
- **External Actors:** Email Provider (`Resend`/`Brevo`/`SMTP`) delivers OTP emails; Google OIDC authenticates federated logins; Razorpay handles payment checkout and webhook confirmation.

---

## 15. Data Flow Diagram (DFD)

### 15.1 Context-Level DFD (Level 0)

```mermaid
flowchart LR
    GuestBuyer["Guest / Buyer"]
    Seller["Seller"]
    Admin["Administrator"]
    Razorpay["Razorpay Gateway"]
    Google["Google OAuth 2.0"]
    Email["Email Service (Resend/Brevo/SMTP)"]

    System(("0.0\nOnline Coupon\nMarketplace\n(CouponMart)"))

    GuestBuyer -->|"Registration, Login, Search,\nCart Actions, Checkout Request"| System
    System -->|"Catalog Data, JWT/Cookies,\nOrder Status, Decrypted Coupons"| GuestBuyer

    Seller -->|"Onboarding Terms, Listing Details,\nCoupon Codes / CSV Batches"| System
    System -->|"Masked Code Hints, Stock Counts,\nSeller Order Summaries"| Seller

    Admin -->|"Role Credentials, Panel & User Queries"| System
    System -->|"RBAC Panel Status, User Profile"| Admin

    System -->|"Order Amount (Paise), Payment Fetch"| Razorpay
    Razorpay -->|"Payment Signature & Signed Webhooks"| System

    System -->|"PKCE Auth Request & Code Exchange"| Google
    Google -->|"Verified OIDC ID Token"| System

    System -->|"6-Digit OTP Email Payload"| Email
```

**Context-Level Explanation:** The CouponMart application acts as a single centralized process (`0.0`) mediating interactions among three user roles (`Guest / Buyer`, `Seller`, `Administrator`) and three external services (`Razorpay`, `Google OAuth 2.0`, `Email Service`). No plaintext coupon secrets leave the system before verified payment capture.

### 15.2 Level 1 DFD

```mermaid
flowchart TB
    Buyer(["Buyer / Guest"])
    Seller(["Seller"])
    Admin(["Admin"])
    ExtEmail(["Email Provider"])
    ExtGoogle(["Google OIDC"])
    ExtRzp(["Razorpay"])

    P1["1.0\nAuthentication &\nSession Control"]
    P2["2.0\nMarketplace Catalog\n& Discovery"]
    P3["3.0\nSeller Listing &\nEncrypted Vault"]
    P4["4.0\nCart & Order\nReservation"]
    P5["5.0\nPayment Processing\n& Webhooks"]
    P6["6.0\nCoupon Delivery\n& Redemption"]
    P7["7.0\nRBAC & Admin\nAccess Check"]

    DS1[("D1: users, roles,\nauth_sessions, otp,\naudit, rate_limits")]
    DS2[("D2: categories, brands,\nproducts, banners,\nlistings, wishlist")]
    DS3[("D3: seller_profiles,\ncoupon_inventory_items")]
    DS4[("D4: carts, cart_items,\norders, order_items")]
    DS5[("D5: payment_records,\npayment_webhook_events,\npromo_entitlements")]

    Buyer -->|"Credentials / OTP / OAuth"| P1
    P1 -->|"OTP Email"| ExtEmail
    P1 <-->|"PKCE / ID Token"| ExtGoogle
    P1 <--> DS1
    P1 -->|"JWT + Refresh Cookie"| Buyer

    Buyer -->|"Search / Filters / Wishlist"| P2
    P2 <--> DS2
    P2 <--> DS3
    P2 -->|"Offer Cards & Details (No Secret Codes)"| Buyer

    Seller -->|"Listing + Codes / CSV"| P3
    P3 -->|"Fernet Encrypt + HMAC Hash"| DS3
    P3 <--> DS2
    P3 -->|"Masked Hints & Stock Stats"| Seller

    Buyer -->|"Add/Update Cart & Checkout Init"| P4
    P4 <--> DS4
    P4 <-->|"Lock AVAILABLE -> RESERVED"| DS3
    P4 -->|"Order Summary"| Buyer

    P4 -->|"Order Total & Receipt"| P5
    P5 <-->|"Create Order / Verify / Fetch"| ExtRzp
    ExtRzp -->|"HMAC Webhook"| P5
    P5 <--> DS5
    P5 -->|"Capture -> SOLD & Complete"| DS4
    P5 -->|"Release -> SOLD"| DS3

    Buyer -->|"View My Coupons / Redeem"| P6
    P6 <--> DS5
    P6 <-->|"Fernet Decrypt After Capture"| DS3
    P6 -->|"Unlocked Codes / Receipt"| Buyer

    Admin -->|"Panel / User Read"| P7
    P7 <--> DS1
    P7 -->|"Authorization Response"| Admin
```

**Level 1 Data Stores & Flows:**
- **D1 (`users`, `roles`, `user_roles`, `email_verification_codes`, `auth_sessions`, `auth_audit_events`, `rate_limit_buckets`):** Stores identity, role assignments, hashed OTPs, rotating sessions, audit trails, and rate-limit buckets.
- **D2 (`categories`, `brands`, `catalog_products`, `promotional_banners`, `coupon_definitions`, `coupon_listings`, `wishlist_items`, `user_notifications`):** Stores public catalog hierarchy, active listings, wishlists, and notifications.
- **D3 (`seller_profiles`, `coupon_inventory_items`):** Stores seller accounts and Fernet-encrypted coupon inventory units (`code_ciphertext`, `code_hash`, `code_hint`).
- **D4 (`carts`, `cart_items`, `orders`, `order_items`):** Stores persistent guest/user carts and reserved/completed orders.
- **D5 (`payment_records`, `payment_webhook_events`, `promo_entitlements`):** Stores Razorpay attempts, deduplicated webhook logs, and issued/redeemed internal entitlements.

---

## 16. Entity Relationship Diagram (ERD)

The following Mermaid ERD reflects all **24 tables** verified in `backend/app/models/` and `backend/app/db/base.py`.

```mermaid
erDiagram
    users ||--o{ user_roles : "has"
    roles ||--o{ user_roles : "assigned_to"
    users ||--o{ email_verification_codes : "receives"
    users ||--o{ auth_sessions : "owns"
    users ||--o{ auth_audit_events : "triggers"
    users ||--o| seller_profiles : "activates"
    users ||--o{ carts : "owns"
    users ||--o{ orders : "places"
    users ||--o{ payment_records : "pays"
    users ||--o{ wishlist_items : "saves"
    users ||--o{ user_notifications : "receives"
    users ||--o{ promo_entitlements : "holds"

    categories ||--o{ categories : "parent_of"
    categories ||--o{ brands : "primary_for"
    categories ||--o{ catalog_products : "classifies"
    brands ||--o{ catalog_products : "owns"

    seller_profiles ||--o{ coupon_listings : "publishes"
    coupon_definitions ||--o{ coupon_listings : "defines"
    brands ||--o{ coupon_listings : "featured_on"
    categories ||--o{ coupon_listings : "categorizes"
    catalog_products ||--o{ coupon_listings : "referenced_by"

    coupon_listings ||--o{ coupon_inventory_items : "contains"
    coupon_listings ||--o{ wishlist_items : "wishlisted_in"
    coupon_listings ||--o{ cart_items : "added_to"
    coupon_listings ||--o{ order_items : "ordered_as"

    carts ||--o{ cart_items : "holds"
    orders ||--o{ order_items : "contains"
    orders ||--o{ payment_records : "settled_by"
    order_items ||--o{ coupon_inventory_items : "allocates"
    order_items ||--o{ promo_entitlements : "issues"
    coupon_inventory_items ||--o| promo_entitlements : "backs"

    users {
        int id PK
        string full_name
        string email UK
        string google_sub UK
        string password_hash
        boolean is_email_verified
        string account_status
    }
    roles {
        int id PK
        string name UK
    }
    user_roles {
        int id PK
        int user_id FK
        int role_id FK
        int assigned_by FK
    }
    seller_profiles {
        int id PK
        int user_id FK
        string display_name
        string seller_status
        boolean is_demo_showcase
    }
    categories {
        int id PK
        string name
        string slug UK
        int parent_id FK
    }
    brands {
        int id PK
        string name UK
        string slug UK
        int primary_category_id FK
    }
    catalog_products {
        int id PK
        int brand_id FK
        int category_id FK
        string slug UK
        string coupon_type
    }
    coupon_listings {
        int id PK
        string slug UK
        int seller_id FK
        int seller_profile_id FK
        int coupon_definition_id FK
        int brand_id FK
        int category_id FK
        decimal selling_price
        string listing_status
        string offer_format
        datetime expires_at
    }
    coupon_inventory_items {
        int id PK
        int listing_id FK
        text code_ciphertext
        string code_hash
        string code_hint
        string inventory_mode
        string inventory_status
        int order_item_id FK
    }
    carts {
        string id PK
        string cart_scope
        int user_id FK
        string guest_token_hash UK
        string status
    }
    cart_items {
        int id PK
        string cart_id FK
        int listing_id FK
        int quantity
        decimal unit_price_snapshot
    }
    orders {
        int id PK
        string order_number UK
        int buyer_id FK
        string order_status
        string order_mode
        decimal total_amount
        string idempotency_key
    }
    order_items {
        int id PK
        int order_id FK
        int listing_id FK
        int seller_id FK
        int quantity
        decimal line_total
    }
    payment_records {
        int id PK
        int order_id FK
        int user_id FK
        string provider_order_id UK
        string provider_payment_id UK
        string payment_status
        int amount_subunits
    }
    payment_webhook_events {
        int id PK
        string event_dedupe_key UK
        string event_type
        string processing_status
    }
    promo_entitlements {
        int id PK
        int order_id FK
        int order_item_id FK
        int inventory_item_id FK
        int buyer_id FK
        string entitlement_status
        string redemption_receipt_code UK
    }
```

**ERD Notes:** Three auxiliary operational tables (`promotional_banners`, `rate_limit_buckets`, `auth_audit_events`) are also present in the schema; `promotional_banners.created_by_user_id` optionally references `users.id`, while `rate_limit_buckets` is a standalone keyed counter table.

---

## 17. Database Design

### Database Engine and Connection Architecture

- **Engine:** Neon Serverless PostgreSQL accessed via **SQLAlchemy 2.0** (`SessionLocal` synchronous engine) and the **`psycopg` (v3)** driver.
- **Connection Pooling (`backend/app/db/session.py`):** Configured with `pool_pre_ping=True`, `pool_size=10`, `max_overflow=10`, `pool_recycle=180`, `pool_timeout=30`, and `connect_timeout=10`.
- **Runtime Validation (`backend/app/core/config.py`):** Outside `ENVIRONMENT="test"`, `Settings.validate_database_configuration()` rejects SQLite, `localhost`, `127.0.0.1`, `db`, `postgres`, and any `.neon.tech` URL lacking `sslmode` in `{"require", "verify-ca", "verify-full"}`.
- **Migrations:** Managed exclusively by **Alembic** (`backend/migrations/`), verified with a single linear head (`50c3f1f37210`) across 12 migration scripts.

### Verified Database Entities (24 Tables)

| Table Name | Primary Key | Key Foreign Keys & Constraints | Purpose |
| --- | --- | --- | --- |
| `users` | `id` (Int) | Unique `email`, `google_sub`; `CHECK` lowercase email & valid `account_status` | Stores buyer/seller/admin accounts, Argon2id password hashes, and verification state. |
| `roles` | `id` (Int) | Unique `name`; `CHECK` role in `('BUYER','SELLER','ADMIN','SUPER_ADMIN')` | Normalized RBAC role catalog. |
| `user_roles` | `id` (Int) | FK `user_id -> users.id`, `role_id -> roles.id`, `assigned_by -> users.id`; Unique `(user_id, role_id)` | Many-to-many user-to-role assignments with audit reason. |
| `email_verification_codes` | `id` (Int) | FK `user_id -> users.id`; Partial unique index `uq_active_email_code_per_user_purpose`; `CHECK` attempts | Stores salted HMAC-SHA256 6-digit OTPs, expiry, and attempt counters. |
| `auth_sessions` | `id` (UUID Str 36) | FK `user_id -> users.id`; Unique `refresh_token_hash`; Index `(user_id, revoked_at)` | Stores rotating refresh session hashes, `token_family_id`, and revocation reasons. |
| `auth_audit_events` | `id` (Int) | FK `user_id -> users.id` (`SET NULL`); `CHECK` outcome in `('SUCCESS','FAILURE','DENIED')` | Records security events (logins, OTPs, RBAC denials, payments) without secrets. |
| `rate_limit_buckets` | `bucket_key` (Str 191) | Index `window_expires_at` | Multi-instance distributed rate-limit counters updated atomically via `ON CONFLICT`. |
| `categories` | `id` (Int) | Unique `slug`; Self-FK `parent_id -> categories.id` | Two-level category taxonomy (9 departments + subcategories). |
| `brands` | `id` (Int) | Unique `name`, `slug`; FK `primary_category_id -> categories.id` | Approved marketplace brand directory (14 seeded brands). |
| `catalog_products` | `id` (Int) | Unique `slug`; FK `brand_id`, `category_id`; `CHECK` valid `coupon_type` | Standardized product templates linked to brands and categories. |
| `seller_profiles` | `id` (Int) | Unique FK `user_id -> users.id`; `CHECK` valid `seller_status` | Seller storefront metadata and `is_demo_showcase` flag. |
| `promotional_banners` | `id` (Int) | FK `created_by_user_id -> users.id`; `CHECK` valid `banner_type` | Homepage hero, secondary, deal-of-the-day, new arrivals, and trending banners. |
| `coupon_definitions` | `id` (Int) | FK `brand_id`, `category_id`, `catalog_product_id`, `created_by_user_id` | Reusable coupon specification metadata and standard terms. |
| `coupon_listings` | `id` (Int) | Unique `slug`; FK `seller_id`, `seller_profile_id`, `coupon_definition_id`, `brand_id`, `category_id`, `catalog_product_id`; `CHECK` `selling_price > 0`, `face_value >= selling_price`, valid `offer_format`/`listing_status`/`fulfillment_method`; Index `(listing_status, expires_at)` | Published/draft/paused/sold-out coupon listings visible on storefront and seller workspace. |
| `coupon_inventory_items` | `id` (Int) | FK `listing_id -> coupon_listings.id`, `order_item_id -> order_items.id`; Unique `(listing_id, code_hash)`; Composite indexes `(listing_id, inventory_mode, inventory_status)` & `(inventory_status, inventory_mode, listing_id, expires_at)` | Encrypted unit-level coupon vault (`code_ciphertext`, `code_hash`, `code_hint`, `REAL`/`INTERNAL_ENTITLEMENT`). |
| `promo_entitlements` | `id` (Int) | Unique `entitlement_code_hash`, `inventory_item_id`, `redemption_receipt_code`; FK `listing_id`, `order_id`, `order_item_id`, `buyer_id`, `brand_id`, `category_id` | CouponMart-issued promotional entitlements fulfilled post-payment and tracked through redemption. |
| `wishlist_items` | `id` (Int) | FK `user_id`, `listing_id`; Unique `(user_id, listing_id)` | Authenticated buyer saved listings. |
| `user_notifications` | `id` (Int) | FK `user_id`; Index `created_at`, `is_read` | Persistent buyer/seller notifications (`ORDER_CONFIRMED`, `SELLER_ORDER_PAID`, etc.). |
| `carts` | `id` (UUID Str 36) | FK `user_id`; Unique `guest_token_hash`; `CHECK` `cart_scope`, `status`; Index `(user_id, status)` | Guest and authenticated user shopping carts. |
| `cart_items` | `id` (Int) | FK `cart_id`, `listing_id`; Unique `(cart_id, listing_id)`; `CHECK` `quantity > 0` | Line items in carts with `unit_price_snapshot` for price-change alerts. |
| `orders` | `id` (Int) | Unique `order_number`, `(buyer_id, idempotency_key)`; FK `buyer_id`; `CHECK` `order_mode`, `order_status` | Buyer order headers, reservation deadlines, totals, and celebration acknowledgment timestamps. |
| `order_items` | `id` (Int) | FK `order_id`, `listing_id`, `seller_id`; `CHECK` `quantity > 0` | Immutable line-item snapshots (`listing_title_snapshot`, `brand_name_snapshot`, `unit_price`). |
| `payment_records` | `id` (Int) | FK `order_id`, `user_id`; Unique `provider_order_id`; Partial unique index `uq_payment_records_provider_payment_id`; `CHECK` valid `payment_status` | Razorpay order/payment references, integer subunits, verification timestamps, and failure reasons. |
| `payment_webhook_events` | `id` (Int) | Unique `event_dedupe_key`; `CHECK` `processing_status` | Deduplicated log of verified Razorpay webhook deliveries. |

---

## 18. Major Application Workflows

### 18.1 Buyer Registration and Login (Email/OTP & Google OAuth)

1. **Email Registration (`/register`):** The user submits full name, email, password, and confirmation. Backend validates complexity rules, enforces IP/email rate limits, checks email provider configuration, hashes the password with Argon2id, assigns `BUYER`, stores a salted HMAC-SHA256 6-digit OTP, and dispatches the verification email.
2. **Email Verification (`/verify-email`):** User enters the 6-digit OTP. Backend locks the user and active code row (`FOR UPDATE`), checks expiry (10 min) and attempts (max 5), marks `is_email_verified = true` and `account_status = 'ACTIVE'` atomically, and redirects to `/login` (does not auto-login).
3. **Credential Login (`/login`):** Backend checks account/IP failure rate limits, runs constant-time Argon2id check, verifies `ACTIVE` and verified status, creates an `AuthSession`, sets `couponmart_refresh_token` (`HttpOnly`) and `cm_has_session=1`, and returns short-lived JWT access token.
4. **Google OAuth (`/api/v1/auth/google/login` & `callback`):** Backend generates a PKCE `S256` challenge, seals state/nonce/verifier in a signed `HttpOnly` cookie, validates Google's OIDC ID token, links or creates a `BUYER` account (preserving any existing password hash), issues refresh session cookies, and redirects to `/dashboard`.

```mermaid
sequenceDiagram
    actor User as Buyer
    participant UI as Next.js Frontend
    participant API as FastAPI Auth Router
    participant DB as Neon PostgreSQL
    participant Mail as Resend/Brevo/SMTP

    User->>UI: Submit registration form
    UI->>API: POST /api/v1/auth/register
    API->>DB: Enforce rate limits + insert User (PENDING_VERIFICATION) + BUYER role + HMAC OTP
    API->>Mail: Send 6-digit verification OTP
    Mail-->>User: Deliver OTP email
    API-->>UI: 201 Created (masked email + cooldown)
    User->>UI: Enter 6-digit OTP
    UI->>API: POST /api/v1/auth/verify-email
    API->>DB: Lock row, verify OTP hash, set ACTIVE & consumed_at
    API-->>UI: 200 OK (redirect_to /login)
    User->>UI: Submit login credentials
    UI->>API: POST /api/v1/auth/login
    API->>DB: Verify Argon2id hash, create AuthSession
    API-->>UI: 200 OK (Access JWT in memory + HttpOnly Refresh Cookie)
```

### 18.2 Seller Registration and Verification

1. Authenticated `BUYER` visits `/dashboard` or `/dashboard/settings` (`BecomeSellerPanel`).
2. User submits store `display_name`, optional `bio`, and accepts seller transferability guidelines.
3. `POST /api/v1/seller/activate` creates `SellerProfile` (`ACTIVE`), assigns `SELLER` role while retaining `BUYER`, writes a `SELLER_ACTIVATED` notification and audit event, and returns a newly minted access JWT containing updated roles/permissions.
4. Note: Identity KYC document verification is not implemented in this phase (`BecomeSellerPanel.tsx` notes KYC belongs to a future phase).

### 18.3 Coupon Listing Creation & Bulk CSV Upload

1. Seller opens `/dashboard/seller` (`SellerWorkspace`) and fills out category, brand, optional catalog product, title, description, coupon type, offer format, face value, selling price, minimum purchase amount, optional `starts_at`, future `expires_at`, terms, restrictions, redemption instructions, transferability checkbox, and initial coupon codes (`1..500`).
2. `POST /api/v1/seller/listings` validates constraints, encrypts each code with Fernet, stores `code_hash` and masked `code_hint`, and sets status to `DRAFT`, `PENDING_REVIEW` (if `SELLER_LISTINGS_REQUIRE_ADMIN_APPROVAL=true`), or `ACTIVE`.
3. For bulk additions, the seller downloads `/api/v1/seller/inventory/csv-template`, uploads/pastes CSV rows to `csv-preview` (which validates headers, lengths, future expiry, duplicates, and placeholder rejections without writing to DB), and confirms via `csv-confirm` to encrypt and store `REAL` units (optionally converting showcase offers).

```mermaid
flowchart TD
    Start(["Seller Opens /dashboard/seller"]) --> Choice{"Creation Method"}
    Choice -->|"Single Listing Form"| Form["Enter Metadata, Price <= Face Value,\nFuture Expiry & Coupon Codes"]
    Form --> CreateAPI["POST /api/v1/seller/listings"]
    CreateAPI --> Encrypt1["Fernet Encrypt Codes + HMAC Hash\n+ Masked Hint (****XXXX)"]
    Encrypt1 --> StatusCheck{"publish_immediately?"}
    StatusCheck -->|"No"| Draft["Status: DRAFT"]
    StatusCheck -->|"Yes + Approval Flag"| Pending["Status: PENDING_REVIEW"]
    StatusCheck -->|"Yes + Direct"| Active["Status: ACTIVE (Public Cache Invalidated)"]

    Choice -->|"Bulk CSV Upload"| Csv["Upload/Paste CSV (<= 500 rows, <= 1 MB)"]
    Csv --> Preview["POST .../inventory/csv-preview\n(Check Header, Duplicates, Expiry, Placeholders)"]
    Preview -->|"Errors Found"| Fix["Display Row Errors & Block Confirm"]
    Preview -->|"All Rows Valid"| Confirm["POST .../inventory/csv-confirm"]
    Confirm --> Encrypt2["Store Encrypted REAL Inventory Units"]
```

### 18.4 Coupon Discovery

1. Visitors land on `/` (`MarketplaceHome` hydrated by `fetchHomepageServer`) or navigate to `/offers`, `/search`, `/categories/[slug]`, `/brands/[slug]`, or `/coupons/[slug]`.
2. Backend reads from `PublicMarketplaceCache` (or queries Neon PostgreSQL joining `_available_inventory_subquery`), enforcing `listing_status == 'ACTIVE'`, `starts_at <= now < expires_at`, and `available_quantity > 0`.
3. If `PROMO_ENTITLEMENTS_ENABLED` is `false` (default and enforced in production), sample showcase listings (`is_sample_showcase=True`) are excluded.
4. For authenticated users, wishlist flags (`is_wishlisted`) are overlaid dynamically without polluting the shared anonymous cache.

### 18.5 Shopping Cart Workflow

1. **Guest Cart:** When an unauthenticated visitor clicks "Add to Cart", `POST /api/v1/cart/items` creates a `GUEST` cart with UUID, generates a 32-byte random token, stores its HMAC-SHA256 hash in `carts.guest_token_hash`, and sets an `HttpOnly` cookie (`couponmart_cart_session`) plus `cm_has_cart=1`.
2. **Validation:** Prevents adding a user's own seller listing, enforces `CART_MAX_QUANTITY_PER_ITEM=10` and live stock limits, blocks mixing `REAL` and `INTERNAL_ENTITLEMENT` items in one cart, and computes live price-change/low-stock notices.
3. **Login Merge:** Upon signing in, `CartContext` detects `cm_has_cart=1` and triggers `POST /api/v1/cart/merge`, transferring eligible items into the user's `USER` cart, reporting warnings for stock caps or self-owned items, and clearing the guest cart cookie.

### 18.6 Checkout and Payment Workflow

1. Buyer navigates to `/checkout` (authenticated guard) and initiates payment.
2. `POST /api/v1/payments/razorpay/create-order` releases expired holds, locks cart items and `AVAILABLE` units (`FOR UPDATE`), creates a `PENDING_PAYMENT` order (`CM-YYYYMMDD-XXXXXX`), reserves units (`RESERVED`) for 15 minutes, creates a Razorpay order in paise (`amount_subunits`), and stores `PaymentRecord (CREATED)`.
3. Frontend opens Razorpay Checkout modal:
   - **On Payment Success:** Browser receives `razorpay_order_id`, `razorpay_payment_id`, `razorpay_signature` and calls `POST /api/v1/payments/razorpay/verify`. Backend verifies HMAC signature, fetches payment status from Razorpay API outside DB row locks, and calls `fulfill_paid_order()` (`RESERVED -> SOLD`, `PENDING_PAYMENT -> COMPLETED`, notifications + audit log).
   - **On Modal Dismissal or Gateway Failure:** Browser calls `POST /api/v1/payments/razorpay/fail` to record failure metadata while leaving reservation active until expiry or cancellation.
   - **On Webhook Delivery:** Razorpay sends `POST /api/v1/payments/razorpay/webhook`; backend verifies raw-body HMAC, deduplicates via `PaymentWebhookEvent`, and fulfills or updates state idempotently without ever resurrecting a `CANCELLED` order.
   - **Background Cleanup:** Every 60 seconds, `_reservation_cleanup_loop()` releases expired reservations back to `AVAILABLE` and sets `CANCELLED`.

```mermaid
sequenceDiagram
    actor Buyer
    participant UI as Checkout Page
    participant API as Payments & Orders API
    participant DB as Neon PostgreSQL
    participant Rzp as Razorpay API

    Buyer->>UI: Click Pay with Razorpay
    UI->>API: POST /payments/razorpay/create-order (idempotency_key)
    API->>DB: Lock Cart & Inventory (AVAILABLE -> RESERVED, Order PENDING_PAYMENT)
    API->>Rzp: client.order.create(amount_subunits, INR)
    Rzp-->>API: razorpay_order_id
    API->>DB: Save PaymentRecord (CREATED)
    API-->>UI: Checkout Order Payload

    UI->>Rzp: Open Razorpay Standard Checkout Modal
    Rzp-->>UI: payment_id, order_id, signature
    UI->>API: POST /payments/razorpay/verify
    API->>API: Verify HMAC-SHA256 Signature
    API->>Rzp: client.payment.fetch(payment_id)
    Rzp-->>API: status = "captured", amount, currency
    API->>DB: fulfill_paid_order() (RESERVED -> SOLD, Order COMPLETED, Notify)
    API-->>UI: 200 OK (OrderOut)
    UI->>Buyer: Redirect to /checkout/success (Celebration)

    Rzp->>API: POST /payments/razorpay/webhook (X-Razorpay-Signature)
    API->>DB: Deduplicate PaymentWebhookEvent & reconcile idempotently
    API-->>Rzp: 200 OK (WebhookAckOut)
```

### 18.7 Coupon Delivery and Redemption

1. On `/checkout/success`, `PaymentSuccessCelebration` displays a one-time celebration animation (persisted via `POST /api/v1/orders/{order_id}/celebration/acknowledge`) once `order_status == 'COMPLETED'` and payment is `CAPTURED` with `verified_at`.
2. Buyer opens `/dashboard/coupons` (`GET /api/v1/users/me/coupons`).
3. If payment is not captured, `code_release_status` is `SEALED_AWAITING_PAYMENT` and `revealed_codes` is empty. Once captured, `marketplace_service.list_buyer_coupons()` decrypts `code_ciphertext` via Fernet and returns `revealed_codes` plus `redemption_instructions`.
4. For `PROMO_ENTITLEMENT` orders (when `PROMO_ENTITLEMENTS_ENABLED=true` outside production), buyers can click **Redeem Entitlement** (`POST /api/v1/users/me/entitlements/{id}/redeem`), validating minimum spend and generating a unique receipt code (`CM-RCPT-...`).

### 18.8 Admin Management

1. Users holding `ADMIN` or `SUPER_ADMIN` roles authenticate via standard login and navigate to `/dashboard/admin` or `/dashboard/super-admin`.
2. `DashboardShell` queries `GET /api/v1/dashboard/admin` or `GET /api/v1/dashboard/super-admin`, verifying backend permission guards (`admin:access` / `super_admin:access`).
3. Admin roles are also permitted by `GET /api/v1/users/{user_id}` to inspect user profiles other than their own. Full moderation consoles remain unimplemented in this phase.

---

## 19. Software Engineering Methodology

Inspection of `PROJECT_RULES.md`, `docs/architecture.md`, `backend/migrations/versions/`, and `backend/tests/` demonstrates an **incremental, phased modular-monolith engineering workflow** rather than a single monolithic drop or an unverified formal ceremony:

1. **Constitution & Standards Definition (`PROJECT_RULES.md`):** Established non-negotiable rules before coding: inspect-before-edit, backend-as-source-of-truth, Alembic-only schema changes, no hardcoded fake data, and real verification checklists.
2. **Phase 1 — Infrastructure & Security Foundation:** Container setup (`Dockerfile`, `docker-compose.yml`), initial schema (`5982606036c8`, `c3f61bea163e`), and full Authentication/OTP/JWT/Session/RBAC architecture (`1a239b2e97f6`, `4e8b2c1a9f04`) verified with `test_auth_otp.py`, `test_auth_sessions.py`, `test_google_oauth.py`, and `test_rbac.py`.
3. **Phase 2 — Marketplace, Cart & Seller Vault:** Public catalog schema and storefront (`7c2f4b8e9a10`), self-service seller onboarding, Fernet encryption, CSV batch upload, and showcase seeding (`c4a8e2d9f107`, `d8f1b3a6c209`) verified with `test_marketplace_cart.py` and `test_seller_marketplace.py`.
4. **Phase 3 — Razorpay Payments, Entitlements & Neon Hardening:** Razorpay checkout, webhooks, celebration tracking, promo entitlement lifecycle, Neon-only runtime enforcement, and query indexing (`9d4e2a1f8c30`, `b2f7c9e4d103`, `e1f4c8d9b215`, `f2b9d4c7a318`, `50c3f1f37210`) verified with `test_payments_razorpay.py`, `test_showcase_marketplace.py`, `test_migrations.py`, and `test_neon_integration.py`.

```mermaid
flowchart LR
    R1["1. Requirement\nCollection &\nPROJECT_RULES.md"] --> R2["2. Architecture &\nDB Schema Design\n(24 Entities)"]
    R2 --> R3["3. Phase 1:\nAuth, OTP, OAuth,\nSessions & RBAC"]
    R3 --> R4["4. Phase 2:\nMarketplace UI, Cart,\nSeller & Fernet Vault"]
    R4 --> R5["5. Phase 3:\nRazorpay, Webhooks,\nCSV & Neon Hardening"]
    R5 --> R6["6. Multi-Layer\nVerification\n(Pytest, Ruff, ESLint, TSC)"]
    R6 --> R7["7. Local Docker &\nEnvironment\nConfiguration"]
```

---

## 20. Security Implementation

### 20.1 Implemented Security Measures

| Security Control | Implementation Details in Repository | Purpose |
| --- | --- | --- |
| **Password Hashing** | **Argon2id** (`argon2.PasswordHasher`) in `security.py`, plus `_DUMMY_PASSWORD_HASH` timing guard on unknown-email login. | Protects passwords against offline cracking and prevents user enumeration via login timing differences. |
| **JWT Access Tokens** | **HS256** signed via `joserfc` (`OctKey`), 15-minute expiry, validating `iss="couponmart-api"`, `aud="couponmart-web"`, `exp`, `sub`, `type="access"`, and `sid` against live `auth_sessions` in DB. | Keeps access tokens short-lived and stored only in React memory (not `localStorage`), while allowing immediate session revocation. |
| **Refresh Token Rotation & Reuse Detection** | Opaque 48-byte URL-safe tokens stored as keyed **HMAC-SHA256** hashes in `auth_sessions`, delivered strictly in `HttpOnly` cookies; reusing a rotated token revokes the entire `token_family_id`. | Mitigates refresh token theft and replay attacks. |
| **Email OTP Hardening** | 6-digit CSPRNG OTP (`secrets.randbelow`), stored as salted HMAC-SHA256 hash, partial unique index for one active code per user/purpose, max 5 attempts, 10-min TTL, 60s resend cooldown. | Prevents brute-forcing, race-condition double verification, and OTP exposure in DB. |
| **Google OAuth 2.0 / OIDC** | `Authlib` with PKCE (`S256`), signed JWT state/nonce/code_verifier sealed in `HttpOnly` cookie, ID token verification (`iss`, `aud`, `nonce`, `exp`, `email_verified=True`), open-redirect sanitization (`sanitize_frontend_next_path`). | Prevents CSRF, authorization code interception, unverified-email account takeover, and open redirects. |
| **CSRF Protection on Cookie Endpoints** | `validate_cookie_csrf()` inspects `Origin` against `CORS_ORIGINS` and rejects `Sec-Fetch-Site: cross-site` unless `COOKIE_SAMESITE="none"`. | Protects `/auth/refresh`, `/auth/logout`, and `/cart*` cookie-authenticated endpoints. |
| **Role-Based Access Control (RBAC)** | `require_roles` and `require_permissions` backend dependencies + ownership checks (`order.buyer_id == user.id`, `listing.seller_id == user.id`, `ent.buyer_id == user.id`) + `ProfileUpdateRequest` forbids role fields (`extra="forbid"`). | Prevents horizontal IDOR and vertical privilege escalation. |
| **Coupon Code Encryption at Rest** | `cryptography.fernet.Fernet` (`encrypt_coupon_code` / `decrypt_coupon_code`) + keyed HMAC-SHA256 `code_hash` for duplicate detection + masked `code_hint` (`****XXXX`). | Ensures raw coupon credentials are never stored in plaintext or exposed in public/seller read APIs. |
| **Payment Verification & Idempotency** | Server-side unit price lookup, Razorpay HMAC-SHA256 signature verification (`verify_payment_signature`), secondary `client.payment.fetch()` check, raw-body webhook HMAC verification with 300s clock skew check, unique `(buyer_id, idempotency_key)` and `provider_payment_id` constraint. | Prevents client-side price tampering, forged callbacks, replay webhooks, and double-fulfillment. |
| **Input Validation & Security Headers** | Pydantic v2 schemas (`ConfigDict(extra="forbid")`, `validate_safe_url_or_path`), `security_headers_middleware` (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Cache-Control: no-store` on private APIs), `Clear-Site-Data` on logout. | Prevents mass assignment, MIME sniffing, clickjacking, and browser caching of private responses. |
| **Database Rate Limiting & Audit Trail** | PostgreSQL `rate_limit_buckets` using atomic `ON CONFLICT` counters; `auth_audit_events` strips secret keys (`password`, `otp`, `token`, `secret`, `api_key`) via `_sanitize_details()`. | Throttles brute-force registration, verification, and login attempts while maintaining secret-free security logs. |
| **Environment & Production Guardrails** | `.env` excluded in `.gitignore`; `config.py` enforces `AUTH_SECRET >= 32` non-placeholder chars, `sslmode=require` on Neon, and forbids `PROMO_ENTITLEMENTS_ENABLED=true`, wildcard CORS, `COOKIE_SECURE=false`, or `localhost` URLs in `production`. | Prevents accidental deployment with insecure development defaults. |

### 20.2 Recommended Security Improvements

1. Move `PublicMarketplaceCache` and rate-limiting hot paths to **Redis** (`REDIS_URL` is already declared in `Settings`, though not yet wired to a Redis client) before scaling across multiple backend worker instances.
2. Add **Content-Security-Policy (CSP)** and **Strict-Transport-Security (HSTS)** headers at the reverse proxy or Next.js production edge layer.
3. Implement **Admin moderation and Seller KYC audit workflows** before permitting untrusted third-party sellers in public production.
4. Enforce **dedicated `ENCRYPTION_KEY` rotation** tooling independent of `AUTH_SECRET` so encryption keys can rotate without invalidating active sessions.

### 20.3 Unverified Security Areas

- **No External Security Audit or Penetration Test:** As noted in the codebase and testing state, the project has not undergone a formal third-party penetration test or production infrastructure hardening review.
- **Live External Secret Runtime Verification:** Live Google OAuth token exchange, live Resend/Brevo email delivery, and live Razorpay production/sandbox browser checkouts depend on runtime `.env` credentials and were tested in Pytest via monkeypatched/mocked external gateway clients.

---

## 21. Software Testing Strategy

Because this project is submitted for **Software Engineering and Testing (SET)**, verification is structured across seven testing dimensions aligned with the actual repository artifacts.

### 21.1 Unit Testing

- **Purpose:** Validate isolated pure logic, cryptographic helpers, price calculations, configuration validators, and placeholder detection without external network dependencies.
- **Approach:** Pytest unit assertions targeting `Settings`, `is_placeholder_value`, `to_subunits`, `encrypt_coupon_code`/`decrypt_coupon_code`, and OTP/token helpers.
- **Relevant Components:** `backend/app/core/config.py`, `security.py`, `payment_service.py`, `tests/test_migrations.py`, `tests/test_payments_razorpay.py`.
- **Expected Outcome:** Invalid secrets, local DB URLs, negative/zero pricing, and decryption of invalid tokens fail deterministically.

### 21.2 Integration Testing

- **Purpose:** Verify interaction between FastAPI endpoints, SQLAlchemy ORM transactions, Alembic migrations, and database persistence (both isolated SQLite test DB in `conftest.py` and live Neon PostgreSQL in `test_neon_integration.py`).
- **Approach:** `FastAPI TestClient` overriding `get_db` / `SessionLocal` for full HTTP-to-DB roundtrips, plus direct `SessionLocal` Neon transactions with isolated teardown.
- **Relevant Components:** `backend/tests/conftest.py`, `test_migrations.py`, `test_neon_integration.py`, `test_marketplace_cart.py`, `test_showcase_marketplace.py`.
- **Expected Outcome:** Schema upgrades/downgrades cleanly from legacy revision `c3f61bea163e` to `50c3f1f37210`, constraints enforce data integrity, and caches invalidate on DB mutations.

### 21.3 Functional Testing

- **Purpose:** Verify end-to-end user-facing backend business workflows against functional requirements (`FR-01` through `FR-14`).
- **Approach:** Multi-step API scenario tests covering registration -> OTP verify -> login -> cart -> checkout -> Razorpay verify -> coupon unlock -> entitlement redeem, plus seller onboarding -> listing creation -> CSV import -> conversion.
- **Relevant Components:** `test_auth_otp.py`, `test_auth_sessions.py`, `test_google_oauth.py`, `test_seller_marketplace.py`, `test_payments_razorpay.py`, `test_showcase_marketplace.py`.
- **Expected Outcome:** Every verified requirement returns expected status codes, database transitions, and notification/audit side effects.

### 21.4 System Testing

- **Purpose:** Evaluate the integrated full-stack system (Next.js build/typecheck/lint + FastAPI app lifespan + Neon PostgreSQL connectivity + Docker Compose orchestration).
- **Approach:** Execute `ruff check`, `npm run lint`, `npx tsc --noEmit`, `npm run build`, `/health` checks, and `./scripts/verify_docker.sh` when Docker daemon is running.
- **Relevant Components:** `frontend/`, `backend/app/main.py`, `docker-compose.yml`, `scripts/verify_docker.sh`.
- **Expected Outcome:** Zero lint/type errors, clean application startup, verified `/health` `200 OK` when Neon is reachable and `503` when unavailable.

### 21.5 Validation Testing

- **Purpose:** Verify strict rejection of malformed, missing, duplicate, expired, or out-of-range inputs at both schema and service layers.
- **Approach:** Negative test cases exercising Pydantic `422` validation (`extra="forbid"`, weak passwords, mismatched confirmation, `selling_price > face_value`), CSV batch validation errors (`PLACEHOLDER_CODE_REJECTED`, `EXPIRED_CODE`, `DUPLICATE_IN_FILE`), and payment currency/amount mismatches.
- **Relevant Components:** `backend/app/schemas/*`, `seller_service.py`, `payment_service.py`, `test_auth_otp.py`, `test_seller_marketplace.py`, `test_showcase_marketplace.py`.
- **Expected Outcome:** Invalid inputs are blocked with structured `APIException` / `VALIDATION_ERROR` payloads before mutating persistent state.

### 21.6 Security Testing

- **Purpose:** Validate authentication boundaries, RBAC isolation, CSRF checks, rate limiting, refresh reuse detection, signature verification, and secret non-exposure.
- **Approach:** Adversarial tests simulating unauthenticated access, privilege escalation (`PATCH /users/me` with `roles`), cross-buyer order access, cross-seller listing mutation, concurrent OTP verification races, stale refresh token replay, forged Razorpay/webhook signatures, and secret code inspection on public endpoints.
- **Relevant Components:** `test_rbac.py`, `test_auth_sessions.py`, `test_auth_otp.py`, `test_google_oauth.py`, `test_payments_razorpay.py`, `test_marketplace_cart.py`.
- **Expected Outcome:** Unauthorized actions fail with `401`/`403`/`400`/`429`, stolen refresh families revoke immediately, and secret coupon codes never leak in public payloads.

### 21.7 Browser Automation Testing

- **Current Implementation Status:** **Not Implemented in Repository.** No Playwright dependencies, configuration (`playwright.config.ts`), or `.spec.ts` browser tests exist in the repository.
- **Planned Approach:** When added in future SET testing iterations, Playwright would automate headless Chromium journeys across `/register`, `/verify-email`, `/login`, `/offers`, `/cart`, `/checkout`, `/dashboard/seller`, and `/dashboard/coupons` to verify client React state, cookies, and DOM rendering end-to-end.

---

## 22. Detailed Test Cases

> **Verification Transparency:** Actual results below reflect ONLY tests directly observed in `pytest` execution during repository verification. Browser UI flows, unimplemented Admin moderation features, and live external third-party browser modals are honestly marked **Not Tested** (or **Partially Verified — Backend API Only; Browser UI Not Tested**).

| TC ID | Module | Test Scenario | Preconditions | Test Steps | Test Input | Expected Result | Actual Result | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **TC-01** | Auth | Buyer registration with valid details | Email service configured; email unused | POST `/api/v1/auth/register` with valid payload | Valid `full_name`, `email`, strong `password` & `confirm_password` | HTTP `201`, user created as `PENDING_VERIFICATION`, `BUYER` role, Argon2id hash, OTP sent | Verified via `test_registration_creates_unverified_buyer_hashes_password_and_otp` (SQLite + mock email) | **PASS** (API) |
| **TC-02** | Auth | Buyer registration with invalid details | API running | POST `/api/v1/auth/register` with weak password, mismatched confirmation, or duplicate email | Weak password (`"abc"`), mismatched confirm, or existing email | HTTP `422` validation errors or `409 EMAIL_ALREADY_EXISTS`; no DB user created | Verified via `test_registration_validation_errors` and `test_duplicate_email_case_variations_rejected` | **PASS** (API) |
| **TC-03** | Auth | Login with correct credentials | Verified `ACTIVE` user exists | POST `/api/v1/auth/login` with correct email/password | Valid `email`, `password`, `remember_me` | HTTP `200`, JWT access token + `HttpOnly` refresh cookie + `AuthSession` row | Verified via `test_login_refresh_rotation_reuse_detection_and_logout_revocation` | **PASS** (API) |
| **TC-04** | Auth | Login with incorrect credentials & lockout | Account exists | POST `/api/v1/auth/login` repeatedly with wrong password | Valid email + wrong password (up to rate limit) | HTTP `401 INVALID_CREDENTIALS`, then `429 LOGIN_RATE_LIMITED` | Verified via `test_login_wrong_credentials_and_bruteforce_rate_limit` | **PASS** (API) |
| **TC-05** | RBAC | Unauthorized dashboard access | Unauthenticated or non-privileged user | GET `/api/v1/dashboard/{seller,admin,super-admin}` without token or as `BUYER` | Missing Bearer header or `BUYER` JWT | HTTP `401 NOT_AUTHENTICATED` (no token) or `403 FORBIDDEN` (`BUYER`) | Verified via `test_unauthenticated_access_denied` & `test_rbac_enforcement_across_all_panels_and_resource_ownership` | **PASS** (API) |
| **TC-06** | Seller | Self-service seller registration | Verified `ACTIVE` `BUYER` logged in | POST `/api/v1/seller/activate` with store name and accepted terms | `display_name`, `bio`, `accepted_seller_terms=true` | HTTP `200`, `SellerProfile` created (`ACTIVE`), `SELLER` role added, `BUYER` retained, new JWT returned | Verified via `test_become_seller_role_transition_and_rbac_enforcement` | **PASS** (API) |
| **TC-07** | Seller | Seller verification / KYC workflow | Seller account exists | Inspect KYC document verification workflow | KYC documents / admin approval | Verify seller KYC status | **Not Implemented:** Seller KYC document collection is deferred; only `SELLER_LISTINGS_REQUIRE_ADMIN_APPROVAL` flag exists in backend | **Not Tested** |
| **TC-08** | Seller | Coupon listing creation | Active `SELLER` authenticated | POST `/api/v1/seller/listings` with category, brand, price, expiry, codes | Valid listing + `["CODE-1", "CODE-2"]` | HTTP `201`, listing saved, codes encrypted (Fernet), masked `code_hint` stored, public API omits codes | Verified via `test_seller_listing_encryption_validation_and_ownership_isolation` | **PASS** (API) |
| **TC-09** | Buyer | Coupon browsing | Active listings with `AVAILABLE` stock in DB | GET `/api/v1/marketplace/homepage` and `/api/v1/marketplace/listings/{slug}` | Anonymous or authenticated GET request | HTTP `200`, active listings returned with `available_quantity > 0` and zero plaintext codes | Verified via `test_public_catalog_search_and_no_secret_code_exposure` & `test_homepage_contains_no_fabricated_listings_by_default` | **PASS** (API) |
| **TC-10** | Buyer | Search functionality | Active catalog entries present | GET `/api/v1/marketplace/listings?q=...` and `/search/suggestions?q=...` | Query matching title, brand, category, or offer format | HTTP `200`, matching active listings & suggestions returned | Verified via `test_public_catalog_search_and_no_secret_code_exposure` & `test_showcase_seed_idempotent_filters_and_checkout_protection` | **PASS** (API) |
| **TC-11** | Buyer | Category filtering | Categories and listings seeded | GET `/api/v1/marketplace/categories/{slug}` with optional `sort`/`min_discount` | Department or subcategory slug | HTTP `200`, listings scoped to category (and subcategories for parents) | Verified via `test_showcase_seed_idempotent_filters_and_checkout_protection` | **PASS** (API) |
| **TC-12** | Cart | Add to cart (Guest & Auth) | Active purchasable listing exists | POST `/api/v1/cart/items` with `listing_id` and `quantity` | `listing_id`, `quantity=1`, Origin header | HTTP `200`, `GUEST` cart created + `HttpOnly` cookie set; merges on `/cart/merge` | Verified via `test_guest_cart_persistence_csrf_and_login_merge_and_checkout` | **PASS** (API) |
| **TC-13** | Cart | Remove from cart | Item exists in active cart | DELETE `/api/v1/cart/items/{item_id}` | Valid `item_id` with CSRF Origin | HTTP `200`, item removed and cart subtotal recalculated | Backend route/service implemented (`cart_service.remove_cart_item`); not directly isolated in current pytest assertions | **Not Tested** |
| **TC-14** | Checkout | Checkout & reservation creation | Authenticated buyer has non-empty cart; Razorpay configured | POST `/api/v1/payments/razorpay/create-order` | `idempotency_key` (`>= 8` chars) | HTTP `201`, `Order (PENDING_PAYMENT)` created, units `RESERVED` for 15 min, Razorpay order ID returned | Verified via `test_to_subunits_and_create_razorpay_order_reserves_inventory` (mocked Razorpay SDK) | **PASS** (API) |
| **TC-15** | Payment | Payment success & fulfillment | Reserved order & Razorpay order exist | POST `/api/v1/payments/razorpay/verify` with valid signature and remote status `"captured"` | Valid `order_id`, `razorpay_order_id`, `razorpay_payment_id`, `razorpay_signature` | HTTP `200`, `PaymentRecord=CAPTURED`, `Order=COMPLETED`, units `SOLD`, celebration eligible | Verified via `test_verify_payment_captures_and_unlocks_decrypted_codes` (mocked Razorpay SDK) | **PASS** (API) |
| **TC-16** | Payment | Payment failure handling | Pending order exists | POST `/api/v1/payments/razorpay/fail` or webhook `payment.failed` | Failure error code/description (`cancelled_by_user=false`) | HTTP `200`, `Order=PAYMENT_FAILED`, `PaymentRecord=FAILED`, stock remains held for retry until timeout | Verified via `test_fail_callback_and_payment_failed_webhook` & `test_retry_flow_after_payment_failure_succeeds` | **PASS** (API) |
| **TC-17** | Payment | Invalid signature / amount tampering rejection | Pending order exists | POST `/api/v1/payments/razorpay/verify` with tampered signature or mismatched remote amount/currency | Invalid HMAC signature or wrong paise amount | HTTP `400 INVALID_PAYMENT_SIGNATURE` or `PAYMENT_MISMATCH`; order stays unpaid & codes sealed | Verified via `test_verify_payment_rejects_invalid_signature_without_fulfilling` & `test_verify_payment_rejects_amount_and_currency_mismatch` | **PASS** (API) |
| **TC-18** | Orders | Order creation & ownership isolation | Buyer A owns order; Buyer B authenticated | Buyer B calls GET `/api/v1/orders/{id}`, `/cancel`, or `/celebration/acknowledge` | Buyer B Bearer JWT + Buyer A `order_id` | HTTP `403 FORBIDDEN` + `AUTHORIZATION_DENIED` audit log | Verified via `test_order_ownership_isolation_across_buyers` & `test_order_detail_and_one_time_celebration_lifecycle` | **PASS** (API) |
| **TC-19** | Inventory | Stock depletion & expired hold release | Limited stock or expired `reservation_expires_at` | Attempt over-stock order, or trigger `release_expired_reservations()` | Quantity > available or expired order timestamp | `409 INSUFFICIENT_INVENTORY`; expired holds reset units to `AVAILABLE` and order to `CANCELLED` | Verified via `test_create_order_rejects_insufficient_inventory_and_self_purchase` & `test_expired_reservation_cleanup_releases_stock` | **PASS** (API) |
| **TC-20** | Redemption | Coupon unlock & entitlement redemption | Settled `COMPLETED` order with `CAPTURED` payment | GET `/api/v1/users/me/coupons`; POST `/api/v1/users/me/entitlements/{id}/redeem` | Buyer JWT + qualifying `purchase_amount` | Decrypted codes revealed after capture; entitlement transitions `ISSUED -> REDEEMED` with receipt code | Verified via `test_verify_payment_captures_and_unlocks_decrypted_codes` & `test_promo_entitlements_mode_inventory_razorpay_redeem_and_production_safety` | **PASS** (API) |
| **TC-21** | Admin | Admin listing approval | Seller listing in `PENDING_REVIEW` | Admin reviews and approves/rejects listing | Admin action payload | Listing status updates to `ACTIVE` or rejected | **Not Implemented:** No admin listing approval/moderation endpoint or UI exists in current repository | **Not Tested** |
| **TC-22** | RBAC | Role-based escalation restrictions | `BUYER` user authenticated | `PATCH /api/v1/users/me` with `{"roles": ["ADMIN"]}` or Seller B edits Seller A listing | Disallowed extra field or unowned `listing_id` | HTTP `422` (`extra="forbid"`) or `403 FORBIDDEN` | Verified via `test_role_escalation_attempts_blocked` & `test_seller_listing_encryption_validation_and_ownership_isolation` | **PASS** (API) |
| **TC-23** | Validation | Invalid API & CSV requests | Active seller listing exists | Upload invalid CSV (missing header, duplicate, expired, placeholder `EXAMPLE-DO-NOT-USE-0000`) | Malformed CSV or invalid JSON | Preview flags row errors (`confirm_eligible=False`); confirm returns HTTP `422` | Verified via `test_showcase_conversion_csv_schedule_and_razorpay_fulfillment` | **PASS** (API) |
| **TC-24** | Database | Schema migrations & Neon constraint integrity | Database accessible | Run Alembic upgrade/downgrade and Neon transaction tests | Migration chain + duplicate `provider_payment_id` | Single Alembic head `50c3f1f37210`; duplicate `provider_payment_id` raises `IntegrityError` | Verified via `test_alembic_single_head_and_fresh_and_legacy_upgrade` & `test_neon_postgresql_runtime_transaction_and_celebration_persistence` | **PASS** |

---

## 23. Test Execution and Verification Summary

The following table summarizes **only** the commands actually executed during the repository inspection and their observed outputs. Unexecuted checks or missing test layers are explicitly reported without fabricating pass counts or coverage percentages.

| Testing Area | Tool | Verification Performed | Actual Result |
| --- | --- | --- | --- |
| **Backend Automated Suite** | `pytest` (`PYTHONPATH=venv/lib/python3.13/site-packages pytest -v`) | Executed all 10 test modules in `backend/tests/` (70 SQLite/mocked-gateway tests + 3 live Neon PostgreSQL integration tests). | **73 passed, 0 failed** in `38.55s` (`1` Starlette `TestClient` deprecation warning). Note: External email, Google OAuth, and Razorpay HTTP calls use monkeypatched mocks in unit/API tests; `test_neon_integration.py` ran live against Neon. |
| **Backend Linter** | `Ruff` (`./venv/bin/ruff check app migrations tests`) | Static lint and import-order verification across all backend source, migration, and test files. | **All checks passed!** (Exit code `0`). |
| **Database Migration Graph** | `Alembic` (`alembic heads`, `alembic history`) | Verified single migration branch and linear revision graph. | **Single head `50c3f1f37210`** across 12 revisions (Exit code `0`). |
| **Frontend Linting** | `ESLint` (`npm run lint`) | Static lint check across `frontend/`. | **Passed** (Exit code `0`). |
| **Frontend Type Checking** | `TypeScript` (`npx tsc --noEmit`) | Full static type validation across `frontend/`. | **Passed** (Exit code `0`). |
| **Frontend Production Build** | `Next.js` (`npm run build`) | Attempted production bundle build in local inspection environment. | **Failed in offline/restricted build step:** `next/font/google` failed to download `Geist` and `Geist Mono` stylesheets from `fonts.googleapis.com`. |
| **Docker Stack Verification** | `Docker Compose` / `./scripts/verify_docker.sh` | Inspected `docker-compose.yml` and verification script. | **Not Executed / Not Verified:** Docker daemon was not running in the verification session. Additionally, `scripts/verify_docker.sh` step 5 references `docker compose exec db psql`, whereas `docker-compose.yml` no longer defines a local `db` container (uses Neon PostgreSQL). |
| **Browser E2E Automation** | `Playwright` | Searched repository for Playwright packages, configs, and test suites. | **Not Implemented / Not Tested:** Playwright is not installed or configured in the repository. |
| **Code Coverage Metrics** | `pytest-cov` / Coverage Report | Checked `backend/pyproject.toml` and repo files for coverage reports. | **Not Configured / Not Measured:** No coverage tool or percentage report exists. |

---

## 24. Installation and Execution Guide

### 24.1 Prerequisites

| Tool | Required Version | Purpose |
| --- | --- | --- |
| **Python** | `3.13+` | Running FastAPI backend, Alembic migrations, and Pytest suite |
| **Node.js & npm** | `Node.js 24.x` (or `20+` compatible with Next.js 16) | Running Next.js frontend dev/build/lint commands |
| **Neon PostgreSQL Account** | PostgreSQL 15+ TLS endpoint | Mandatory runtime database (`DATABASE_URL` with `sslmode=require`) |
| **Docker & Docker Compose** *(Optional)* | Docker 24+ / Compose V2 | Running containerized `backend` and `frontend` services |

### 24.2 Obtain the Project

Clone the repository or open the local project directory:

```bash
git clone https://github.com/SudarshanSingh1/CouponMart.git
cd CouponMart
```

### 24.3 Environment Configuration

Copy the environment template to `.env` at the repository root (`.env` is gitignored and must never be committed):

```bash
cp .env.example .env
```

Safe `.env.example` variable reference (use real credentials only in local/private `.env`):

```ini
# Application
PROJECT_NAME="CouponMart"
VERSION="0.1.0"
ENVIRONMENT="development"
API_V1_STR="/api/v1"

# Database (Neon PostgreSQL connection string — required for runtime and migrations)
DATABASE_URL="postgresql+psycopg://USER:PASSWORD@YOUR-NEON-HOST/neondb?sslmode=require"

# URLs & CORS
FRONTEND_URL="http://localhost:3000"
BACKEND_URL="http://localhost:8000"
CORS_ORIGINS="http://localhost:3000,http://127.0.0.1:3000"

# Authentication & Token Security (>= 32 chars in non-placeholder form)
AUTH_SECRET="replace-with-at-least-32-char-random-auth-secret"
ENCRYPTION_KEY="replace-with-fernet-or-32-byte-encryption-key"
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
REMEMBER_ME_REFRESH_TOKEN_EXPIRE_DAYS=30

# Cookie Security (COOKIE_SECURE=true in HTTPS production)
COOKIE_SECURE=false
COOKIE_SAMESITE="lax"
COOKIE_DOMAIN=""

# Email OTP Policy & Provider (resend | brevo | smtp)
OTP_EXPIRY_MINUTES=10
OTP_RESEND_COOLDOWN_SECONDS=60
OTP_MAX_ATTEMPTS=5
EMAIL_PROVIDER="resend"
EMAIL_API_KEY="your-email-provider-api-key"
EMAIL_FROM_ADDRESS="noreply@yourdomain.com"
EMAIL_FROM_NAME="CouponMart"
EMAIL_TIMEOUT_SECONDS=10.0

# Optional SMTP (when EMAIL_PROVIDER="smtp")
SMTP_HOST=""
SMTP_PORT=587
SMTP_USERNAME=""
SMTP_PASSWORD=""
SMTP_USE_TLS=true

# Rate Limiting & Google OAuth 2.0 / OIDC
RATE_LIMIT_ENABLED=true
GOOGLE_CLIENT_ID="your-google-client-id"
GOOGLE_CLIENT_SECRET="your-google-client-secret"
GOOGLE_REDIRECT_URI="http://localhost:8000/api/v1/auth/google/callback"

# Marketplace & Razorpay Policy
SELLER_LISTINGS_REQUIRE_ADMIN_APPROVAL=false
PROMO_ENTITLEMENTS_ENABLED=false
PAYMENT_PROVIDER="razorpay"
RAZORPAY_KEY_ID=""
RAZORPAY_KEY_SECRET=""
RAZORPAY_WEBHOOK_SECRET=""
RAZORPAY_CURRENCY="INR"
RAZORPAY_WEBHOOK_TOLERANCE_SECONDS=300
PAYMENT_RESERVATION_TIMEOUT_MINUTES=15

# Frontend API & Public Keys
API_URL="http://localhost:8000/api/v1"
NEXT_PUBLIC_API_URL="http://localhost:8000/api/v1"
NEXT_PUBLIC_GOOGLE_CLIENT_ID=""
NEXT_PUBLIC_RAZORPAY_KEY_ID=""
```

### 24.4 Backend Setup (Local)

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Verify Alembic head and apply database migrations to Neon PostgreSQL
alembic heads
alembic upgrade head

# Start FastAPI server (reads ../.env automatically via pydantic-settings)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Backend URLs once running:
- Health Check: `http://localhost:8000/health`
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI Schema: `http://localhost:8000/api/v1/openapi.json`

Running backend tests and linting:

```bash
cd backend
pytest -v
ruff check app migrations tests
```

### 24.5 Frontend Setup (Local)

```bash
cd frontend
npm install

# Start development server (requires backend running at API_URL / NEXT_PUBLIC_API_URL)
npm run dev
```

Frontend verification commands:

```bash
cd frontend
npm run lint
npx tsc --noEmit
npm run build   # Requires internet access for next/font/google (Geist fonts)
```

Application URL once running: `http://localhost:3000`.

### 24.6 Docker Setup

`docker-compose.yml` defines the `backend` (`:8000`) and `frontend` (`:3000`) containers. Ensure `.env` has a valid Neon `DATABASE_URL` before starting:

```bash
# Start containers
docker compose up --build

# Apply Alembic migrations inside the backend container
docker compose exec backend alembic upgrade head

# Check health & migration state
docker compose exec backend alembic current
```

### 24.7 Troubleshooting

| Issue | Root Cause | Solution |
| --- | --- | --- |
| `ValueError: Local or placeholder database hostnames are disabled` | `config.py` blocks `localhost`, `127.0.0.1`, `db`, `postgres`, and SQLite outside `ENVIRONMENT="test"`. | Set `DATABASE_URL` in `.env` to a valid Neon PostgreSQL URL with `?sslmode=require`. |
| `ModuleNotFoundError: No module named 'razorpay'` (or other backend deps) | Running system Python instead of the virtual environment containing `requirements.txt` packages. | Activate `backend/venv` and run `pip install -r backend/requirements.txt`. |
| `503 EMAIL_SERVICE_UNCONFIGURED` on `/register` | `EMAIL_API_KEY` or `EMAIL_FROM_ADDRESS` still uses placeholder values from `.env.example`. | Configure valid Resend, Brevo, or SMTP credentials in `.env`. |
| `503 PAYMENT_GATEWAY_NOT_CONFIGURED` on checkout | `RAZORPAY_KEY_ID` or `RAZORPAY_KEY_SECRET` is blank or placeholder. | Add Razorpay Test/Live API keys to `.env` (and `RAZORPAY_WEBHOOK_SECRET` for webhooks). |
| `next build` fails fetching `Geist` fonts | Offline environment blocks `fonts.googleapis.com` during Next.js font optimization. | Run `npm run build` with internet access to `fonts.googleapis.com`. |
| `./scripts/verify_docker.sh` fails at step 5 (`no such service: db`) | `docker-compose.yml` was updated to use external Neon PostgreSQL and no longer defines a `db` container. | Verify database tables via Neon SQL console or `docker compose exec backend alembic current` instead of `docker compose exec db`. |

---

## 25. Project Folder Structure

Verified against the current repository filesystem (excluding generated caches and dependencies such as `node_modules/`, `.next/`, `venv/`, `__pycache__/`, `.ruff_cache/`, `.pytest_cache/`):

```text
CouponMart/
├── .env.example                         # Safe environment variable reference template
├── .gitignore                           # Excludes .env, node_modules, .next, venv, caches, IDE files
├── PROJECT_RULES.md                     # Repository engineering standards & verification checklist
├── README.md                            # Academic SET project documentation (this file)
├── docker-compose.yml                   # Local container orchestration (backend + frontend)
├── docs/
│   └── architecture.md                  # Concise system architecture & status notes
├── scripts/
│   ├── dev.sh                           # Wrapper for docker-compose up --build
│   ├── db_migrate.sh                    # Wrapper for alembic upgrade head in container
│   └── verify_docker.sh                 # Docker connectivity & schema verification script
├── backend/
│   ├── Dockerfile                       # Python 3.13-slim container image
│   ├── alembic.ini                      # Alembic migration configuration
│   ├── pyproject.toml                   # Ruff & Pytest configuration
│   ├── requirements.txt                 # Python dependencies
│   ├── app/
│   │   ├── main.py                      # FastAPI entrypoint, lifespan tasks, middleware, /health
│   │   ├── api/
│   │   │   ├── dependencies/
│   │   │   │   └── auth.py              # JWT verification, CSRF origin check, RBAC guards
│   │   │   └── routes/
│   │   │       ├── api.py               # Central /api/v1 router registry
│   │   │       ├── auth.py              # Registration, OTP, login, Google OAuth, refresh, logout
│   │   │       ├── users.py             # Profile, wishlist, notifications, buyer coupons & redeem
│   │   │       ├── dashboard.py         # Role-guarded panel verification routes
│   │   │       ├── marketplace.py       # Public catalog, search, suggestions, listing details
│   │   │       ├── cart.py              # Guest/user shopping cart & login merge
│   │   │       ├── seller.py            # Seller onboarding, listings, vault & CSV endpoints
│   │   │       ├── orders.py            # Buyer orders, cancellation & celebration acknowledgment
│   │   │       └── payments.py          # Razorpay config, order create, verify, fail & webhook
│   │   ├── core/
│   │   │   ├── cache.py                 # Thread-safe in-process TTL cache for public reads
│   │   │   ├── config.py                # Pydantic settings & Neon/production validation
│   │   │   ├── exceptions.py            # Structured JSON exception handlers
│   │   │   ├── logging.py               # Stdout application logger
│   │   │   ├── permissions.py           # AccountStatus, RoleName, Permission mappings
│   │   │   └── security.py              # Argon2id, joserfc JWT, HMAC hashes & Fernet crypto
│   │   ├── db/
│   │   │   ├── base.py                  # Aggregates all 24 SQLAlchemy models for Alembic
│   │   │   ├── base_class.py            # SQLAlchemy declarative Base
│   │   │   ├── session.py               # Neon PostgreSQL engine & SessionLocal factory
│   │   │   └── seed_marketplace_showcase.py # Idempotent 126-offer promotional entitlement seeder
│   │   ├── models/                      # 24 SQLAlchemy ORM tables across 9 files
│   │   ├── modules/                     # Reserved directory (currently empty)
│   │   ├── repositories/                # Reserved directory (currently empty)
│   │   ├── schemas/                     # Pydantic v2 validation schemas (5 files)
│   │   ├── services/                    # Transactional domain services (10 files)
│   │   └── utils/
│   │       └── datetime_utils.py        # UTC timestamp helpers
│   ├── migrations/
│   │   ├── env.py                       # Alembic environment script
│   │   └── versions/                    # 12 linear migrations (head: 50c3f1f37210)
│   └── tests/                           # Pytest suite (conftest.py + 10 test modules, 73 tests)
└── frontend/
    ├── Dockerfile                       # Node 24-alpine container image
    ├── eslint.config.mjs                # ESLint configuration
    ├── next.config.ts                   # Next.js config (AVIF/WebP images, Turbopack CSS, caching)
    ├── package.json                     # Dependencies (Next 16, React 19, Tailwind 4, Axios, TS 5)
    ├── tsconfig.json                    # TypeScript configuration
    ├── app/                             # Next.js App Router pages (storefront, auth, cart, checkout, dashboard)
    ├── components/
    │   ├── layout/Footer.tsx            # Storefront footer
    │   └── ui/                          # Reusable Button & GoogleIcon components
    ├── features/
    │   ├── auth/                        # AuthContext, authService, Login/Register/VerifyEmail forms
    │   ├── cart/                        # CartContext, cartService, PaymentSuccessCelebration
    │   ├── dashboard/                   # DashboardShell role-guarded workspace wrapper
    │   ├── marketplace/                 # Storefront header, sidebar, cards, filters, SSR fetchers
    │   └── seller/                      # BecomeSellerPanel, SellerWorkspace, CSV & Edit modal
    ├── services/
    │   └── api.ts                       # Axios client + single-flight 401 refresh interceptor
    └── public/                          # Optimized PNG banners, logo, favicon & 14 brand SVGs/PNGs
```

---

## 26. Advantages of the Proposed System

1. **Centralized Coupon Discovery:** Consolidates coupon listings across 9 structured departments, subcategories, and 14 brands with keyword search, autocomplete, and multi-criteria filtering.
2. **Unified Buyer and Seller Experience:** Verified buyers can seamlessly activate seller capabilities (`SELLER` role) without creating a separate account or losing buyer features.
3. **Zero-Leakage Credential Vault:** Coupon codes are encrypted with Fernet at rest, validated via HMAC-SHA256 hashes, masked to `****XXXX` in seller views, omitted from public APIs, and revealed only after `CAPTURED` Razorpay verification.
4. **Concurrency-Safe Atomic Reservations:** Database row-level locks (`FOR UPDATE`), idempotency keys, and 15-minute reservation holds with 60-second background cleanup eliminate overselling.
5. **Frictionless Guest Cart Continuity:** Unauthenticated visitors maintain a persistent `HttpOnly` cookie cart that automatically merges into their authenticated cart upon sign-in.
6. **Reliable Server-Verified Checkout:** Payment settlement never trusts frontend callbacks alone; it enforces Razorpay HMAC verification, remote `payment.fetch()` checks, and deduplicated webhook reconciliation.
7. **Strict Data & Schema Integrity:** 24 normalized PostgreSQL tables enforced by database check constraints, unique partial indexes, and linear Alembic migrations.

---

## 27. Limitations and Known Repository Discrepancies

1. **Deferred Admin Moderation & Seller KYC:** While `ADMIN` and `SUPER_ADMIN` RBAC permissions, backend workspace guards, and the `SELLER_LISTINGS_REQUIRE_ADMIN_APPROVAL` flag exist, dedicated moderation endpoints/UIs for reviewing `PENDING_REVIEW` listings or processing seller KYC documents are not yet implemented.
2. **No Seller Payout Ledger:** Buyer checkout and payment records are fully implemented, whereas automated seller payouts and commission ledgers are outside the current scope (`platform_fee_amount` defaults to `0.00`).
3. **No Browser E2E Test Suite:** Playwright is not configured in the repository; runtime verification relies on backend Pytest suites and frontend static linting/typechecking.
4. **Legacy Docker Script Discrepancy:** `scripts/verify_docker.sh` (line 24) still executes `docker compose exec db psql ...`, whereas `docker-compose.yml` was migrated to external Neon PostgreSQL and defines only `backend` and `frontend`.
5. **In-Process Public Cache:** `PublicMarketplaceCache` operates per backend process memory; multi-worker horizontal scaling requires configuring a shared cache such as Redis.
6. **Empty Placeholder Directories:** `backend/app/modules/` and `backend/app/repositories/` exist as empty directories from the initial project layout, as domain logic currently resides in `backend/app/services/`.

---

## 28. Future Scope

1. Implement dedicated **Admin & Super-Admin Moderation Consoles** for listing approval (`PENDING_REVIEW -> ACTIVE`), user/seller status governance, and audit log inspection.
2. Design and integrate **Seller KYC Verification** and **Automated Payout Settlement** workflows.
3. Add **Playwright** automated end-to-end browser test coverage for UI workflows across storefront, authentication, cart merging, seller workspace, and checkout.
4. Connect **Redis** (`REDIS_URL` already modeled in `Settings`) for shared cross-instance caching and rate limiting.
5. Configure **CI/CD pipelines** and production cloud deployment manifests (Vercel for Next.js frontend and Render for FastAPI backend, as noted in `docs/architecture.md`).

---

## 29. Conclusion

The **Online Coupon Marketplace (CouponMart)** project demonstrates the end-to-end engineering, architecture, security design, and automated verification of a full-stack web application developed for the **Software Engineering and Testing (SET)** curriculum at **Galgotias University, Department of Computer Science and Engineering**.

By integrating a **Next.js 16 / React 19 / TypeScript** storefront with a **FastAPI / Python 3.13 / SQLAlchemy 2.0 / Neon PostgreSQL** backend, the system resolves major limitations of informal coupon exchange through centralized discovery, persistent guest-to-user shopping carts, self-service seller onboarding, validated bulk CSV inventory ingestion, Fernet-encrypted voucher storage, and Razorpay payment settlement with atomic stock reservations and webhook reconciliation. Software engineering discipline is maintained through normalized 24-table relational modeling, 12 linear Alembic migrations, Argon2id/JWT/OAuth security controls, and a **73-test Pytest suite** verified alongside Ruff, ESLint, and TypeScript checks.

This project was designed, implemented, and documented by **SUDARSHAN KUMAR** (Roll No. **24SCSE1010655**) and **MUKHAR**, establishing a clean, modular foundation ready for future administrative moderation, KYC, and browser automation phases.

---

## 30. References and Technical Resources

- **Next.js Documentation:** https://nextjs.org/docs
- **React Documentation:** https://react.dev/reference/react
- **TypeScript Documentation:** https://www.typescriptlang.org/docs/
- **Tailwind CSS Documentation:** https://tailwindcss.com/docs
- **Axios Documentation:** https://axios-http.com/docs/intro
- **FastAPI Documentation:** https://fastapi.tiangolo.com/
- **Python 3.13 Documentation:** https://docs.python.org/3.13/
- **SQLAlchemy 2.0 Documentation:** https://docs.sqlalchemy.org/en/20/
- **Alembic Documentation:** https://alembic.sqlalchemy.org/en/latest/
- **PostgreSQL Documentation:** https://www.postgresql.org/docs/
- **Neon Serverless PostgreSQL Documentation:** https://neon.tech/docs
- **joserfc Documentation:** https://jose.authlib.org/en/dev/
- **Argon2-cffi Documentation:** https://argon2-cffi.readthedocs.io/
- **Authlib Documentation:** https://docs.authlib.org/
- **Cryptography (Fernet) Documentation:** https://cryptography.io/en/latest/fernet/
- **Razorpay Payment Gateway Documentation:** https://razorpay.com/docs/
- **Docker & Docker Compose Documentation:** https://docs.docker.com/compose/
- **Pytest Documentation:** https://docs.pytest.org/
- **Ruff Documentation:** https://docs.astral.sh/ruff/
