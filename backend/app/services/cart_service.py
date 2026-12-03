from datetime import timedelta
from decimal import Decimal
from typing import Optional
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.core.exceptions import APIException
from app.core.security import generate_guest_cart_token, hash_guest_cart_token
from app.models.commerce import Cart, CartItem
from app.models.marketplace import CouponListing
from app.models.user import User
from app.schemas.commerce import CartItemOut, CartMergeResponse, CartOut
from app.schemas.marketplace import BrandSummaryOut, CategorySummaryOut
from app.services.marketplace_service import get_available_counts
from app.utils.datetime_utils import ensure_utc, utcnow

_CART_LOAD_OPTIONS = (
    selectinload(Cart.items).joinedload(CartItem.listing).joinedload(CouponListing.brand),
    selectinload(Cart.items).joinedload(CartItem.listing).joinedload(CouponListing.category),
    selectinload(Cart.items).joinedload(CartItem.listing).joinedload(CouponListing.seller_profile),
)


def _load_cart_with_items(db: Session, cart_id: str) -> Optional[Cart]:
    return db.execute(
        select(Cart).options(*_CART_LOAD_OPTIONS).where(Cart.id == cart_id)
    ).scalar_one_or_none()


def _find_active_user_cart(db: Session, user: User) -> Optional[Cart]:
    return db.execute(
        select(Cart)
        .options(*_CART_LOAD_OPTIONS)
        .where(
            Cart.user_id == user.id,
            Cart.cart_scope == "USER",
            Cart.status == "ACTIVE",
        )
        .order_by(Cart.updated_at.desc())
        .limit(1)
    ).scalar_one_or_none()


def _find_active_guest_cart(db: Session, raw_guest_token: Optional[str]) -> Optional[Cart]:
    if not raw_guest_token:
        return None
    token_hash = hash_guest_cart_token(raw_guest_token)
    cart = db.execute(
        select(Cart)
        .options(*_CART_LOAD_OPTIONS)
        .where(
            Cart.guest_token_hash == token_hash,
            Cart.cart_scope == "GUEST",
            Cart.status == "ACTIVE",
        )
    ).scalar_one_or_none()
    if cart is None:
        return None
    if cart.expires_at and ensure_utc(cart.expires_at) <= utcnow():
        cart.status = "ABANDONED"
        db.commit()
        return None
    return cart


def serialize_cart(
    db: Session,
    cart: Optional[Cart],
    *,
    cart_scope: str,
    notices: Optional[list[str]] = None,
) -> CartOut:
    collected_notices = list(notices or [])
    if cart is None or not cart.items:
        return CartOut(
            id=cart.id if cart else None,
            cart_scope=cart_scope,
            item_count=0,
            total_quantity=0,
            subtotal_amount=Decimal("0.00"),
            items=[],
            notices=collected_notices,
        )

    listing_ids = [item.listing_id for item in cart.items]
    counts = get_available_counts(db, listing_ids)
    now = utcnow()
    entitlements_enabled = settings.is_promo_entitlements_enabled()
    out_items: list[CartItemOut] = []
    subtotal = Decimal("0.00")
    total_qty = 0

    for item in cart.items:
        listing = item.listing
        if listing is None:
            continue
        is_internal = bool(listing.is_sample_showcase)
        avail = counts.get(listing.id, 0)
        is_expired = ensure_utc(listing.expires_at) <= now
        is_not_started = bool(listing.starts_at and ensure_utc(listing.starts_at) > now)
        is_active = (
            listing.listing_status == "ACTIVE"
            and not is_expired
            and not is_not_started
            and (not is_internal or entitlements_enabled)
        )

        if not is_active or avail <= 0:
            status_label = "UNAVAILABLE"
            collected_notices.append(
                f"'{listing.title}' is currently unavailable and cannot be checked out."
            )
        elif item.quantity > avail:
            status_label = "LOW_STOCK"
            collected_notices.append(
                f"Only {avail} unit(s) remain for '{listing.title}'. "
                "Update quantity before checkout."
            )
        else:
            status_label = "AVAILABLE"

        live_price = listing.selling_price
        price_changed = live_price != item.unit_price_snapshot
        if price_changed:
            collected_notices.append(
                f"Price for '{listing.title}' updated to ₹{live_price} "
                f"from ₹{item.unit_price_snapshot}."
            )

        line_total = live_price * item.quantity
        if status_label != "UNAVAILABLE":
            subtotal += line_total
            total_qty += item.quantity

        out_items.append(
            CartItemOut(
                id=item.id,
                listing_id=listing.id,
                listing_slug=listing.slug,
                title=listing.title,
                coupon_type=listing.coupon_type,
                face_value=listing.face_value,
                unit_price=live_price,
                line_total=line_total,
                currency=listing.currency,
                quantity=item.quantity,
                available_quantity=avail,
                availability_status=status_label,
                price_changed=price_changed,
                brand=BrandSummaryOut.model_validate(listing.brand),
                category=CategorySummaryOut.model_validate(listing.category),
                seller_display_name=(
                    listing.seller_profile.display_name
                    if listing.seller_profile
                    else "Verified Seller"
                ),
                expires_at=listing.expires_at,
            )
        )

    return CartOut(
        id=cart.id,
        cart_scope=cart.cart_scope,
        item_count=len(out_items),
        total_quantity=total_qty,
        subtotal_amount=subtotal,
        currency="INR",
        items=out_items,
        notices=list(dict.fromkeys(collected_notices)),
    )


