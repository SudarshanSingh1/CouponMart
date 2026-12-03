<div align="center">
<img width="400" height="105" alt="couponmart-logo" src="https://github.com/user-attachments/assets/e69e83fa-1886-455e-a96f-314eb3117a68" />


# ONLINE COUPON MARKETPLACE

** Made By **SUDARSHAN AND MUKHAR** **

Software Engineering and Testing (SET)  
Galgotias University  
Department of Computer Science and Engineering

</div>

## 1. Project Overview

**Online Coupon Marketplace** (implemented in this repository as **CouponMart**) is a centralized web-based platform connecting coupon sellers and buyers. Visitors can explore categorized digital deals, maintain persistent shopping carts, and purchase verified vouchers, while sellers onboard via self-service activation to list and manage encrypted coupon inventory.

**Abstract:** The Online Coupon Marketplace (CouponMart) provides a centralized web platform where verified sellers list transferable digital coupons and buyers discover, reserve, and purchase deals securely. Traditional peer-to-peer coupon sharing suffers from fragmented discovery, inventory conflicts, unencrypted code exposure, and unverified transactions. Built with Next.js 16, React 19, TypeScript, FastAPI, Python 3.13, SQLAlchemy 2.0, and Neon PostgreSQL, the system separates public storefront browsing from authenticated commerce workflows. Buyers search categorized listings, maintain cookie-backed guest carts merged on sign-in, and complete checkout via Razorpay with atomic stock reservation and HMAC-SHA256 verification. Sellers onboard via self-service activation and upload coupon codes encrypted with Fernet at rest. Administrative roles are enforced through backend RBAC guards, while moderation consoles remain deferred. Application correctness and security boundaries are validated using a 73-test Pytest suite, Ruff, ESLint, and TypeScript checks.

**Problem Statement:**
- Promotional vouchers and gift cards are fragmented across informal channels without centralized search or stock visibility.
- Buyers face risks of expired, duplicate, or plaintext-exposed codes and unverified payment transfers.
- Sellers lack structured listing lifecycles, bulk CSV validation, and concurrency-safe reservation locking.

**Main Objectives:**
- Build a centralized buyer/seller marketplace backed by relational PostgreSQL persistence and Alembic migrations.
- Protect sensitive credentials using Argon2id hashing, rotating JWT/cookie sessions, and Fernet voucher encryption.
- Support atomic cart-to-order reservation, Razorpay checkout verification, and post-capture coupon delivery.
- Validate core workflows and security boundaries through automated backend testing and frontend static analysis.

<div align="center">

## 2. Academic Information

| Detail | Information |
|:---:|:---:|
| Project Title | Online Coupon Marketplace |
| Project Type | Web-Based Application |
| Subject | Software Engineering and Testing (SET) |
| University | Galgotias University |
| Department | Computer Science and Engineering |
| Group Members | SUDARSHAN KUMAR AND MUKHAR |
| Roll Number | 24SCSE1010655 (Sudarshan) |

</div>

## 3. Key Features

- **Buyer Functionality:** Public browsing without login, account registration with 6-digit email OTP, Google OAuth 2.0/OIDC login, profile management, wishlist (`/dashboard/wishlist`), and notification feed.
- **Search and Categories:** 9 hierarchical departments with subcategories, 14 featured brands, keyword search, autocomplete suggestions, offer-format/price/discount filters, and sorting.
- **Cart and Orders:** Persistent cookie-backed guest carts (`couponmart_cart_session`) merged automatically on login (`/api/v1/cart/merge`), stock validation, unpaid order cancellation, and 15-minute reservation holds with 60-second expiry cleanup.
- **Payment and Redemption:** Razorpay Standard Checkout integration with HMAC-SHA256 verification, gateway `payment.fetch()` confirmation, raw-body webhooks, one-time success celebration, and gated Fernet code reveal in `/dashboard/coupons` (plus receipt-tracked internal entitlement redemption when `PROMO_ENTITLEMENTS_ENABLED=true` outside production).
- **Seller Functionality:** Self-service seller activation (`/dashboard/settings`) retaining `BUYER` privileges, listing creation/editing/publishing/pausing, masked inventory vault (`****XXXX`), 500-row CSV validation preview/upload, and seller order tracking (`/dashboard/seller`).
- **Admin Functionality:** Backend RBAC roles (`ADMIN`, `SUPER_ADMIN`), protected panel routes (`/dashboard/admin`, `/dashboard/super-admin`), cross-user profile read access, and configurable `SELLER_LISTINGS_REQUIRE_ADMIN_APPROVAL` flag. Full admin moderation UI/APIs and Seller KYC remain planned.

