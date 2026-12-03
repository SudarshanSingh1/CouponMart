import asyncio
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.routes.api import api_router
from app.core.config import settings
from app.core.exceptions import add_exception_handlers
from app.core.logging import logger
from app.db.session import SessionLocal, engine
from app.services import marketplace_service
from app.services.order_service import release_expired_reservations


async def _warm_public_marketplace() -> None:
    def _warm_sync() -> None:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
            marketplace_service.get_homepage_data(db)
            marketplace_service.get_brands(db)

    try:
        await asyncio.to_thread(_warm_sync)
        logger.info("Pre-warmed DB pool and public marketplace cache.")
    except SQLAlchemyError as exc:
        logger.warning("Public cache warm-up skipped due to DB error: %s", type(exc).__name__)


async def _reservation_cleanup_loop() -> None:
    while True:
        await asyncio.sleep(60)
        try:
            with SessionLocal() as db:
                released = release_expired_reservations(db)
                if released > 0:
                    logger.info("Released %d expired order reservation(s).", released)
        except SQLAlchemyError as exc:
            logger.warning("Reservation cleanup skipped due to DB error: %s", type(exc).__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    if not settings.is_auth_secret_valid():
        logger.warning(
            "AUTH_SECRET is not configured with a >= 32 character secret. "
            "Token issuance and verification will fail until AUTH_SECRET is set."
        )
    if not settings.is_email_configured():
        logger.warning(
            "Email provider '%s' credentials are not configured. "
            "Registration and OTP resend emails will return HTTP 503 until configured.",
            settings.EMAIL_PROVIDER,
        )
    else:
        logger.info(
            "Email provider '%s' configured for sender '%s'.",
            settings.EMAIL_PROVIDER,
            settings.EMAIL_FROM_ADDRESS,
        )
    if not settings.is_razorpay_configured():
        logger.warning(
            "Razorpay API credentials are not configured. "
            "Checkout payment creation will return HTTP 503 until RAZORPAY_KEY_ID and "
            "RAZORPAY_KEY_SECRET are set."
        )
    else:
        logger.info("Payment provider '%s' credentials configured.", settings.PAYMENT_PROVIDER)

    cleanup_task = None
    warmup_task = None
    if settings.ENVIRONMENT != "test":
        warmup_task = asyncio.create_task(_warm_public_marketplace())
        cleanup_task = asyncio.create_task(_reservation_cleanup_loop())

    try:
        yield
    finally:
        for task in (warmup_task, cleanup_task):
            if task is not None and not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan,
)

# Compress responses >= 500 bytes (before outer CORS & security headers middleware)
app.add_middleware(GZipMiddleware, minimum_size=500)

# CORS Middleware for secure frontend-backend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "X-Requested-With"],
)


_PRIVATE_NO_STORE_PREFIXES = (
    f"{settings.API_V1_STR}/auth",
    f"{settings.API_V1_STR}/cart",
    f"{settings.API_V1_STR}/orders",
    f"{settings.API_V1_STR}/payments",
    f"{settings.API_V1_STR}/seller",
    f"{settings.API_V1_STR}/admin",
    f"{settings.API_V1_STR}/users",
)


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    started_at = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - started_at) * 1000.0
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.1f}"
    if request.url.path.startswith(_PRIVATE_NO_STORE_PREFIXES):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"
    if elapsed_ms > 500.0 and settings.ENVIRONMENT != "test":
        logger.warning(
            "Slow request: %s %s -> %d in %.1fms",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
    return response


add_exception_handlers(app)

app.include_router(api_router, prefix=settings.API_V1_STR)


@app.get("/health", tags=["health"])
async def health_check():
    db_status = "connected"
    http_status = 200
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        db_status = "unavailable"
        http_status = 503

    payload = {
        "status": "ok" if db_status == "connected" else "degraded",
        "project": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
        "database": db_status,
        "database_dialect": engine.dialect.name,
        "auth_configured": settings.is_auth_secret_valid(),
        "email_provider": {
            "provider": settings.EMAIL_PROVIDER,
            "configured": settings.is_email_configured(),
        },
        "google_oauth": {
            "configured": settings.is_google_oauth_configured(),
        },
        "payment_provider": {
            "provider": settings.PAYMENT_PROVIDER,
            "configured": settings.is_razorpay_configured(),
            "webhook_configured": settings.is_razorpay_webhook_configured(),
        },
    }
    return JSONResponse(status_code=http_status, content=payload)
