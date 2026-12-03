from datetime import timedelta
from decimal import Decimal
from typing import Optional
from uuid import uuid4

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.cache import invalidate_marketplace_cache
from app.core.config import settings
from app.core.exceptions import APIException
from app.models.commerce import Cart, CartItem, Order, OrderItem, PaymentRecord
from app.models.marketplace import (
    CouponInventoryItem,
    CouponListing,
    PromoEntitlement,
    UserNotification,
)
from app.models.user import User
from app.schemas.commerce import OrderItemOut, OrderOut, PaymentRecordOut
from app.services.audit_service import record_auth_audit_event
from app.utils.datetime_utils import ensure_utc, utcnow


def serialize_order(order: Order) -> OrderOut:
    sorted_payments = sorted(
        order.payment_records,
        key=lambda rec: (ensure_utc(rec.created_at), rec.id),
        reverse=True,
    )
    has_verified_capture = any(
        rec.payment_status == "CAPTURED" and rec.verified_at is not None for rec in sorted_payments
    )
    celebration_eligible = bool(
        order.order_status == "COMPLETED"
        and has_verified_capture
        and order.celebration_seen_at is None
        and order.celebration_completed_at is None
    )
    return OrderOut(
        id=order.id,
        order_number=order.order_number,
        order_status=order.order_status,
        currency=order.currency,
        subtotal_amount=order.subtotal_amount,
        platform_fee_amount=order.platform_fee_amount,
        total_amount=order.total_amount,
        notes=order.notes,
        reservation_expires_at=order.reservation_expires_at,
        paid_at=order.paid_at,
        celebration_seen_at=order.celebration_seen_at,
        celebration_completed_at=order.celebration_completed_at,
        celebration_eligible=celebration_eligible,
        created_at=order.created_at,
        items=[
            OrderItemOut(
                id=item.id,
                listing_id=item.listing_id,
                listing_title_snapshot=item.listing_title_snapshot,
                brand_name_snapshot=item.brand_name_snapshot,
                quantity=item.quantity,
                unit_price=item.unit_price,
                line_total=item.line_total,
                listing_slug=item.listing.slug if item.listing else None,
            )
            for item in order.items
        ],
        payment_records=[PaymentRecordOut.model_validate(p) for p in sorted_payments],
    )


def load_order(db: Session, order_id: int) -> Order:
    return db.execute(
        select(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.listing),
            selectinload(Order.payment_records),
        )
        .where(Order.id == order_id)
    ).scalar_one()


def load_order_or_none(db: Session, order_id: int) -> Optional[Order]:
    return db.execute(
        select(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.listing),
            selectinload(Order.payment_records),
        )
        .where(Order.id == order_id)
    ).scalar_one_or_none()


def _release_order_inventory(db: Session, order: Order, now) -> None:
    for item in order.items:
        reserved_units = (
            db.execute(
                select(CouponInventoryItem)
                .where(
                    CouponInventoryItem.order_item_id == item.id,
                    CouponInventoryItem.inventory_status == "RESERVED",
                )
                .with_for_update()
            )
            .scalars()
            .all()
        )
        for unit in reserved_units:
            unit.inventory_status = "AVAILABLE"
            unit.order_item_id = None
            unit.reserved_until = None
            unit.updated_at = now

        if item.listing and item.listing.listing_status == "SOLD_OUT":
            if ensure_utc(item.listing.expires_at) > now:
                item.listing.listing_status = "ACTIVE"
                item.listing.updated_at = now


def release_expired_reservations(db: Session) -> int:
    now = utcnow()
    expired_orders = (
        db.execute(
            select(Order)
            .options(
                selectinload(Order.items).selectinload(OrderItem.listing),
                selectinload(Order.payment_records),
            )
            .where(
                Order.order_status.in_(["PENDING_PAYMENT", "PAYMENT_FAILED"]),
                Order.reservation_expires_at.is_not(None),
                Order.reservation_expires_at <= now,
            )
            .with_for_update(skip_locked=True)
        )
        .scalars()
        .all()
    )

    released_count = 0
    for order in expired_orders:
        if any(p.payment_status == "CAPTURED" for p in order.payment_records):
            continue
        _release_order_inventory(db, order, now)
        order.order_status = "CANCELLED"
        order.updated_at = now
        for p_rec in order.payment_records:
            if p_rec.payment_status not in ("CAPTURED", "REFUNDED", "PARTIALLY_REFUNDED"):
                p_rec.payment_status = "CANCELLED"
                p_rec.status_reason = "Reservation window expired before payment completion."
                p_rec.updated_at = now
        released_count += 1

    if released_count > 0:
        db.commit()
        invalidate_marketplace_cache()
    return released_count