---

## 4. Technology Stack

| Layer | Verified Technology | Purpose in System |
| --- | --- | --- |
| **Frontend** | Next.js `^16.4.6`, React `19.3.0`, TypeScript `^5`, Tailwind CSS `^4`, Axios `^1.20.0` | SSR storefront, App Router pages, client auth/cart state, API refresh interceptor |
| **Backend** | Python `3.13`, FastAPI, Uvicorn, Pydantic v2 | REST API (`/api/v1/*`), schema validation, middleware, reservation cleanup loop |
| **Database & ORM** | Neon PostgreSQL (`psycopg` v3), SQLAlchemy `2.0`, Alembic | Primary relational store (24 tables), row locking, 12 linear migrations |
| **Authentication** | `joserfc` (HS256 JWT), `Authlib` (Google OIDC + PKCE), `auth_sessions` | In-memory access tokens, rotating `HttpOnly` refresh cookies, Google login |
| **Security & Crypto** | `argon2-cffi` (Argon2id), `cryptography.fernet`, HMAC-SHA256 | Password hashing, OTP/cart/coupon hashes, at-rest coupon encryption |
| **Payments & Email** | `razorpay` SDK + Checkout JS, Resend / Brevo / SMTP (`httpx`) | Order/signature/webhook verification and 6-digit OTP email delivery |
| **Containers & QA** | Docker, Docker Compose, Pytest, Ruff, ESLint, `tsc` | Containerized dev services (`backend`, `frontend`) and automated verification |

---

## 5. System Architecture

```mermaid
flowchart LR
    Browser["User Browser\n(Buyer / Seller / Admin)"]
    Frontend["Frontend Container\nNext.js 16 + React 19 (:3000)"]
    Backend["Backend Container\nFastAPI + Services (:8000)"]
    DB[("Neon PostgreSQL\n24 Relational Tables")]
    Ext["External Services\nRazorpay | Google OIDC | Email"]

    Browser -->|"UI & Cookies"| Frontend
    Browser -->|"Checkout Modal"| Ext
    Frontend -->|"REST + Bearer JWT"| Backend
    Backend -->|"psycopg TLS (sslmode=require)"| DB
    Backend <-->|"Orders / Fetch / Webhooks / OAuth / OTP"| Ext
```

CouponMart uses a layered modular-monolith architecture where the FastAPI backend serves as the sole source of truth for authorization, pricing, stock locking, and payment state. The Next.js frontend handles SSR public pre-fetching and interactive client contexts (`AuthContext`, `CartContext`), while Neon PostgreSQL persists domain state with row-level locking (`SELECT ... FOR UPDATE`).

---

## 6. System Modules

