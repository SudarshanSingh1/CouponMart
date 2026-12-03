import hashlib
import hmac
import json
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Optional

import razorpay
import razorpay.errors
import requests
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.cache import invalidate_marketplace_cache
from app.core.config import settings
from app.core.exceptions import APIException
from app.core.logging import logger
from app.models.commerce import Order, OrderItem, PaymentRecord, PaymentWebhookEvent
from app.models.marketplace import CouponInventoryItem
from app.models.user import User
from app.schemas.commerce import OrderOut
from app.schemas.payments import (
    PaymentConfigOut,
    RazorpayCheckoutOrderOut,
    RazorpayCreateOrderRequest,
    RazorpayFailureRequest,
    RazorpayVerifyPaymentRequest,
    WebhookAckOut,
)
from app.services import order_service
from app.services.audit_service import record_auth_audit_event
from app.utils.datetime_utils import ensure_utc, utcnow

_WEBHOOK_SUPPORTED_EVENTS = frozenset(
    {
        "payment.captured",
        "order.paid",
        "payment.failed",
        "refund.processed",
        "payment.refunded",
    }
)


def to_subunits(amount: Decimal) -> int:
    quantized = (amount * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(quantized)


def _require_razorpay_credentials() -> tuple[str, str]:
    if not settings.is_razorpay_configured():
        raise APIException(
            message="Razorpay payment credentials are not configured on the backend.",
            status_code=503,
            error_code="PAYMENT_GATEWAY_NOT_CONFIGURED",
        )
    return str(settings.RAZORPAY_KEY_ID), str(settings.RAZORPAY_KEY_SECRET)


def _require_webhook_secret() -> str:
    if not settings.is_razorpay_webhook_configured():
        raise APIException(
            message="Razorpay webhook secret is not configured on the backend.",
            status_code=503,
            error_code="PAYMENT_WEBHOOK_NOT_CONFIGURED",
        )
    return str(settings.RAZORPAY_WEBHOOK_SECRET)


def get_razorpay_client() -> razorpay.Client:
    key_id, key_secret = _require_razorpay_credentials()
    return razorpay.Client(auth=(key_id, key_secret))


def get_payment_config() -> PaymentConfigOut:
    configured = settings.is_razorpay_configured()
    return PaymentConfigOut(
        provider=settings.PAYMENT_PROVIDER,
        configured=configured,
        webhook_configured=settings.is_razorpay_webhook_configured(),
        currency=settings.RAZORPAY_CURRENCY.upper(),
        key_id=str(settings.RAZORPAY_KEY_ID) if configured else None,
        reservation_timeout_minutes=settings.PAYMENT_RESERVATION_TIMEOUT_MINUTES,
    )


def _validate_order_amount_and_currency(total_amount: Decimal, currency: str) -> int:
    expected_currency = settings.RAZORPAY_CURRENCY.upper()
    if currency.upper() != expected_currency:
        raise APIException(
            message=f"Unsupported payment currency '{currency}'. Expected {expected_currency}.",
            status_code=400,
            error_code="INVALID_CURRENCY",
        )
    min_amt = Decimal(settings.RAZORPAY_MIN_AMOUNT_INR)
    max_amt = Decimal(settings.RAZORPAY_MAX_AMOUNT_INR)
    if total_amount < min_amt or total_amount > max_amt:
        raise APIException(
            message=(
                f"Order total must be between {expected_currency} {min_amt} "
                f"and {expected_currency} {max_amt}."
            ),
            status_code=400,
            error_code="AMOUNT_OUT_OF_RANGE",
        )
    subunits = to_subunits(total_amount)
    if subunits <= 0:
        raise APIException(
            message="Order amount must be greater than zero.",
            status_code=400,
            error_code="INVALID_AMOUNT",
        )
    return subunits


def _create_remote_razorpay_order(
    client: razorpay.Client,
    *,
    amount_subunits: int,
    currency: str,
    receipt: str,
    order_id: int,
    order_number: str,
    buyer_id: int,
) -> dict[str, Any]:
    try:
        rzp_order = client.order.create(
            {
                "amount": amount_subunits,
                "currency": currency,
                "receipt": receipt[:40],
                "payment_capture": 1,
                "notes": {
                    "order_id": str(order_id),
                    "order_number": order_number,
                    "buyer_id": str(buyer_id),
                },
            },
            timeout=10,
        )
    except (
        razorpay.errors.BadRequestError,
        razorpay.errors.GatewayError,
        razorpay.errors.ServerError,
        requests.RequestException,
    ) as exc:
        logger.error("Razorpay order creation failed: %s", type(exc).__name__)
        raise APIException(
            message="Unable to initialize Razorpay payment order right now. Please try again.",
            status_code=502,
            error_code="PAYMENT_PROVIDER_ERROR",
        ) from exc

    if not isinstance(rzp_order, dict) or not rzp_order.get("id"):
        logger.error("Razorpay order creation returned malformed response")
        raise APIException(
            message="Payment gateway returned an incomplete order response.",
            status_code=502,
            error_code="PAYMENT_PROVIDER_ERROR",
        )
    return rzp_order


def _build_checkout_response(
    db: Session,
    *,
    order: Order,
    payment_record: PaymentRecord,
    user: User,
    description: str,
) -> RazorpayCheckoutOrderOut:
    key_id, _ = _require_razorpay_credentials()
    reloaded = order_service.load_order(db, order.id)
    return RazorpayCheckoutOrderOut(
        order=order_service.serialize_order(reloaded),
        razorpay_key_id=key_id,
        razorpay_order_id=str(payment_record.provider_order_id),
        amount=order.total_amount,
        amount_subunits=payment_record.amount_subunits,
        currency=order.currency,
        receipt=order.order_number,
        prefill_name=user.full_name,
        prefill_email=user.email,
        description=description,
    )


def create_razorpay_order_for_user(
    db: Session,
    *,
    user: User,
    payload: RazorpayCreateOrderRequest,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> RazorpayCheckoutOrderOut:
    order_service.release_expired_reservations(db)
    client = get_razorpay_client()
    now = utcnow()
    expected_currency = settings.RAZORPAY_CURRENCY.upper()

    # Path 1: Resume or retry payment on an existing buyer-owned order
    if payload.order_id is not None:
        order = db.execute(
            select(Order)
            .options(
                selectinload(Order.items).selectinload(OrderItem.listing),
                selectinload(Order.payment_records),
            )
            .where(Order.id == payload.order_id)
            .with_for_update()
        ).scalar_one_or_none()
        if order is None:
            raise APIException(
                message="Order not found.", status_code=404, error_code="ORDER_NOT_FOUND"
            )
        if order.buyer_id != user.id:
            raise APIException(
                message="You do not have permission to pay for this order.",
                status_code=403,
                error_code="FORBIDDEN",
            )
        if order.order_status in ("PAID", "PROCESSING", "COMPLETED"):
            raise APIException(
                message="This order has already been paid.",
                status_code=409,
                error_code="ORDER_ALREADY_PAID",
            )
        if order.order_status in ("CANCELLED", "REFUNDED", "DISPUTED"):
            raise APIException(
                message=(
                    f"Order with status '{order.order_status}' cannot accept payments. "
                    "Please start a new checkout from your cart."
                ),
                status_code=409,
                error_code="ORDER_CANNOT_PAY",
            )

        # Ensure reserved inventory for every line item is still held cleanly
        expected_units = sum(item.quantity for item in order.items)
        held_units = (
            db.execute(
                select(CouponInventoryItem)
                .where(
                    CouponInventoryItem.order_item_id.in_([i.id for i in order.items]),
                    CouponInventoryItem.inventory_status == "RESERVED",
                )
                .with_for_update()
            )
            .scalars()
            .all()
            if order.items
            else []
        )
        if len(held_units) < expected_units:
            raise APIException(
                message="Reservation for this order is no longer valid.",
                status_code=409,
                error_code="RESERVATION_EXPIRED",
            )

        subunits = _validate_order_amount_and_currency(order.total_amount, order.currency)
        latest_payment = next(
            iter(
                sorted(
                    order.payment_records,
                    key=lambda r: (ensure_utc(r.created_at), r.id),
                    reverse=True,
                )
            ),
            None,
        )
        new_expiry = now + timedelta(minutes=settings.PAYMENT_RESERVATION_TIMEOUT_MINUTES)
        order.reservation_expires_at = new_expiry
        order.order_status = "PENDING_PAYMENT"
        order.updated_at = now
        for unit in held_units:
            unit.reserved_until = new_expiry
            unit.updated_at = now

        if (
            latest_payment is not None
            and latest_payment.payment_status in ("CREATED", "PENDING")
            and latest_payment.provider_order_id
            and latest_payment.amount_subunits == subunits
        ):
            db.commit()
            return _build_checkout_response(
                db,
                order=order,
                payment_record=latest_payment,
                user=user,
                description=f"CouponMart Order {order.order_number}",
            )

        attempt_num = len(order.payment_records) + 1
        rzp_order = _create_remote_razorpay_order(
            client,
            amount_subunits=subunits,
            currency=order.currency,
            receipt=f"{order.order_number}-R{attempt_num}",
            order_id=order.id,
            order_number=order.order_number,
            buyer_id=user.id,
        )
        payment_rec = PaymentRecord(
            order_id=order.id,
            user_id=order.buyer_id,
            provider=settings.PAYMENT_PROVIDER,
            provider_order_id=str(rzp_order["id"]),
            payment_status="CREATED",
            amount=order.total_amount,
            amount_subunits=subunits,
            currency=order.currency,
            idempotency_key=payload.idempotency_key,
            status_reason="Razorpay retry order initialized.",
            created_at=now,
            updated_at=now,
        )
        db.add(payment_rec)
        db.commit()
        return _build_checkout_response(
            db,
            order=order,
            payment_record=payment_rec,
            user=user,
            description=f"CouponMart Order {order.order_number}",
        )

    # Path 2: New checkout from active user cart (with idempotency key deduplication)
    existing = db.execute(
        select(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.listing),
            selectinload(Order.payment_records),
        )
        .where(
            Order.buyer_id == user.id,
            Order.idempotency_key == payload.idempotency_key,
        )
        .with_for_update()
    ).scalar_one_or_none()
    if existing is not None:
        if existing.order_status in ("PAID", "PROCESSING", "COMPLETED"):
            raise APIException(
                message="An order for this checkout attempt has already been paid.",
                status_code=409,
                error_code="ORDER_ALREADY_PAID",
            )
        if existing.order_status == "CANCELLED":
            raise APIException(
                message="This order was cancelled. Please start a fresh checkout.",
                status_code=409,
                error_code="ORDER_ALREADY_CANCELLED",
            )
        latest_rec = next(
            iter(
                sorted(
                    existing.payment_records,
                    key=lambda r: (ensure_utc(r.created_at), r.id),
                    reverse=True,
                )
            ),
            None,
        )
        if (
            latest_rec is not None
            and latest_rec.payment_status in ("CREATED", "PENDING")
            and latest_rec.provider_order_id
        ):
            return _build_checkout_response(
                db,
                order=existing,
                payment_record=latest_rec,
                user=user,
                description=f"CouponMart Order {existing.order_number}",
            )

    order, description = order_service.reserve_cart_for_checkout(
        db,
        user=user,
        idempotency_key=payload.idempotency_key,
        notes=payload.notes,
        reservation_minutes=settings.PAYMENT_RESERVATION_TIMEOUT_MINUTES,
        currency=expected_currency,
    )

    try:
        subunits = _validate_order_amount_and_currency(order.total_amount, order.currency)
        rzp_order = _create_remote_razorpay_order(
            client,
            amount_subunits=subunits,
            currency=order.currency,
            receipt=order.order_number,
            order_id=order.id,
            order_number=order.order_number,
            buyer_id=user.id,
        )
    except Exception:
        # Roll back inventory reservation and cart conversion atomically if Razorpay creation fails
        db.rollback()
        raise

    payment_rec = PaymentRecord(
        order_id=order.id,
        user_id=order.buyer_id,
        provider=settings.PAYMENT_PROVIDER,
        provider_order_id=str(rzp_order["id"]),
        payment_status="CREATED",
        amount=order.total_amount,
        amount_subunits=subunits,
        currency=order.currency,
        idempotency_key=payload.idempotency_key,
        status_reason="Razorpay order created; awaiting buyer checkout completion.",
        created_at=now,
        updated_at=now,
    )
    db.add(payment_rec)
    record_auth_audit_event(
        db,
        event_type="PAYMENT_ORDER_CREATED",
        outcome="SUCCESS",
        user_id=user.id,
        email=user.email,
        ip_address=ip_address,
        user_agent=user_agent,
        details={
            "order_id": order.id,
            "order_number": order.order_number,
            "provider_order_id": payment_rec.provider_order_id,
            "amount_subunits": subunits,
        },
    )
    db.commit()
    invalidate_marketplace_cache()
    return _build_checkout_response(
        db,
        order=order,
        payment_record=payment_rec,
        user=user,
        description=description,
    )


def verify_razorpay_payment(
    db: Session,
    *,
    user: User,
    payload: RazorpayVerifyPaymentRequest,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> OrderOut:
    client = get_razorpay_client()
    now = utcnow()

    # Phase 1: Validate order/payment ownership, currency/amount, and local HMAC signature
    # before making any external Razorpay HTTP request (no row locks held across network I/O).
    order_snapshot = db.execute(
        select(Order)
        .options(selectinload(Order.payment_records))
        .where(Order.id == payload.order_id)
    ).scalar_one_or_none()
    if order_snapshot is None:
        raise APIException(
            message="Order not found.", status_code=404, error_code="ORDER_NOT_FOUND"
        )
    if order_snapshot.buyer_id != user.id:
        raise APIException(
            message="You do not have permission to verify payment for this order.",
            status_code=403,
            error_code="FORBIDDEN",
        )
    if order_snapshot.order_status == "CANCELLED":
        raise APIException(
            message="Cancelled orders cannot be confirmed.",
            status_code=409,
            error_code="ORDER_ALREADY_CANCELLED",
        )

    payment_snapshot = next(
        (
            rec
            for rec in order_snapshot.payment_records
            if rec.provider_order_id == payload.razorpay_order_id
        ),
        None,
    )
    if payment_snapshot is None:
        raise APIException(
            message="Payment order reference does not match this CouponMart order.",
            status_code=404,
            error_code="PAYMENT_RECORD_NOT_FOUND",
        )

    expected_subunits = to_subunits(order_snapshot.total_amount)
    expected_currency = order_snapshot.currency.upper()
    if (
        payment_snapshot.amount_subunits != expected_subunits
        or expected_currency != settings.RAZORPAY_CURRENCY.upper()
    ):
        raise APIException(
            message="Order amount or currency validation failed.",
            status_code=400,
            error_code="PAYMENT_MISMATCH",
        )

    # Cryptographic HMAC-SHA256 verification via official Razorpay SDK utility (compare_digest)
    try:
        client.utility.verify_payment_signature(
            {
                "razorpay_order_id": payload.razorpay_order_id,
                "razorpay_payment_id": payload.razorpay_payment_id,
                "razorpay_signature": payload.razorpay_signature,
            }
        )
    except razorpay.errors.SignatureVerificationError as exc:
        record_auth_audit_event(
            db,
            event_type="PAYMENT_SIGNATURE_FAILED",
            outcome="FAILURE",
            user_id=user.id,
            email=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={
                "order_id": order_snapshot.id,
                "provider_order_id": payload.razorpay_order_id,
                "provider_payment_id": payload.razorpay_payment_id,
            },
            commit=True,
        )
        raise APIException(
            message="Payment signature verification failed.",
            status_code=400,
            error_code="INVALID_PAYMENT_SIGNATURE",
        ) from exc

    # Fast-path idempotency when webhook or prior callback already captured this exact payment
    if (
        order_snapshot.order_status in ("PAID", "COMPLETED")
        and payment_snapshot.payment_status == "CAPTURED"
    ):
        if (
            payment_snapshot.provider_payment_id
            and payment_snapshot.provider_payment_id != payload.razorpay_payment_id
        ):
            raise APIException(
                message="Order was already settled with a different payment reference.",
                status_code=409,
                error_code="DUPLICATE_PAYMENT_CONFLICT",
            )
        if not payment_snapshot.provider_signature_verified:
            locked_payment = db.execute(
                select(PaymentRecord)
                .where(PaymentRecord.id == payment_snapshot.id)
                .with_for_update()
            ).scalar_one()
            locked_payment.provider_signature_verified = True
            locked_payment.verified_at = locked_payment.verified_at or now
            locked_payment.captured_at = locked_payment.captured_at or now
            locked_payment.updated_at = now
            db.commit()
        return order_service.serialize_order(order_service.load_order(db, order_snapshot.id))

    # Release read snapshot cleanly before querying Razorpay remotely
    db.rollback()

    # Phase 2: Query Razorpay's server API outside DB row locks
    try:
        rzp_payment = client.payment.fetch(payload.razorpay_payment_id, timeout=10)
    except (
        razorpay.errors.BadRequestError,
        razorpay.errors.GatewayError,
        razorpay.errors.ServerError,
        requests.RequestException,
    ) as exc:
        logger.error("Razorpay payment fetch failed: %s", type(exc).__name__)
        raise APIException(
            message="Unable to confirm payment status with Razorpay right now.",
            status_code=502,
            error_code="PAYMENT_PROVIDER_ERROR",
        ) from exc

    remote_order_id = str(rzp_payment.get("order_id") or "")
    remote_amount = rzp_payment.get("amount")
    remote_currency = str(rzp_payment.get("currency") or "").upper()
    remote_status = str(rzp_payment.get("status") or "").lower()

    if (
        remote_order_id != payload.razorpay_order_id
        or remote_amount != expected_subunits
        or remote_currency != expected_currency
    ):
        record_auth_audit_event(
            db,
            event_type="PAYMENT_VALIDATION_MISMATCH",
            outcome="FAILURE",
            user_id=user.id,
            email=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={
                "order_id": payload.order_id,
                "provider_order_id": payload.razorpay_order_id,
                "remote_order_id": remote_order_id,
                "remote_currency": remote_currency,
            },
            commit=True,
        )
        raise APIException(
            message="Payment details returned by gateway do not match this order.",
            status_code=400,
            error_code="PAYMENT_MISMATCH",
        )

    # Phase 3: Short atomic locking transaction to persist verified status and fulfill inventory
    order = db.execute(
        select(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.listing),
            selectinload(Order.payment_records),
            selectinload(Order.buyer),
        )
        .where(Order.id == payload.order_id)
        .with_for_update()
    ).scalar_one_or_none()
    if order is None:
        raise APIException(
            message="Order not found.", status_code=404, error_code="ORDER_NOT_FOUND"
        )
    if order.buyer_id != user.id:
        raise APIException(
            message="You do not have permission to verify payment for this order.",
            status_code=403,
            error_code="FORBIDDEN",
        )
    if order.order_status == "CANCELLED":
        raise APIException(
            message="Cancelled orders cannot be confirmed.",
            status_code=409,
            error_code="ORDER_ALREADY_CANCELLED",
        )

    payment_rec = db.execute(
        select(PaymentRecord)
        .where(
            PaymentRecord.order_id == order.id,
            PaymentRecord.provider_order_id == payload.razorpay_order_id,
        )
        .with_for_update()
    ).scalar_one_or_none()
    if payment_rec is None:
        raise APIException(
            message="Payment order reference does not match this CouponMart order.",
            status_code=404,
            error_code="PAYMENT_RECORD_NOT_FOUND",
        )

    # Idempotency check if concurrent webhook settled this order during Phase 2
    if order.order_status in ("PAID", "COMPLETED") and payment_rec.payment_status == "CAPTURED":
        if (
            payment_rec.provider_payment_id
            and payment_rec.provider_payment_id != payload.razorpay_payment_id
        ):
            raise APIException(
                message="Order was already settled with a different payment reference.",
                status_code=409,
                error_code="DUPLICATE_PAYMENT_CONFLICT",
            )
        if not payment_rec.provider_signature_verified:
            payment_rec.provider_signature_verified = True
            payment_rec.verified_at = payment_rec.verified_at or now
            payment_rec.captured_at = payment_rec.captured_at or now
            payment_rec.updated_at = now
            db.commit()
        return order_service.serialize_order(order_service.load_order(db, order.id))

    if (
        payment_rec.provider_payment_id
        and payment_rec.provider_payment_id != payload.razorpay_payment_id
        and payment_rec.payment_status == "CAPTURED"
    ):
        raise APIException(
            message="Order already has a captured payment reference.",
            status_code=409,
            error_code="DUPLICATE_PAYMENT_CONFLICT",
        )

    existing_pay_owner = db.execute(
        select(PaymentRecord.id).where(
            PaymentRecord.provider_payment_id == payload.razorpay_payment_id,
            PaymentRecord.id != payment_rec.id,
        )
    ).scalar_one_or_none()
    if existing_pay_owner is not None:
        raise APIException(
            message="This payment reference is already bound to another payment record.",
            status_code=409,
            error_code="DUPLICATE_PAYMENT_CONFLICT",
        )

    payment_rec.user_id = payment_rec.user_id or order.buyer_id
    payment_rec.provider_payment_id = payload.razorpay_payment_id
    payment_rec.provider_signature_verified = True
    payment_rec.verified_at = now
    payment_rec.updated_at = now

    if remote_status == "captured":
        payment_rec.status_reason = "Verified via signature and Razorpay payment status."
        try:
            updated_order = order_service.fulfill_paid_order(
                db,
                order=order,
                payment_record=payment_rec,
                source="checkout_callback",
                ip_address=ip_address,
                user_agent=user_agent,
            )
            db.commit()
            invalidate_marketplace_cache()
        except IntegrityError as exc:
            db.rollback()
            raise APIException(
                message="This payment reference is already bound to another payment record.",
                status_code=409,
                error_code="DUPLICATE_PAYMENT_CONFLICT",
            ) from exc
        return order_service.serialize_order(updated_order)

    if remote_status == "authorized":
        payment_rec.payment_status = "AUTHORIZED"
        payment_rec.status_reason = "Payment authorized by issuer; awaiting capture webhook."
        db.commit()
        return order_service.serialize_order(order_service.load_order(db, order.id))

    if remote_status == "failed":
        payment_rec.payment_status = "FAILED"
        payment_rec.failure_code = str(rzp_payment.get("error_code") or "")[:64] or None
        payment_rec.failure_description = str(
            rzp_payment.get("error_description") or "Payment failed at gateway."
        )[:255]
        payment_rec.status_reason = payment_rec.failure_description
        if order.order_status == "PENDING_PAYMENT":
            order.order_status = "PAYMENT_FAILED"
            order.updated_at = now
        db.commit()
        raise APIException(
            message=payment_rec.failure_description or "Payment failed at gateway.",
            status_code=400,
            error_code="PAYMENT_FAILED",
        )

    payment_rec.payment_status = "PENDING"
    payment_rec.status_reason = f"Payment status '{remote_status}' pending final confirmation."
    db.commit()
    return order_service.serialize_order(order_service.load_order(db, order.id))


def record_razorpay_failure(
    db: Session,
    *,
    user: User,
    payload: RazorpayFailureRequest,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> OrderOut:
    order = db.execute(
        select(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.listing),
            selectinload(Order.payment_records),
        )
        .where(Order.id == payload.order_id)
        .with_for_update()
    ).scalar_one_or_none()
    if order is None:
        raise APIException(
            message="Order not found.", status_code=404, error_code="ORDER_NOT_FOUND"
        )
    if order.buyer_id != user.id:
        raise APIException(
            message="You do not have permission to update this order.",
            status_code=403,
            error_code="FORBIDDEN",
        )

    if order.order_status in ("PAID", "PROCESSING", "COMPLETED", "CANCELLED"):
        return order_service.serialize_order(order_service.load_order(db, order.id))

    now = utcnow()
    target_rec = None
    for rec in sorted(
        order.payment_records,
        key=lambda r: (ensure_utc(r.created_at), r.id),
        reverse=True,
    ):
        if payload.razorpay_order_id and rec.provider_order_id != payload.razorpay_order_id:
            continue
        target_rec = rec
        break

    if target_rec is not None and target_rec.payment_status != "CAPTURED":
        if payload.razorpay_payment_id:
            target_rec.provider_payment_id = payload.razorpay_payment_id
        target_rec.failure_code = payload.error_code
        target_rec.failure_description = payload.error_description
        if payload.cancelled_by_user:
            target_rec.payment_status = "PENDING"
            target_rec.status_reason = "Checkout dismissed before payment completion."
        else:
            target_rec.payment_status = "FAILED"
            target_rec.status_reason = (
                payload.error_description or "Payment failed during checkout."
            )
            order.order_status = "PAYMENT_FAILED"
            order.updated_at = now
        target_rec.updated_at = now

    record_auth_audit_event(
        db,
        event_type="PAYMENT_CHECKOUT_ABORTED" if payload.cancelled_by_user else "PAYMENT_FAILED",
        outcome="FAILURE",
        user_id=user.id,
        email=user.email,
        ip_address=ip_address,
        user_agent=user_agent,
        details={
            "order_id": order.id,
            "provider_order_id": payload.razorpay_order_id,
            "cancelled_by_user": payload.cancelled_by_user,
            "error_code": payload.error_code,
        },
    )
    db.commit()
    return order_service.serialize_order(order_service.load_order(db, order.id))


def _verify_webhook_raw_hmac(raw_body: bytes, signature: str, secret: str) -> bool:
    digest = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(digest, signature.strip())


def process_razorpay_webhook(
    db: Session,
    *,
    raw_body: bytes,
    signature: Optional[str],
    event_id: Optional[str],
    ip_address: Optional[str] = None,
) -> WebhookAckOut:
    webhook_secret = _require_webhook_secret()
    if not signature or not _verify_webhook_raw_hmac(raw_body, signature, webhook_secret):
        logger.warning("Rejected Razorpay webhook with invalid or missing signature.")
        raise APIException(
            message="Invalid Razorpay webhook signature.",
            status_code=400,
            error_code="INVALID_WEBHOOK_SIGNATURE",
        )

    try:
        body = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise APIException(
            message="Invalid JSON webhook payload.",
            status_code=400,
            error_code="INVALID_WEBHOOK_PAYLOAD",
        ) from exc

    if not isinstance(body, dict) or not body.get("event"):
        raise APIException(
            message="Missing event type in webhook payload.",
            status_code=400,
            error_code="INVALID_WEBHOOK_PAYLOAD",
        )

    event_type = str(body.get("event"))
    now = utcnow()

    created_at_ts = body.get("created_at")
    if isinstance(created_at_ts, (int, float)):
        if created_at_ts > now.timestamp() + settings.RAZORPAY_WEBHOOK_TOLERANCE_SECONDS:
            raise APIException(
                message="Webhook timestamp outside permitted clock skew tolerance.",
                status_code=400,
                error_code="WEBHOOK_TIMESTAMP_INVALID",
            )

    dedupe_key = (
        f"rzp_evt:{event_id.strip()}"
        if event_id and event_id.strip()
        else f"rzp_sha256:{hashlib.sha256(raw_body).hexdigest()}"
    )

    existing_evt = db.execute(
        select(PaymentWebhookEvent).where(PaymentWebhookEvent.event_dedupe_key == dedupe_key)
    ).scalar_one_or_none()
    if existing_evt is not None:
        return WebhookAckOut(status="duplicate_ignored", event_type=event_type)

    payload_obj = body.get("payload") or {}
    payment_entity = (
        payload_obj.get("payment", {}).get("entity", {})
        if isinstance(payload_obj.get("payment"), dict)
        else {}
    )
    order_entity = (
        payload_obj.get("order", {}).get("entity", {})
        if isinstance(payload_obj.get("order"), dict)
        else {}
    )

    provider_order_id = payment_entity.get("order_id") or order_entity.get("id") or None
    provider_payment_id = payment_entity.get("id") or None

    sanitized_summary = json.dumps(
        {
            "event": event_type,
            "order_id": provider_order_id,
            "payment_id": provider_payment_id,
            "status": payment_entity.get("status") or order_entity.get("status"),
            "amount": payment_entity.get("amount") or order_entity.get("amount"),
            "currency": payment_entity.get("currency") or order_entity.get("currency"),
        }
    )

    webhook_record = PaymentWebhookEvent(
        provider=settings.PAYMENT_PROVIDER,
        event_dedupe_key=dedupe_key,
        provider_event_id=event_id.strip() if event_id and event_id.strip() else None,
        event_type=event_type[:64],
        provider_order_id=str(provider_order_id)[:128] if provider_order_id else None,
        provider_payment_id=str(provider_payment_id)[:128] if provider_payment_id else None,
        signature_valid=True,
        processing_status="PROCESSED",
        payload_summary=sanitized_summary,
        received_at=now,
        processed_at=now,
    )
    db.add(webhook_record)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        return WebhookAckOut(status="duplicate_ignored", event_type=event_type)

    if event_type not in _WEBHOOK_SUPPORTED_EVENTS:
        webhook_record.processing_status = "IGNORED"
        webhook_record.processing_notes = "Event type not subscribed for state transitions."
        db.commit()
        return WebhookAckOut(status="ignored", event_type=event_type)

    if not provider_order_id:
        webhook_record.processing_status = "IGNORED"
        webhook_record.processing_notes = "No provider order_id in event entity."
        db.commit()
        return WebhookAckOut(status="ignored", event_type=event_type)

    payment_rec = db.execute(
        select(PaymentRecord)
        .where(PaymentRecord.provider_order_id == str(provider_order_id))
        .with_for_update()
    ).scalar_one_or_none()
    if payment_rec is None:
        webhook_record.processing_status = "IGNORED"
        webhook_record.processing_notes = "No matching local payment record found."
        db.commit()
        return WebhookAckOut(status="ignored", event_type=event_type)

    order = db.execute(
        select(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.listing),
            selectinload(Order.payment_records),
            selectinload(Order.buyer),
        )
        .where(Order.id == payment_rec.order_id)
        .with_for_update()
    ).scalar_one()

    if event_type in ("payment.captured", "order.paid"):
        if order.order_status == "CANCELLED":
            webhook_record.processing_status = "IGNORED"
            webhook_record.processing_notes = "Order already cancelled; not resurrected."
            record_auth_audit_event(
                db,
                event_type="WEBHOOK_CANCELLED_ORDER_CONFLICT",
                outcome="FAILURE",
                user_id=order.buyer_id,
                ip_address=ip_address,
                details={
                    "order_id": order.id,
                    "event_type": event_type,
                    "provider_order_id": str(provider_order_id),
                },
            )
            db.commit()
            return WebhookAckOut(status="ignored_cancelled_order", event_type=event_type)

        entity_amount = (
            payment_entity.get("amount")
            if payment_entity.get("amount") is not None
            else order_entity.get("amount_paid")
        )
        entity_currency = str(
            payment_entity.get("currency") or order_entity.get("currency") or ""
        ).upper()
        if (entity_amount is not None and int(entity_amount) != payment_rec.amount_subunits) or (
            entity_currency and entity_currency != order.currency.upper()
        ):
            webhook_record.processing_status = "FAILED"
            webhook_record.processing_notes = "Amount or currency mismatch against persisted order."
            db.commit()
            return WebhookAckOut(status="amount_mismatch_ignored", event_type=event_type)

        if (
            provider_payment_id
            and payment_rec.payment_status == "CAPTURED"
            and payment_rec.provider_payment_id
            and payment_rec.provider_payment_id != str(provider_payment_id)
        ):
            webhook_record.processing_status = "IGNORED"
            webhook_record.processing_notes = "Order already captured with another payment id."
            db.commit()
            return WebhookAckOut(status="duplicate_conflict_ignored", event_type=event_type)

        payment_rec.user_id = payment_rec.user_id or order.buyer_id
        if provider_payment_id:
            payment_rec.provider_payment_id = str(provider_payment_id)
        payment_rec.status_reason = f"Confirmed by Razorpay webhook ({event_type})."
        order_service.fulfill_paid_order(
            db,
            order=order,
            payment_record=payment_rec,
            source=f"webhook:{event_type}",
            ip_address=ip_address,
        )
        webhook_record.processing_notes = "Order captured and fulfilled."
        db.commit()
        invalidate_marketplace_cache()
        return WebhookAckOut(status="processed", event_type=event_type)

    if event_type == "payment.failed":
        if order.order_status in ("PAID", "PROCESSING", "COMPLETED", "CANCELLED"):
            webhook_record.processing_status = "IGNORED"
            webhook_record.processing_notes = (
                f"Order already in terminal/paid state '{order.order_status}'."
            )
            db.commit()
            return WebhookAckOut(status="ignored", event_type=event_type)

        if provider_payment_id:
            payment_rec.provider_payment_id = str(provider_payment_id)
        payment_rec.payment_status = "FAILED"
        payment_rec.failure_code = str(payment_entity.get("error_code") or "")[:64] or None
        payment_rec.failure_description = str(
            payment_entity.get("error_description") or "Payment failed."
        )[:255]
        payment_rec.status_reason = payment_rec.failure_description
        payment_rec.updated_at = now
        order.order_status = "PAYMENT_FAILED"
        order.updated_at = now
        webhook_record.processing_notes = "Recorded payment.failed state."
        db.commit()
        return WebhookAckOut(status="processed", event_type=event_type)

    if event_type in ("refund.processed", "payment.refunded"):
        if order.order_status in ("PAID", "COMPLETED"):
            payment_rec.payment_status = "REFUNDED"
            payment_rec.status_reason = f"Refund confirmed by webhook ({event_type})."
            payment_rec.updated_at = now
            order.order_status = "REFUNDED"
            order.updated_at = now
            webhook_record.processing_notes = "Recorded refund state."
        else:
            webhook_record.processing_status = "IGNORED"
            webhook_record.processing_notes = "Order not in paid state for refund."
        db.commit()
        return WebhookAckOut(status="processed", event_type=event_type)

    db.commit()
    return WebhookAckOut(status="ignored", event_type=event_type)