def reserve_cart_for_checkout(
    db: Session,
    *,
    user: User,
    idempotency_key: str,
    notes: Optional[str],
    reservation_minutes: int,
    currency: str,
) -> tuple[Order, str]:
    cart = db.execute(
        select(Cart)
        .options(
            selectinload(Cart.items)
            .selectinload(CartItem.listing)
            .selectinload(CouponListing.brand)
        )
        .where(Cart.user_id == user.id, Cart.cart_scope == "USER", Cart.status == "ACTIVE")
        .with_for_update()
    ).scalar_one_or_none()

    if cart is None or not cart.items:
        raise APIException(
            message="Your cart is empty. Add coupons before checking out.",
            status_code=400,
            error_code="EMPTY_CART",
        )

    now = utcnow()
    reserve_until = now + timedelta(minutes=reservation_minutes)
    subtotal = Decimal("0.00")
    order_number = f"CM-{now.strftime('%Y%m%d')}-{uuid4().hex[:6].upper()}"

    order = Order(
        order_number=order_number,
        buyer_id=user.id,
        order_status="PENDING_PAYMENT",
        currency=currency,
        subtotal_amount=Decimal("0.00"),
        platform_fee_amount=Decimal("0.00"),
        total_amount=Decimal("0.00"),
        idempotency_key=idempotency_key,
        notes=notes.strip() if notes else None,
        reservation_expires_at=reserve_until,
        created_at=now,
        updated_at=now,
    )
    db.add(order)
    db.flush()

    item_summaries: list[str] = []
    order_modes: set[str] = set()
    for c_item in cart.items:
        listing = db.execute(
            select(CouponListing)
            .options(selectinload(CouponListing.brand))
            .where(CouponListing.id == c_item.listing_id)
            .with_for_update()
        ).scalar_one_or_none()
        if listing is None:
            raise APIException(
                message="One or more items in your cart no longer exist.",
                status_code=400,
                error_code="LISTING_NOT_FOUND",
            )
        if listing.seller_id == user.id:
            raise APIException(
                message=f"You cannot purchase your own listing ('{listing.title}').",
                status_code=400,
                error_code="SELF_PURCHASE_FORBIDDEN",
            )
        if listing.currency.upper() != currency.upper():
            raise APIException(
                message=(
                    f"Listing '{listing.title}' currency '{listing.currency}' does not match "
                    f"checkout currency '{currency}'."
                ),
                status_code=400,
                error_code="INVALID_CURRENCY",
            )
        is_internal_listing = bool(listing.is_sample_showcase)
        target_inventory_mode = "INTERNAL_ENTITLEMENT" if is_internal_listing else "REAL"
        if is_internal_listing and not settings.is_promo_entitlements_enabled():
            raise APIException(
                message=f"'{listing.title}' is currently unavailable for purchase.",
                status_code=403,
                error_code="PROMO_ENTITLEMENTS_DISABLED",
            )
        order_modes.add(target_inventory_mode)
        if len(order_modes) > 1:
            raise APIException(
                message=(
                    "Merchant voucher codes and CouponMart promotional entitlements must be "
                    "checked out in separate orders."
                ),
                status_code=400,
                error_code="CART_MIXED_FULFILLMENT_NOT_SUPPORTED",
            )
        if (
            listing.listing_status != "ACTIVE"
            or ensure_utc(listing.expires_at) <= now
            or (listing.starts_at is not None and ensure_utc(listing.starts_at) > now)
        ):
            raise APIException(
                message=f"'{listing.title}' is no longer active or has expired.",
                status_code=409,
                error_code="LISTING_UNAVAILABLE",
            )

        available_units = (
            db.execute(
                select(CouponInventoryItem)
                .where(
                    CouponInventoryItem.listing_id == listing.id,
                    CouponInventoryItem.inventory_mode == target_inventory_mode,
                    CouponInventoryItem.inventory_status == "AVAILABLE",
                    or_(
                        CouponInventoryItem.expires_at.is_(None),
                        CouponInventoryItem.expires_at > now,
                    ),
                )
                .order_by(CouponInventoryItem.id.asc())
                .limit(c_item.quantity)
                .with_for_update()
            )
            .scalars()
            .all()
        )

        if len(available_units) < c_item.quantity:
            raise APIException(
                message=(
                    f"Insufficient stock for '{listing.title}': requested {c_item.quantity}, "
                    f"available {len(available_units)}."
                ),
                status_code=409,
                error_code="INSUFFICIENT_INVENTORY",
            )

        unit_price = listing.selling_price
        line_total = unit_price * c_item.quantity
        subtotal += line_total

        order_item = OrderItem(
            order_id=order.id,
            listing_id=listing.id,
            seller_id=listing.seller_id,
            listing_title_snapshot=listing.title,
            brand_name_snapshot=listing.brand.name if listing.brand else "Brand",
            quantity=c_item.quantity,
            unit_price=unit_price,
            line_total=line_total,
            created_at=now,
        )
        db.add(order_item)
        db.flush()

        item_summaries.append(f"{c_item.quantity}x {order_item.brand_name_snapshot}")

        for unit in available_units:
            unit.inventory_status = "RESERVED"
            unit.order_item_id = order_item.id
            unit.reserved_until = reserve_until
            unit.updated_at = now

        remaining_available = db.execute(
            select(func.count(CouponInventoryItem.id)).where(
                CouponInventoryItem.listing_id == listing.id,
                CouponInventoryItem.inventory_mode == target_inventory_mode,
                CouponInventoryItem.inventory_status == "AVAILABLE",
                or_(
                    CouponInventoryItem.expires_at.is_(None),
                    CouponInventoryItem.expires_at > now,
                ),
            )
        ).scalar_one()
        if int(remaining_available or 0) <= 0:
            listing.listing_status = "SOLD_OUT"
            listing.updated_at = now

    order.order_mode = next(iter(order_modes)) if order_modes else "REAL"

    order.subtotal_amount = subtotal
    order.platform_fee_amount = Decimal("0.00")
    order.total_amount = subtotal

    cart.status = "CONVERTED"
    cart.updated_at = now
    for c_item in list(cart.items):
        db.delete(c_item)

    db.flush()
    description = f"CouponMart Order {order.order_number} ({', '.join(item_summaries[:3])})"[:255]
    return order, description