| Module | Implemented Scope & Responsibilities |
| --- | --- |
| **Authentication** | Registration, Argon2id password hashing, 6-digit HMAC OTP verification, HS256 JWT + rotating `HttpOnly` refresh sessions, token reuse revocation, Google OAuth 2.0/OIDC (`PKCE S256`), and PostgreSQL rate limiting. |
| **Buyer** | Storefront discovery, category/brand/search filtering, guest/user cart merging, wishlist, notifications, order history, and post-payment coupon viewing. |
| **Seller** | Self-service `SellerProfile` activation (`BUYER` retained), listing CRUD, status toggling, masked inventory inspection, CSV preview/confirm uploads (<= 500 rows), and showcase-to-purchasable conversion. |
| **Admin** | Role/permission guards (`admin:access`, `super_admin:access`), `/dashboard/{admin,super-admin}` verification panels, and `GET /api/v1/users/{user_id}` access. Listing approval/user suspension UI and KYC remain deferred. |
| **Payment** | Razorpay order initialization in paise, idempotency keys, HMAC-SHA256 signature + `payment.fetch()` confirmation, raw-body webhooks, unpaid cancellation, and 60s expired-hold release. |
| **Coupon Management** | 2-level categories, 14 brands, Fernet-encrypted unit inventory (`REAL` vs `INTERNAL_ENTITLEMENT`), gated code release post-`CAPTURED`, and receipt-tracked entitlement redemption. |

---

## 7. UML and System Diagrams

### 7.1 Use Case Diagram

```mermaid
flowchart LR
    Guest["Guest Visitor"] --> UC1(("Browse & Search"))
    Guest --> UC2(("Manage Guest Cart"))
    Guest --> UC3(("Register & Verify OTP"))
    Buyer["Buyer (BUYER)"] --> UC1
    Buyer --> UC4(("Login / Google OAuth"))
    Buyer --> UC5(("Checkout via Razorpay"))
    Buyer --> UC6(("Unlock & Redeem Coupons"))
    Buyer --> UC7(("Activate Seller Profile"))
    Seller["Seller (SELLER)"] -.->|"inherits BUYER"| Buyer
    Seller --> UC8(("Create Listings & CSV Vault"))
    Admin["Admin / Super Admin"] --> UC9(("Verify Admin Panel & User Read"))
    UC5 --- Rzp(["Razorpay"])
    UC4 --- Goog(["Google OIDC"])
```

### 7.2 Data Flow Diagram (Level 1)

```mermaid
flowchart TB
    User(["Buyer / Seller / Admin"])
    P1["1.0 Auth & RBAC"]
    P2["2.0 Catalog & Cart"]
    P3["3.0 Seller Vault"]
    P4["4.0 Order & Razorpay"]
    P5["5.0 Coupon Reveal"]
    D1[("users, roles,\nauth_sessions, otp")]
    D2[("categories, brands,\nlistings, carts")]
    D3[("seller_profiles,\ninventory_items")]
    D4[("orders, payments,\nwebhooks, entitlements")]

    User -->|"Credentials / OAuth"| P1
    P1 <--> D1
    User -->|"Search / Cart Actions"| P2
    P2 <--> D2
    User -->|"Listings / CSV Codes"| P3
    P3 <--> D3
    P2 -->|"Active Cart"| P4
    P4 <-->|"AVAILABLE -> RESERVED -> SOLD"| D3
    P4 <-->|"Create / Verify / Webhook"| D4
    P4 -->|"Payment Confirmed"| P5
    P5 <--> D3
    P5 -->|"Decrypted Codes / Receipt"| User
```

### 7.3 Entity Relationship Diagram (Core Implemented Entities)

```mermaid
erDiagram
    users ||--o{ user_roles : "has"
    roles ||--o{ user_roles : "grants"
    users ||--o| seller_profiles : "activates"
    users ||--o{ carts : "owns"
    users ||--o{ orders : "places"
    users ||--o{ wishlist_items : "saves"
    categories ||--o{ categories : "parent_of"
    categories ||--o{ coupon_listings : "categorizes"
    brands ||--o{ coupon_listings : "featured_on"
    seller_profiles ||--o{ coupon_listings : "publishes"
    coupon_listings ||--o{ coupon_inventory_items : "stocks"
    carts ||--o{ cart_items : "holds"
    coupon_listings ||--o{ cart_items : "referenced_in"
    orders ||--o{ order_items : "contains"
    orders ||--o{ payment_records : "settled_by"
    order_items ||--o{ coupon_inventory_items : "allocates"
    order_items ||--o{ promo_entitlements : "issues"
```