def get_current_cart(
    db: Session,
    *,
    user: Optional[User],
    raw_guest_token: Optional[str],
) -> CartOut:
    if user is not None:
        cart = _find_active_user_cart(db, user)
        return serialize_cart(db, cart, cart_scope="USER")

    cart = _find_active_guest_cart(db, raw_guest_token)
    return serialize_cart(db, cart, cart_scope="GUEST")


def _get_or_create_active_cart(
    db: Session,
    *,
    user: Optional[User],
    raw_guest_token: Optional[str],
) -> tuple[Cart, Optional[str]]:
    now = utcnow()
    if user is not None:
        cart = _find_active_user_cart(db, user)
        if cart is None:
            cart = Cart(
                id=str(uuid4()),
                cart_scope="USER",
                user_id=user.id,
                status="ACTIVE",
                created_at=now,
                updated_at=now,
            )
            db.add(cart)
            db.flush()
        return cart, None

    cart = _find_active_guest_cart(db, raw_guest_token)
    new_token: Optional[str] = None
    if cart is None:
        new_token = generate_guest_cart_token()
        cart = Cart(
            id=str(uuid4()),
            cart_scope="GUEST",
            guest_token_hash=hash_guest_cart_token(new_token),
            status="ACTIVE",
            expires_at=now + timedelta(days=settings.GUEST_CART_EXPIRE_DAYS),
            created_at=now,
            updated_at=now,
        )
        db.add(cart)
        db.flush()
    return cart, new_token