def fulfill_paid_order(
    db: Session,
    *,
    order: Order,
    payment_record: PaymentRecord,
    source: str,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> Order:
    if order.order_status == "CANCELLED":
        raise APIException(
            message="Cancelled order cannot be fulfilled.",
            status_code=409,
            error_code="ORDER_ALREADY_CANCELLED",
        )
    if order.order_status in ("REFUNDED", "DISPUTED"):
        raise APIException(
            message=f"Order with status '{order.order_status}' cannot be fulfilled.",
            status_code=409,
            error_code="ORDER_INVALID_STATE",
        )

    # Idempotency guard: if order is already fulfilled and sold, return cleanly.
    if order.order_status == "COMPLETED" and payment_record.payment_status == "CAPTURED":
        return load_order(db, order.id)

    now = utcnow()
    order_item_ids = [item.id for item in order.items]
    expected_units = sum(item.quantity for item in order.items)
    if order_item_ids:
        order_units = (
            db.execute(
                select(CouponInventoryItem)
                .where(
                    CouponInventoryItem.order_item_id.in_(order_item_ids),
                    CouponInventoryItem.inventory_status.in_(["RESERVED", "SOLD"]),
                )
                .order_by(CouponInventoryItem.id.asc())
                .with_for_update()
            )
            .scalars()
            .all()
        )
        if len(order_units) < expected_units:
            raise APIException(
                message=(
                    "Assigned coupon inventory is incomplete; payment fulfillment cannot complete."
                ),
                status_code=409,
                error_code="INVENTORY_FULFILLMENT_MISMATCH",
            )
        for unit in order_units:
            if unit.inventory_status == "RESERVED":
                unit.inventory_status = "SOLD"
                unit.reserved_until = None
                unit.sold_at = unit.sold_at or now
                unit.updated_at = now

        internal_units = [u for u in order_units if u.inventory_mode == "INTERNAL_ENTITLEMENT"]
        if internal_units:
            listing_ids = list({u.listing_id for u in internal_units})
            listings_by_id = {
                row.id: row
                for row in db.execute(
                    select(CouponListing).where(CouponListing.id.in_(listing_ids))
                )
                .scalars()
                .all()
            }
            items_by_id = {item.id: item for item in order.items}
            existing_ent_unit_ids = set(
                db.execute(
                    select(PromoEntitlement.inventory_item_id).where(
                        PromoEntitlement.inventory_item_id.in_([u.id for u in internal_units])
                    )
                )
                .scalars()
                .all()
            )
            for unit in internal_units:
                if unit.id in existing_ent_unit_ids:
                    continue
                lst = listings_by_id.get(unit.listing_id)
                order_item = items_by_id.get(unit.order_item_id)
                if lst is None or order_item is None:
                    continue
                db.add(
                    PromoEntitlement(
                        entitlement_code_ciphertext=unit.code_ciphertext,
                        entitlement_code_hash=unit.code_hash,
                        code_hint=unit.code_hint,
                        listing_id=lst.id,
                        order_id=order.id,
                        order_item_id=order_item.id,
                        inventory_item_id=unit.id,
                        buyer_id=order.buyer_id,
                        brand_id=lst.brand_id,
                        category_id=lst.category_id,
                        title_snapshot=order_item.listing_title_snapshot[:160],
                        benefit_summary=lst.short_description[:255],
                        min_purchase_amount=lst.min_purchase_amount,
                        entitlement_status="ISSUED",
                        expires_at=ensure_utc(unit.expires_at or lst.expires_at),
                        issued_at=now,
                    )
                )

    payment_record.user_id = payment_record.user_id or order.buyer_id
    payment_record.payment_status = "CAPTURED"
    payment_record.verified_at = payment_record.verified_at or now
    payment_record.captured_at = payment_record.captured_at or now
    payment_record.updated_at = now

    already_paid = order.order_status in ("PAID", "COMPLETED")
    order.order_status = "COMPLETED"
    order.paid_at = order.paid_at or now
    order.updated_at = now

    if not already_paid:
        db.add(
            UserNotification(
                user_id=order.buyer_id,
                notification_type="ORDER_CONFIRMED",
                title=f"Order {order.order_number} confirmed",
                body=(
                    "Your payment was verified. Visit My Coupons to view your "
                    "purchased coupon credentials."
                ),
                link_url="/dashboard/coupons",
            )
        )
        notified_sellers: set[int] = set()
        for item in order.items:
            if item.seller_id not in notified_sellers:
                notified_sellers.add(item.seller_id)
                db.add(
                    UserNotification(
                        user_id=item.seller_id,
                        notification_type="SELLER_ORDER_PAID",
                        title=f"Sale confirmed for {order.order_number}",
                        body=(
                            f"Buyer payment was captured for {item.brand_name_snapshot} — "
                            f"{item.listing_title_snapshot}."
                        ),
                        link_url="/dashboard/seller",
                    )
                )
        record_auth_audit_event(
            db,
            event_type="PAYMENT_CAPTURED",
            outcome="SUCCESS",
            user_id=order.buyer_id,
            email=order.buyer.email if order.buyer else None,
            ip_address=ip_address,
            user_agent=user_agent,
            details={
                "order_id": order.id,
                "order_number": order.order_number,
                "provider_order_id": payment_record.provider_order_id,
                "provider_payment_id": payment_record.provider_payment_id,
                "amount_subunits": payment_record.amount_subunits,
                "source": source,
            },
        )

    db.flush()
    return load_order(db, order.id)


def _release_buyer_expired_if_needed(db: Session, rows: list[Order]) -> bool:
    now = utcnow()
    has_expired = any(
        o.order_status in ("PENDING_PAYMENT", "PAYMENT_FAILED")
        and o.reservation_expires_at is not None
        and ensure_utc(o.reservation_expires_at) <= now
        for o in rows
    )
    if not has_expired:
        return False
    return release_expired_reservations(db) > 0


def list_buyer_orders(db: Session, user: User) -> list[OrderOut]:
    def _load() -> list[Order]:
        return (
            db.execute(
                select(Order)
                .options(
                    selectinload(Order.items).selectinload(OrderItem.listing),
                    selectinload(Order.payment_records),
                )
                .where(Order.buyer_id == user.id)
                .order_by(Order.created_at.desc(), Order.id.desc())
            )
            .scalars()
            .all()
        )

    rows = _load()
    if _release_buyer_expired_if_needed(db, rows):
        rows = _load()
    return [serialize_order(o) for o in rows]


def get_buyer_order(
    db: Session,
    user: User,
    order_id: int,
    *,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> OrderOut:
    order = load_order_or_none(db, order_id)
    if order is not None and _release_buyer_expired_if_needed(db, [order]):
        order = load_order_or_none(db, order_id)
    if order is None:
        raise APIException(
            message="Order not found.",
            status_code=404,
            error_code="ORDER_NOT_FOUND",
        )
    if order.buyer_id != user.id:
        record_auth_audit_event(
            db,
            event_type="AUTHORIZATION_DENIED",
            outcome="DENIED",
            user_id=user.id,
            email=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"order_id": order_id, "reason": "order_ownership_violation"},
            commit=True,
        )
        raise APIException(
            message="You do not have permission to view this order.",
            status_code=403,
            error_code="FORBIDDEN",
        )
    return serialize_order(order)


def acknowledge_order_celebration(
    db: Session,
    user: User,
    order_id: int,
    *,
    phase: str = "started",
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> OrderOut:
    order = db.execute(
        select(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.listing),
            selectinload(Order.payment_records),
        )
        .where(Order.id == order_id)
        .with_for_update()
    ).scalar_one_or_none()
    if order is None:
        raise APIException(
            message="Order not found.",
            status_code=404,
            error_code="ORDER_NOT_FOUND",
        )
    if order.buyer_id != user.id:
        record_auth_audit_event(
            db,
            event_type="AUTHORIZATION_DENIED",
            outcome="DENIED",
            user_id=user.id,
            email=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"order_id": order_id, "reason": "celebration_ownership_violation"},
            commit=True,
        )
        raise APIException(
            message="You do not have permission to access this order.",
            status_code=403,
            error_code="FORBIDDEN",
        )

    has_captured_payment = any(
        p.payment_status == "CAPTURED" and p.verified_at is not None for p in order.payment_records
    )
    if order.order_status != "COMPLETED" or not has_captured_payment:
        raise APIException(
            message="Payment celebration is available only for verified completed orders.",
            status_code=409,
            error_code="ORDER_NOT_COMPLETED",
        )

    now = utcnow()
    changed = False
    if order.celebration_seen_at is None:
        order.celebration_seen_at = now
        changed = True
    if phase == "completed" and order.celebration_completed_at is None:
        order.celebration_completed_at = now
        changed = True
    if changed:
        order.updated_at = now
        db.commit()
    else:
        db.rollback()

    return serialize_order(load_order(db, order.id))