---

## 8. Database Design

CouponMart uses **Neon PostgreSQL** via synchronous **SQLAlchemy 2.0** (`SessionLocal`, `pool_pre_ping=True`) and **Alembic** (`12` revisions, single head `50c3f1f37210`). Outside `ENVIRONMENT="test"`, `Settings` rejects SQLite and local DB hosts, enforcing TLS (`sslmode=require`).

| Table Group | Verified Tables (24 Total) | Purpose |
| --- | --- | --- |
| **Auth & Security** | `users`, `roles`, `user_roles`, `email_verification_codes`, `auth_sessions`, `auth_audit_events`, `rate_limit_buckets` | Account state, RBAC mappings, hashed OTPs, rotating sessions, audit logs, and rate limits |
| **Catalog & Showcase** | `categories`, `brands`, `catalog_products`, `promotional_banners` | 2-level department hierarchy, 14 brands, product templates, and homepage banners |
| **Seller & Inventory** | `seller_profiles`, `coupon_definitions`, `coupon_listings`, `coupon_inventory_items` | Seller stores, pricing/schedule metadata, and Fernet-encrypted voucher units |
| **Commerce & Payments** | `carts`, `cart_items`, `orders`, `order_items`, `payment_records`, `payment_webhook_events` | Guest/user carts, idempotent reservation orders, Razorpay attempts, and deduplicated webhooks |
| **Buyer Engagement** | `wishlist_items`, `user_notifications`, `promo_entitlements` | Saved offers, buyer/seller alerts, and post-payment promotional entitlement receipts |

---

## 9. Software Engineering Methodology

Repository history, `PROJECT_RULES.md`, and migration progression indicate an **incremental, phased modular-monolith development workflow** across three stages (Auth/RBAC -> Marketplace/Cart/Seller Vault -> Razorpay/CSV/Neon hardening):

1. **Requirement Analysis:** Defined domain boundaries, role permissions, and non-fake-data/security rules in `PROJECT_RULES.md`.
2. **System Design:** Modeled normalized 24-table relational schemas, REST contracts, and state transitions (`AVAILABLE -> RESERVED -> SOLD`).
3. **Implementation:** Built layered FastAPI routers/services/models and Next.js App Router feature modules.
4. **Integration:** Connected Neon PostgreSQL, Google OIDC, Resend/Brevo/SMTP email delivery, and Razorpay Checkout/webhooks.
5. **Testing:** Validated end-to-end API behavior and DB constraints with Pytest (`73` tests) alongside Ruff, ESLint, and TypeScript checks.

```mermaid
flowchart LR
    A["1. Requirement Analysis"] --> B["2. System & DB Design"] --> C["3. Implementation"] --> D["4. Integration"] --> E["5. Testing & Verification"]
```

---

## 10. Security

- **Authentication & Authorization:** HS256 JWT access tokens (`joserfc`, 15 min) held in React memory paired with rotating `HttpOnly` refresh cookies (`auth_sessions`) with family-wide reuse revocation; RBAC enforced via `require_permissions` and resource ownership checks.
- **Password & Token Hashing:** Passwords hashed with **Argon2id** (`argon2-cffi`); OTPs, refresh tokens, guest cart tokens, and coupon dedupe hashes stored via keyed **HMAC-SHA256**.
- **Input Validation & CSRF:** Pydantic v2 schemas (`ConfigDict(extra="forbid")`), `Origin` / `Sec-Fetch-Site` validation on cookie endpoints, and security response headers (`nosniff`, `DENY`, `Cache-Control: no-store` on private APIs).
- **Coupon Data Protection:** Voucher codes encrypted at rest with **Fernet** (`cryptography.fernet`) and released only after verified `CAPTURED` settlement.
- **Payment Verification:** Server-calculated INR paise totals, Razorpay HMAC-SHA256 signature verification, remote `payment.fetch()` confirmation, and deduplicated webhook verification.

---

## 11. Software Testing