def add_item_to_cart(
    db: Session,
    *,
    user: Optional[User],
    raw_guest_token: Optional[str],
    listing_id: int,
    quantity: int,
) -> tuple[CartOut, Optional[str]]:
    listing = db.execute(
        select(CouponListing).where(CouponListing.id == listing_id)
    ).scalar_one_or_none()
    if listing is None:
        raise APIException(
            message="Coupon listing not found.", status_code=404, error_code="LISTING_NOT_FOUND"
        )
    is_internal = bool(listing.is_sample_showcase)
    if is_internal and not settings.is_promo_entitlements_enabled():
        raise APIException(
            message="This listing is currently unavailable for purchase.",
            status_code=403 if settings.ENVIRONMENT == "production" else 400,
            error_code="PROMO_ENTITLEMENTS_DISABLED",
        )
    if user is not None and listing.seller_id == user.id:
        raise APIException(
            message="You cannot add your own coupon listing to your cart.",
            status_code=400,
            error_code="SELF_PURCHASE_FORBIDDEN",
        )
    now = utcnow()
    if (
        listing.listing_status != "ACTIVE"
        or ensure_utc(listing.expires_at) <= now
        or (listing.starts_at is not None and ensure_utc(listing.starts_at) > now)
    ):
        raise APIException(
            message="This coupon listing is no longer available for purchase.",
            status_code=400,
            error_code="LISTING_UNAVAILABLE",
        )

    available = get_available_counts(db, [listing.id]).get(listing.id, 0)
    if available <= 0:
        raise APIException(
            message="This coupon listing is currently out of stock.",
            status_code=409,
            error_code="OUT_OF_STOCK",
        )

    cart, new_guest_token = _get_or_create_active_cart(
        db, user=user, raw_guest_token=raw_guest_token
    )
    existing_cart_rows = (
        db.execute(
            select(CartItem)
            .options(selectinload(CartItem.listing))
            .where(CartItem.cart_id == cart.id)
        )
        .scalars()
        .all()
    )
    if any(
        row.listing is not None and bool(row.listing.is_sample_showcase) != is_internal
        for row in existing_cart_rows
    ):
        raise APIException(
            message=(
                "Merchant voucher codes and CouponMart promotional entitlements must be "
                "checked out in separate orders. Complete or clear your existing cart first."
            ),
            status_code=400,
            error_code="CART_MIXED_FULFILLMENT_NOT_SUPPORTED",
        )
    existing_item = next(
        (row for row in existing_cart_rows if row.listing_id == listing.id),
        None,
    )

    max_allowed = min(available, settings.CART_MAX_QUANTITY_PER_ITEM)
    if existing_item is not None:
        next_qty = existing_item.quantity + quantity
        if next_qty > max_allowed:
            raise APIException(
                message=f"Only {max_allowed} unit(s) can be held for this listing in your cart.",
                status_code=400,
                error_code="INSUFFICIENT_INVENTORY",
            )
        existing_item.quantity = next_qty
        existing_item.unit_price_snapshot = listing.selling_price
        existing_item.updated_at = utcnow()
    else:
        if quantity > max_allowed:
            raise APIException(
                message=f"Only {max_allowed} unit(s) available for this listing.",
                status_code=400,
                error_code="INSUFFICIENT_INVENTORY",
            )
        db.add(
            CartItem(
                cart_id=cart.id,
                listing_id=listing.id,
                quantity=quantity,
                unit_price_snapshot=listing.selling_price,
            )
        )

    cart.updated_at = utcnow()
    db.commit()
    reloaded = _load_cart_with_items(db, cart.id)
    return serialize_cart(db, reloaded, cart_scope=cart.cart_scope), new_guest_token


def update_cart_item(
    db: Session,
    *,
    user: Optional[User],
    raw_guest_token: Optional[str],
    item_id: int,
    quantity: int,
) -> CartOut:
    cart = (
        _find_active_user_cart(db, user)
        if user is not None
        else _find_active_guest_cart(db, raw_guest_token)
    )
    if cart is None:
        raise APIException(
            message="Shopping cart not found.", status_code=404, error_code="CART_NOT_FOUND"
        )

    item = db.execute(
        select(CartItem)
        .options(selectinload(CartItem.listing))
        .where(CartItem.id == item_id, CartItem.cart_id == cart.id)
    ).scalar_one_or_none()
    if item is None:
        raise APIException(
            message="Cart item not found.", status_code=404, error_code="CART_ITEM_NOT_FOUND"
        )
    if (
        item.listing
        and item.listing.is_sample_showcase
        and not settings.is_promo_entitlements_enabled()
    ):
        raise APIException(
            message="This listing is currently unavailable for purchase.",
            status_code=403 if settings.ENVIRONMENT == "production" else 400,
            error_code="PROMO_ENTITLEMENTS_DISABLED",
        )

    available = get_available_counts(db, [item.listing_id]).get(item.listing_id, 0)
    max_allowed = min(available, settings.CART_MAX_QUANTITY_PER_ITEM)
    if available <= 0:
        raise APIException(
            message="This listing is currently out of stock. Remove it to continue.",
            status_code=409,
            error_code="OUT_OF_STOCK",
        )
    if quantity > max_allowed:
        raise APIException(
            message=f"Only {max_allowed} unit(s) available for this listing.",
            status_code=400,
            error_code="INSUFFICIENT_INVENTORY",
        )

    item.quantity = quantity
    if item.listing:
        item.unit_price_snapshot = item.listing.selling_price
    item.updated_at = utcnow()
    cart.updated_at = utcnow()
    db.commit()
    reloaded = _load_cart_with_items(db, cart.id)
    return serialize_cart(db, reloaded, cart_scope=cart.cart_scope)