def cancel_buyer_order(
    db: Session,
    *,
    user: User,
    order_id: int,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> OrderOut:
    release_expired_reservations(db)
    order = db.execute(
        select(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.listing),
            selectinload(Order.payment_records),
        )
        .where(Order.id == order_id)
        .with_for_update()
    ).scalar_one_or_none()
    if order is None:
        raise APIException(
            message="Order not found.", status_code=404, error_code="ORDER_NOT_FOUND"
        )
    if order.buyer_id != user.id:
        raise APIException(
            message="You do not have permission to manage this order.",
            status_code=403,
            error_code="FORBIDDEN",
        )
    if order.order_status not in ("PENDING_PAYMENT", "PAYMENT_FAILED"):
        raise APIException(
            message=f"Orders with status '{order.order_status}' cannot be cancelled.",
            status_code=400,
            error_code="ORDER_CANNOT_CANCEL",
        )

    now = utcnow()
    _release_order_inventory(db, order, now)
    order.order_status = "CANCELLED"
    order.updated_at = now
    for p_rec in order.payment_records:
        if p_rec.payment_status not in ("CAPTURED", "REFUNDED", "PARTIALLY_REFUNDED"):
            p_rec.payment_status = "CANCELLED"
            p_rec.status_reason = "Cancelled by buyer prior to payment capture."
            p_rec.updated_at = now

    record_auth_audit_event(
        db,
        event_type="ORDER_CANCELLED",
        outcome="SUCCESS",
        user_id=user.id,
        email=user.email,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"order_id": order.id, "order_number": order.order_number},
    )
    db.commit()
    invalidate_marketplace_cache()
    return serialize_order(load_order(db, order.id))