Backend logic and API workflows are tested with **Pytest** (`backend/tests/`, 10 modules) using isolated SQLite databases with mocked email/OAuth/Razorpay clients, plus live **Neon PostgreSQL** integration tests (`test_neon_integration.py`). Backend linting runs via **Ruff**, and frontend static verification uses **ESLint** and **TypeScript (`tsc --noEmit`)**. No automated browser test framework (e.g., Playwright) is implemented.

| Test ID | Test Scenario | Expected Result | Actual Status |
| --- | --- | --- | --- |
| **TC-01** | User registration | Account created (`PENDING_VERIFICATION`), `BUYER` assigned, OTP sent | **PASS** (API — `test_auth_otp.py`) |
| **TC-02** | User login | Verified user receives JWT access token and `HttpOnly` refresh cookie | **PASS** (API — `test_auth_sessions.py`) |
| **TC-03** | Coupon browsing & search | Active listings displayed without exposing secret coupon codes | **PASS** (API — `test_marketplace_cart.py`) |
| **TC-04** | Add to cart & guest merge | Item added to guest/user cart and merged upon login | **PASS** (API — `test_marketplace_cart.py`) |
| **TC-05** | Checkout & Razorpay verify | Inventory locked (`RESERVED` -> `SOLD`), order `COMPLETED`, codes unlocked | **PASS** (API — `test_payments_razorpay.py`, mocked Razorpay) |
| **TC-06** | Unauthorized access | Unauthenticated or wrong-role request returns `401`/`403` | **PASS** (API — `test_rbac.py`) |
| **TC-07** | Seller onboarding & CSV vault | `SELLER` role activated; valid CSV encrypted, invalid/placeholder rejected | **PASS** (API — `test_seller_marketplace.py`, `test_showcase_marketplace.py`) |
| **TC-08** | Neon DB & Alembic migrations | Single Alembic head upgrades/downgrades; Neon transactions persist cleanly | **PASS** (`test_migrations.py`, `test_neon_integration.py`) |
| **TC-09** | Admin listing approval UI | Admin approves or rejects `PENDING_REVIEW` listings | **Not Tested** (Admin moderation UI/API not implemented) |
| **TC-10** | Browser E2E UI flows | Headless browser verifies rendered React checkout & dashboards | **Not Tested** (Playwright not configured in repo) |

**Observed Verification Run Summary:** `pytest -v` (`73 passed` in `38.55s`), `ruff check` (`All checks passed`), `npm run lint` (`Passed`), `npx tsc --noEmit` (`Passed`), `npm run build` (`Failed` in offline sandbox fetching Google Fonts). Docker verification (`scripts/verify_docker.sh`) was not executed (daemon stopped).

---

## 12. Installation and Execution

### Prerequisites
- Python `3.13+`, Node.js `24.x` (or `20+`), Neon PostgreSQL connection string (`sslmode=require`), and optional Docker / Docker Compose V2.

### Environment Setup
```bash
cp .env.example .env
```
Configure required placeholders in `.env`: `DATABASE_URL` (Neon URL with `?sslmode=require`), `AUTH_SECRET` (>= 32 chars), `ENCRYPTION_KEY`, `EMAIL_PROVIDER`/`EMAIL_API_KEY`/`EMAIL_FROM_ADDRESS`, and optional `RAZORPAY_*` / `GOOGLE_*` credentials. Never commit `.env`.

### Database & Backend Startup
```bash
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
API docs: `http://localhost:8000/docs` | Health check: `http://localhost:8000/health`

### Frontend Startup
```bash
cd frontend
npm install
npm run dev
```
Web application: `http://localhost:3000`

### Docker Execution (Supported via `docker-compose.yml`)
```bash
docker compose up --build
docker compose exec backend alembic upgrade head
```
*(Note: `docker-compose.yml` runs `backend` and `frontend` against external Neon `DATABASE_URL`; there is no local `db` container.)*

---

## 13. Project Structure