def remove_cart_item(
    db: Session,
    *,
    user: Optional[User],
    raw_guest_token: Optional[str],
    item_id: int,
) -> CartOut:
    cart = (
        _find_active_user_cart(db, user)
        if user is not None
        else _find_active_guest_cart(db, raw_guest_token)
    )
    if cart is None:
        raise APIException(
            message="Shopping cart not found.", status_code=404, error_code="CART_NOT_FOUND"
        )

    item = db.execute(
        select(CartItem).where(CartItem.id == item_id, CartItem.cart_id == cart.id)
    ).scalar_one_or_none()
    if item is None:
        raise APIException(
            message="Cart item not found.", status_code=404, error_code="CART_ITEM_NOT_FOUND"
        )

    db.delete(item)
    cart.updated_at = utcnow()
    db.commit()
    reloaded = _load_cart_with_items(db, cart.id)
    return serialize_cart(db, reloaded, cart_scope=cart.cart_scope)


def merge_guest_cart_into_user(
    db: Session,
    *,
    user: User,
    raw_guest_token: Optional[str],
) -> CartMergeResponse:
    guest_cart = _find_active_guest_cart(db, raw_guest_token)
    user_cart, _ = _get_or_create_active_cart(db, user=user, raw_guest_token=None)

    warnings: list[str] = []
    merged_count = 0

    if guest_cart is not None and guest_cart.items:
        now = utcnow()
        counts = get_available_counts(db, [i.listing_id for i in guest_cart.items])
        existing_by_listing = {i.listing_id: i for i in user_cart.items}
        entitlements_enabled = settings.is_promo_entitlements_enabled()
        user_modes = {
            bool(ci.listing.is_sample_showcase) for ci in user_cart.items if ci.listing is not None
        }

        for g_item in guest_cart.items:
            listing = g_item.listing
            if listing is None:
                continue
            item_is_internal = bool(listing.is_sample_showcase)
            if item_is_internal and not entitlements_enabled:
                warnings.append(
                    f"Removed '{listing.title}' during merge because promotional entitlement "
                    "checkout is disabled."
                )
                continue
            if user_modes and item_is_internal not in user_modes:
                warnings.append(
                    f"Skipped '{listing.title}' because merchant voucher codes and CouponMart "
                    "promotional entitlements must be checked out in separate orders."
                )
                continue
            if listing.seller_id == user.id:
                warnings.append(
                    f"Removed '{listing.title}' during cart merge because sellers "
                    "cannot buy their own listings."
                )
                continue
            if listing.listing_status != "ACTIVE" or ensure_utc(listing.expires_at) <= now:
                warnings.append(f"'{listing.title}' is no longer active or has expired.")
                continue

            avail = counts.get(listing.id, 0)
            if avail <= 0:
                warnings.append(f"'{listing.title}' is out of stock and could not be transferred.")
                continue

            user_modes.add(item_is_internal)

            max_allowed = min(avail, settings.CART_MAX_QUANTITY_PER_ITEM)
            target_existing = existing_by_listing.get(listing.id)
            if target_existing is not None:
                combined = target_existing.quantity + g_item.quantity
                if combined > max_allowed:
                    target_existing.quantity = max_allowed
                    warnings.append(
                        f"Quantity for '{listing.title}' was adjusted to {max_allowed} "
                        "due to available stock."
                    )
                else:
                    target_existing.quantity = combined
                target_existing.unit_price_snapshot = listing.selling_price
                target_existing.updated_at = now
            else:
                capped_qty = min(g_item.quantity, max_allowed)
                if capped_qty < g_item.quantity:
                    warnings.append(
                        f"Quantity for '{listing.title}' was adjusted to {capped_qty} "
                        "due to available stock."
                    )
                new_item = CartItem(
                    cart_id=user_cart.id,
                    listing_id=listing.id,
                    quantity=capped_qty,
                    unit_price_snapshot=listing.selling_price,
                )
                db.add(new_item)
                existing_by_listing[listing.id] = new_item
            merged_count += 1

        guest_cart.status = "CONVERTED"
        guest_cart.updated_at = now
        user_cart.updated_at = now
        db.commit()
    else:
        db.commit()

    reloaded = _load_cart_with_items(db, user_cart.id)
    serialized = serialize_cart(db, reloaded, cart_scope="USER", notices=warnings)
    return CartMergeResponse(cart=serialized, merged_items_count=merged_count, warnings=warnings)