```text
CouponMart/
├── .env.example             # Environment variable template (safe placeholders)
├── docker-compose.yml       # Local container orchestration (backend + frontend)
├── PROJECT_RULES.md         # Engineering guidelines and verification standards
├── docs/architecture.md     # Concise system architecture notes
├── scripts/                 # dev.sh, db_migrate.sh, verify_docker.sh
├── backend/
│   ├── app/
│   │   ├── api/             # FastAPI dependencies (auth/RBAC/CSRF) & 8 API routers
│   │   ├── core/            # config.py, security.py, permissions.py, cache.py, exceptions.py
│   │   ├── db/              # session.py, base.py, showcase catalog seeder
│   │   ├── models/          # 24 SQLAlchemy ORM tables
│   │   ├── schemas/         # Pydantic v2 request/response schemas
│   │   └── services/        # Auth, OAuth, marketplace, cart, seller, order, payment, audit
│   ├── migrations/          # Alembic env and 12 linear migrations (head: 50c3f1f37210)
│   └── tests/               # 10 Pytest modules (73 tests)
└── frontend/
    ├── app/                 # Next.js App Router pages (storefront, auth, cart, checkout, dashboard)
    ├── components/          # Shared Footer and UI primitives (Button, GoogleIcon)
    ├── features/            # auth, cart, dashboard, marketplace, and seller modules
    ├── services/api.ts      # Axios client with single-flight JWT refresh interceptor
    └── public/              # Brand logos and storefront visual assets
```

---

## 14. Limitations and Future Enhancements

**Current Limitations:**
- Full Admin/Super-Admin moderation consoles (listing review, user suspension) and Seller KYC workflows are not implemented.
- Seller payout ledgers and automated bank settlements are outside the current scope (`platform_fee_amount` defaults to `0.00`).
- Automated browser E2E testing (Playwright) and test coverage reporting are not configured; `PublicMarketplaceCache` is single-process in-memory.
- `scripts/verify_docker.sh` still references a legacy `db` service removed when `docker-compose.yml` moved to Neon PostgreSQL.

**Planned Enhancements:**
- Build Admin moderation endpoints/UI for `PENDING_REVIEW` listings and Seller KYC verification.
- Add automated Playwright browser tests and Redis-backed shared caching (`REDIS_URL`).
- Configure production CI/CD workflows and cloud deployment targets (Vercel + Render + Neon).

---

## 15. Conclusion

The **Online Coupon Marketplace (CouponMart)** project successfully demonstrates the design, implementation, security hardening, and verification of a full-stack web application for **Software Engineering and Testing (SET)** at **Galgotias University**. Built by **SUDARSHAN KUMAR** (Roll No. `24SCSE1010655`) and **MUKHAR**, the system applies modular client-server architecture, relational normalization across 24 PostgreSQL tables, Fernet credential encryption, Razorpay payment verification, and automated Pytest verification to solve real-world problems in digital coupon exchange.

---

## 16. References

- **Next.js:** https://nextjs.org/docs
- **React:** https://react.dev/reference/react
- **TypeScript:** https://www.typescriptlang.org/docs/
- **Tailwind CSS:** https://tailwindcss.com/docs
- **FastAPI:** https://fastapi.tiangolo.com/
- **SQLAlchemy 2.0:** https://docs.sqlalchemy.org/en/20/
- **Alembic:** https://alembic.sqlalchemy.org/en/latest/
- **PostgreSQL & Neon:** https://www.postgresql.org/docs/ | https://neon.tech/docs
- **Argon2-cffi / joserfc / Authlib / Cryptography:** https://argon2-cffi.readthedocs.io/ | https://jose.authlib.org/ | https://docs.authlib.org/ | https://cryptography.io/en/latest/fernet/
- **Razorpay Docs:** https://razorpay.com/docs/
- **Pytest / Ruff / Docker Compose:** https://docs.pytest.org/ | https://docs.astral.sh/ruff/ | https://docs.docker.com/compose/
