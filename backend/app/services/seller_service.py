import csv
import io
import re
from datetime import datetime, time, timezone
from typing import Optional
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.cache import invalidate_marketplace_cache
from app.core.config import settings
from app.core.exceptions import APIException
from app.core.permissions import RoleName
from app.core.security import (
    create_access_token,
    encrypt_coupon_code,
    hash_coupon_code,
    mask_coupon_code_hint,
)
from app.models.catalog import Brand, CatalogProduct, Category
from app.models.commerce import Order, OrderItem
from app.models.marketplace import (
    CouponDefinition,
    CouponInventoryItem,
    CouponListing,
    SellerProfile,
    UserNotification,
)
from app.models.role import UserRole
from app.models.user import User
from app.schemas.seller import (
    SellerActivateRequest,
    SellerActivateResponse,
    SellerConvertListingRequest,
    SellerCreateListingRequest,
    SellerCsvConfirmOut,
    SellerCsvPreviewOut,
    SellerCsvPreviewRowOut,
    SellerDashboardSummaryOut,
    SellerInventoryUnitOut,
    SellerListingOut,
    SellerOrderLineOut,
    SellerProfileOut,
    SellerProfileUpdateRequest,
    SellerUpdateListingRequest,
)
from app.services.audit_service import record_auth_audit_event
from app.services.auth_service import ensure_roles_seeded, serialize_user
from app.utils.datetime_utils import ensure_utc, utcnow

_SLUG_NON_ALNUM = re.compile(r"[^a-z0-9]+")


def _slugify(title: str) -> str:
    base = _SLUG_NON_ALNUM.sub("-", title.lower()).strip("-")[:80] or "coupon"
    return f"{base}-{uuid4().hex[:8]}"


def _get_seller_profile(db: Session, user: User) -> Optional[SellerProfile]:
    return db.execute(
        select(SellerProfile).where(SellerProfile.user_id == user.id)
    ).scalar_one_or_none()


def _require_active_seller_profile(db: Session, user: User) -> SellerProfile:
    if (
        RoleName.SELLER.value not in user.role_names
        and RoleName.SUPER_ADMIN.value not in user.role_names
    ):
        raise APIException(
            message="Seller activation is required before accessing seller features.",
            status_code=403,
            error_code="SELLER_ROLE_REQUIRED",
        )
    profile = _get_seller_profile(db, user)
    if profile is None:
        raise APIException(
            message="Seller profile not found. Complete seller onboarding first.",
            status_code=403,
            error_code="SELLER_PROFILE_REQUIRED",
        )
    if profile.seller_status != "ACTIVE":
        raise APIException(
            message=f"Seller profile is currently {profile.seller_status}.",
            status_code=403,
            error_code="SELLER_NOT_ACTIVE",
        )
    return profile


def get_seller_status(db: Session, user: User) -> Optional[SellerProfileOut]:
    profile = _get_seller_profile(db, user)
    return SellerProfileOut.model_validate(profile) if profile else None


def activate_seller(
    db: Session,
    *,
    user: User,
    payload: SellerActivateRequest,
    access_session_id: str,
    ip_address: Optional[str],
    user_agent: Optional[str],
) -> SellerActivateResponse:
    now = utcnow()
    roles_by_name = ensure_roles_seeded(db)
    seller_role = roles_by_name[RoleName.SELLER.value]
    buyer_role = roles_by_name[RoleName.BUYER.value]

    profile = _get_seller_profile(db, user)
    if profile is None:
        profile = SellerProfile(
            user_id=user.id,
            display_name=payload.display_name,
            bio=payload.bio,
            seller_status="ACTIVE",
            accepted_terms_at=now,
            created_at=now,
            updated_at=now,
        )
        db.add(profile)
    else:
        if profile.seller_status in ("SUSPENDED", "DISABLED"):
            raise APIException(
                message="Your seller account is suspended or disabled.",
                status_code=403,
                error_code="SELLER_ACCOUNT_RESTRICTED",
            )

    current_role_ids = {ur.role_id for ur in user.user_roles}
    if buyer_role.id not in current_role_ids:
        db.add(
            UserRole(
                user_id=user.id,
                role_id=buyer_role.id,
                assigned_by=None,
                assignment_reason="Retained BUYER role during seller activation",
            )
        )
    if seller_role.id not in current_role_ids:
        db.add(
            UserRole(
                user_id=user.id,
                role_id=seller_role.id,
                assigned_by=None,
                assignment_reason="Self-service Become a Seller onboarding",
            )
        )
        db.add(
            UserNotification(
                user_id=user.id,
                notification_type="SELLER_ACTIVATED",
                title="Seller workspace unlocked",
                body=(
                    "You can now create and manage coupon listings while retaining "
                    "full buyer access."
                ),
                link_url="/dashboard/seller",
            )
        )

    record_auth_audit_event(
        db,
        event_type="SELLER_ACTIVATED",
        outcome="SUCCESS",
        user_id=user.id,
        email=user.email,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"display_name": payload.display_name},
    )
    db.commit()
    db.refresh(user)
    db.refresh(profile)

    roles = user.role_names
    access_token, expires_in = create_access_token(user.id, access_session_id, roles)

    return SellerActivateResponse(
        message="Seller profile activated! Redirecting to your Seller Dashboard.",
        seller_profile=SellerProfileOut.model_validate(profile),
        user=serialize_user(user),
        access_token=access_token,
        expires_in=expires_in,
    )


def update_seller_profile(
    db: Session,
    *,
    user: User,
    payload: SellerProfileUpdateRequest,
) -> SellerProfileOut:
    profile = _require_active_seller_profile(db, user)
    if payload.display_name is not None:
        profile.display_name = payload.display_name
    if payload.bio is not None:
        profile.bio = payload.bio.strip() or None
    profile.updated_at = utcnow()
    db.commit()
    db.refresh(profile)
    return SellerProfileOut.model_validate(profile)


def _empty_bucket() -> dict[str, int]:
    return {"AVAILABLE": 0, "RESERVED": 0, "SOLD": 0, "EXPIRED": 0}


def _inventory_counts_by_listing(
    db: Session, listing_ids: list[int]
) -> dict[int, dict[str, dict[str, int]]]:
    """Count AVAILABLE, RESERVED, SOLD, EXPIRED units per REAL/INTERNAL_ENTITLEMENT mode."""
    if not listing_ids:
        return {}
    now = utcnow()
    rows = db.execute(
        select(
            CouponInventoryItem.listing_id,
            CouponInventoryItem.inventory_mode,
            CouponInventoryItem.inventory_status,
            CouponInventoryItem.expires_at,
            CouponListing.expires_at,
        )
        .join(CouponListing, CouponListing.id == CouponInventoryItem.listing_id)
        .where(CouponInventoryItem.listing_id.in_(listing_ids))
    ).all()

    counts: dict[int, dict[str, dict[str, int]]] = {
        lid: {"REAL": _empty_bucket(), "INTERNAL_ENTITLEMENT": _empty_bucket()}
        for lid in listing_ids
    }
    for lid, inv_mode, inv_status, unit_expires_at, listing_expires_at in rows:
        mode_key = "INTERNAL_ENTITLEMENT" if inv_mode == "INTERNAL_ENTITLEMENT" else "REAL"
        listing_buckets = counts.setdefault(
            lid, {"REAL": _empty_bucket(), "INTERNAL_ENTITLEMENT": _empty_bucket()}
        )
        bucket = listing_buckets[mode_key]
        if inv_status == "RESERVED":
            bucket["RESERVED"] += 1
        elif inv_status == "SOLD":
            bucket["SOLD"] += 1
        elif inv_status == "EXPIRED":
            bucket["EXPIRED"] += 1
        elif inv_status == "AVAILABLE":
            unit_valid = unit_expires_at is None or ensure_utc(unit_expires_at) > now
            listing_valid = ensure_utc(listing_expires_at) > now
            if unit_valid and listing_valid:
                bucket["AVAILABLE"] += 1
            else:
                bucket["EXPIRED"] += 1
    return counts


_DEFAULT_OFFER_FORMAT_BY_COUPON_TYPE = {
    "GIFT_CARD": "FIXED_VALUE_COUPON",
    "DISCOUNT_CODE": "FLAT_DISCOUNT",
    "SUBSCRIPTION_CODE": "SERVICE_OFFER",
    "CASHBACK_VOUCHER": "CASHBACK_OFFER",
}


def _serialize_seller_listing(
    listing: CouponListing,
    inv_counts: dict[str, dict[str, int]],
) -> SellerListingOut:
    from app.schemas.marketplace import BrandSummaryOut, CategorySummaryOut

    real_counts = inv_counts.get("REAL") or _empty_bucket()
    internal_counts = inv_counts.get("INTERNAL_ENTITLEMENT") or _empty_bucket()
    real_avail_qty = real_counts.get("AVAILABLE", 0)
    is_showcase = bool(getattr(listing, "is_sample_showcase", False))
    eligible = bool(
        is_showcase and real_avail_qty > 0 and ensure_utc(listing.expires_at) > utcnow()
    )
    return SellerListingOut(
        id=listing.id,
        slug=listing.slug,
        title=listing.title,
        short_description=listing.short_description,
        coupon_type=listing.coupon_type,
        offer_format=getattr(listing, "offer_format", "FIXED_VALUE_COUPON"),
        is_sample_showcase=is_showcase,
        inventory_mode="INTERNAL_ENTITLEMENT" if is_showcase else "REAL",
        eligible_for_conversion=eligible,
        face_value=listing.face_value,
        selling_price=listing.selling_price,
        min_purchase_amount=getattr(listing, "min_purchase_amount", None),
        discount_badge_text=getattr(listing, "discount_badge_text", None),
        currency=listing.currency,
        starts_at=getattr(listing, "starts_at", None),
        expires_at=listing.expires_at,
        terms_and_conditions=listing.terms_and_conditions,
        usage_restrictions=listing.usage_restrictions,
        redemption_instructions=getattr(listing, "redemption_instructions", None),
        fulfillment_method=getattr(listing, "fulfillment_method", "ENCRYPTED_CODE_VAULT"),
        is_transferable_declared=listing.is_transferable_declared,
        listing_status=listing.listing_status,
        available_quantity=real_avail_qty,
        reserved_quantity=real_counts.get("RESERVED", 0),
        sold_quantity=real_counts.get("SOLD", 0),
        expired_quantity=real_counts.get("EXPIRED", 0),
        internal_available_quantity=internal_counts.get("AVAILABLE", 0),
        internal_reserved_quantity=internal_counts.get("RESERVED", 0),
        internal_sold_quantity=internal_counts.get("SOLD", 0),
        internal_expired_quantity=internal_counts.get("EXPIRED", 0),
        brand=BrandSummaryOut.model_validate(listing.brand),
        category=CategorySummaryOut.model_validate(listing.category),
        published_at=listing.published_at,
        created_at=listing.created_at,
        updated_at=listing.updated_at,
    )


def get_seller_dashboard_summary(db: Session, user: User) -> SellerDashboardSummaryOut:
    profile = _require_active_seller_profile(db, user)
    listings = (
        db.execute(select(CouponListing).where(CouponListing.seller_id == user.id)).scalars().all()
    )
    verified_listings = [row for row in listings if not row.is_sample_showcase]
    showcase_listings = [row for row in listings if row.is_sample_showcase]
    verified_listing_ids = [lst.id for lst in verified_listings]
    showcase_listing_ids = [lst.id for lst in showcase_listings]
    counts = _inventory_counts_by_listing(db, [lst.id for lst in listings])

    orders_count = db.execute(
        select(func.count(func.distinct(OrderItem.order_id))).where(OrderItem.seller_id == user.id)
    ).scalar_one()

    return SellerDashboardSummaryOut(
        seller_profile=SellerProfileOut.model_validate(profile),
        total_listings=len(verified_listings),
        active_listings=sum(1 for row in verified_listings if row.listing_status == "ACTIVE"),
        draft_listings=sum(1 for row in verified_listings if row.listing_status == "DRAFT"),
        pending_listings=sum(
            1 for row in verified_listings if row.listing_status == "PENDING_REVIEW"
        ),
        paused_listings=sum(1 for row in verified_listings if row.listing_status == "PAUSED"),
        sold_out_listings=sum(1 for row in verified_listings if row.listing_status == "SOLD_OUT"),
        showcase_listings=len(showcase_listings),
        total_available_units=sum(
            counts.get(lid, {}).get("REAL", {}).get("AVAILABLE", 0) for lid in verified_listing_ids
        ),
        total_reserved_units=sum(
            counts.get(lid, {}).get("REAL", {}).get("RESERVED", 0) for lid in verified_listing_ids
        ),
        total_sold_units=sum(
            counts.get(lid, {}).get("REAL", {}).get("SOLD", 0) for lid in verified_listing_ids
        ),
        total_expired_units=sum(
            counts.get(lid, {}).get("REAL", {}).get("EXPIRED", 0) for lid in verified_listing_ids
        ),
        internal_available_units=sum(
            counts.get(lid, {}).get("INTERNAL_ENTITLEMENT", {}).get("AVAILABLE", 0)
            for lid in showcase_listing_ids
        ),
        internal_reserved_units=sum(
            counts.get(lid, {}).get("INTERNAL_ENTITLEMENT", {}).get("RESERVED", 0)
            for lid in showcase_listing_ids
        ),
        internal_sold_units=sum(
            counts.get(lid, {}).get("INTERNAL_ENTITLEMENT", {}).get("SOLD", 0)
            for lid in showcase_listing_ids
        ),
        internal_expired_units=sum(
            counts.get(lid, {}).get("INTERNAL_ENTITLEMENT", {}).get("EXPIRED", 0)
            for lid in showcase_listing_ids
        ),
        total_orders_count=int(orders_count or 0),
        listings_require_admin_approval=settings.SELLER_LISTINGS_REQUIRE_ADMIN_APPROVAL,
    )


def create_seller_listing(
    db: Session,
    *,
    user: User,
    payload: SellerCreateListingRequest,
) -> SellerListingOut:
    profile = _require_active_seller_profile(db, user)

    category = db.execute(
        select(Category).where(Category.id == payload.category_id, Category.is_active.is_(True))
    ).scalar_one_or_none()
    if category is None:
        raise APIException(
            message="Selected category is invalid or inactive.",
            status_code=400,
            error_code="INVALID_CATEGORY",
        )

    brand = db.execute(
        select(Brand).where(Brand.id == payload.brand_id, Brand.is_active.is_(True))
    ).scalar_one_or_none()
    if brand is None:
        raise APIException(
            message="Selected brand is invalid or inactive.",
            status_code=400,
            error_code="INVALID_BRAND",
        )

    product = None
    if payload.catalog_product_id is not None:
        product = db.execute(
            select(CatalogProduct).where(
                CatalogProduct.id == payload.catalog_product_id,
                CatalogProduct.is_active.is_(True),
            )
        ).scalar_one_or_none()
        if product is None or product.brand_id != brand.id:
            raise APIException(
                message="Selected catalog product does not match the selected brand.",
                status_code=400,
                error_code="INVALID_CATALOG_PRODUCT",
            )

    if not payload.publish_immediately:
        next_status = "DRAFT"
        published_at = None
    elif settings.SELLER_LISTINGS_REQUIRE_ADMIN_APPROVAL:
        next_status = "PENDING_REVIEW"
        published_at = None
    else:
        next_status = "ACTIVE"
        published_at = utcnow()

    now = utcnow()
    definition = CouponDefinition(
        brand_id=brand.id,
        category_id=category.id,
        catalog_product_id=product.id if product else None,
        title=payload.title,
        coupon_type=payload.coupon_type,
        face_value=payload.face_value,
        currency="INR",
        standard_terms=payload.terms_and_conditions,
        created_by_user_id=user.id,
    )
    db.add(definition)
    db.flush()

    listing = CouponListing(
        slug=_slugify(f"{brand.slug}-{payload.title}"),
        seller_id=user.id,
        seller_profile_id=profile.id,
        coupon_definition_id=definition.id,
        brand_id=brand.id,
        category_id=category.id,
        catalog_product_id=product.id if product else None,
        title=payload.title,
        short_description=payload.short_description,
        coupon_type=payload.coupon_type,
        offer_format=payload.offer_format
        or _DEFAULT_OFFER_FORMAT_BY_COUPON_TYPE.get(payload.coupon_type, "FIXED_VALUE_COUPON"),
        face_value=payload.face_value,
        selling_price=payload.selling_price,
        min_purchase_amount=payload.min_purchase_amount,
        discount_badge_text=payload.discount_badge_text,
        currency="INR",
        starts_at=payload.starts_at,
        expires_at=payload.expires_at,
        terms_and_conditions=payload.terms_and_conditions,
        usage_restrictions=payload.usage_restrictions,
        redemption_instructions=payload.redemption_instructions,
        fulfillment_method=payload.fulfillment_method,
        is_transferable_declared=payload.is_transferable_declared,
        supporting_image_url=payload.supporting_image_url,
        listing_status=next_status,
        is_trending=False,
        is_featured=False,
        published_at=published_at,
        created_at=now,
        updated_at=now,
    )
    db.add(listing)
    db.flush()

    try:
        for raw_code in payload.coupon_codes:
            db.add(
                CouponInventoryItem(
                    listing_id=listing.id,
                    code_ciphertext=encrypt_coupon_code(raw_code),
                    code_hash=hash_coupon_code(raw_code),
                    code_hint=mask_coupon_code_hint(raw_code),
                    inventory_status="AVAILABLE",
                    expires_at=payload.expires_at,
                    created_at=now,
                    updated_at=now,
                )
            )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise APIException(
            message="Duplicate coupon codes detected. Each coupon unit must be unique.",
            status_code=400,
            error_code="DUPLICATE_COUPON_CODE",
        ) from exc

    invalidate_marketplace_cache()
    reloaded = db.execute(
        select(CouponListing)
        .options(joinedload(CouponListing.brand), joinedload(CouponListing.category))
        .where(CouponListing.id == listing.id)
    ).scalar_one()
    counts = _inventory_counts_by_listing(db, [listing.id])
    return _serialize_seller_listing(reloaded, counts.get(listing.id, {}))


def _require_owned_listing(db: Session, *, user: User, listing_id: int) -> CouponListing:
    _require_active_seller_profile(db, user)
    listing = db.execute(
        select(CouponListing)
        .options(selectinload(CouponListing.brand), selectinload(CouponListing.category))
        .where(CouponListing.id == listing_id)
    ).scalar_one_or_none()
    if listing is None:
        raise APIException(
            message="Listing not found.", status_code=404, error_code="LISTING_NOT_FOUND"
        )
    if listing.seller_id != user.id:
        raise APIException(
            message="You do not have permission to manage this listing.",
            status_code=403,
            error_code="FORBIDDEN",
        )
    return listing


def _apply_publish_status(listing: CouponListing, *, publish_immediately: bool) -> None:
    if not publish_immediately:
        listing.listing_status = "DRAFT"
        return
    if settings.SELLER_LISTINGS_REQUIRE_ADMIN_APPROVAL:
        listing.listing_status = "PENDING_REVIEW"
        return
    listing.listing_status = "ACTIVE"
    if listing.published_at is None:
        listing.published_at = utcnow()


def list_seller_listings(
    db: Session, user: User, *, include_showcase: bool = False
) -> list[SellerListingOut]:
    _require_active_seller_profile(db, user)
    stmt = (
        select(CouponListing)
        .options(joinedload(CouponListing.brand), joinedload(CouponListing.category))
        .where(CouponListing.seller_id == user.id)
    )
    if not include_showcase:
        stmt = stmt.where(CouponListing.is_sample_showcase.is_(False))
    rows = (
        db.execute(stmt.order_by(CouponListing.created_at.desc(), CouponListing.id.desc()))
        .scalars()
        .all()
    )
    counts = _inventory_counts_by_listing(db, [r.id for r in rows])
    return [_serialize_seller_listing(r, counts.get(r.id, {})) for r in rows]


def update_seller_listing(
    db: Session,
    *,
    user: User,
    listing_id: int,
    payload: SellerUpdateListingRequest,
) -> SellerListingOut:
    """Update owned listing metadata or status, keeping direct showcase activation blocked."""
    listing = _require_owned_listing(db, user=user, listing_id=listing_id)
    if listing.is_sample_showcase and payload.listing_status is not None:
        raise APIException(
            message=(
                "Sample showcase catalog entries cannot be activated directly. Upload real "
                "inventory via CSV and use Convert to Purchasable."
            ),
            status_code=400,
            error_code="SAMPLE_SHOWCASE_READ_ONLY",
        )

    fields_set = payload.model_fields_set
    if payload.category_id is not None:
        category = db.execute(
            select(Category).where(Category.id == payload.category_id, Category.is_active.is_(True))
        ).scalar_one_or_none()
        if category is None:
            raise APIException(
                message="Selected category is invalid or inactive.",
                status_code=400,
                error_code="INVALID_CATEGORY",
            )
        listing.category_id = category.id

    if payload.brand_id is not None and payload.brand_id != listing.brand_id:
        brand = db.execute(
            select(Brand).where(Brand.id == payload.brand_id, Brand.is_active.is_(True))
        ).scalar_one_or_none()
        if brand is None:
            raise APIException(
                message="Selected brand is invalid or inactive.",
                status_code=400,
                error_code="INVALID_BRAND",
            )
        listing.brand_id = brand.id
        if "catalog_product_id" not in fields_set:
            listing.catalog_product_id = None

    if "catalog_product_id" in fields_set:
        if payload.catalog_product_id is None:
            listing.catalog_product_id = None
        else:
            product = db.execute(
                select(CatalogProduct).where(
                    CatalogProduct.id == payload.catalog_product_id,
                    CatalogProduct.is_active.is_(True),
                )
            ).scalar_one_or_none()
            if product is None or product.brand_id != listing.brand_id:
                raise APIException(
                    message="Selected catalog product does not match the listing brand.",
                    status_code=400,
                    error_code="INVALID_CATALOG_PRODUCT",
                )
            listing.catalog_product_id = product.id

    next_face = payload.face_value if "face_value" in fields_set else listing.face_value
    next_selling = (
        payload.selling_price if payload.selling_price is not None else listing.selling_price
    )
    if next_face is not None and next_face < next_selling:
        raise APIException(
            message="Selling price cannot exceed face value.",
            status_code=422,
            error_code="INVALID_PRICE",
        )

    next_starts = payload.starts_at if "starts_at" in fields_set else listing.starts_at
    next_expires = payload.expires_at if payload.expires_at is not None else listing.expires_at
    if next_starts is not None and ensure_utc(next_starts) >= ensure_utc(next_expires):
        raise APIException(
            message="Start date must be strictly earlier than expiry date.",
            status_code=422,
            error_code="INVALID_SCHEDULE",
        )

    if payload.title is not None:
        listing.title = " ".join(payload.title.strip().split())
    if payload.short_description is not None:
        listing.short_description = " ".join(payload.short_description.strip().split())
    if payload.coupon_type is not None:
        listing.coupon_type = payload.coupon_type
    if payload.offer_format is not None:
        listing.offer_format = payload.offer_format
    if "face_value" in fields_set:
        listing.face_value = payload.face_value
    if payload.selling_price is not None:
        listing.selling_price = payload.selling_price
    if "min_purchase_amount" in fields_set:
        listing.min_purchase_amount = payload.min_purchase_amount
    if "discount_badge_text" in fields_set:
        listing.discount_badge_text = (payload.discount_badge_text or "").strip() or None
    if "starts_at" in fields_set:
        listing.starts_at = payload.starts_at
    if payload.expires_at is not None:
        listing.expires_at = payload.expires_at
    if payload.terms_and_conditions is not None:
        listing.terms_and_conditions = " ".join(payload.terms_and_conditions.strip().split())
    if "usage_restrictions" in fields_set:
        listing.usage_restrictions = (payload.usage_restrictions or "").strip() or None
    if "redemption_instructions" in fields_set:
        listing.redemption_instructions = (payload.redemption_instructions or "").strip() or None
    if payload.fulfillment_method is not None:
        listing.fulfillment_method = payload.fulfillment_method
    if payload.is_transferable_declared is not None:
        listing.is_transferable_declared = payload.is_transferable_declared

    counts = _inventory_counts_by_listing(db, [listing.id])
    avail = counts.get(listing.id, {}).get("REAL", {}).get("AVAILABLE", 0)
    if payload.listing_status is not None:
        if payload.listing_status == "ACTIVE":
            if ensure_utc(listing.expires_at) <= utcnow():
                raise APIException(
                    message="Expired listings cannot be activated.",
                    status_code=400,
                    error_code="LISTING_EXPIRED",
                )
            if avail <= 0:
                raise APIException(
                    message="Cannot activate a listing with zero available coupon units.",
                    status_code=400,
                    error_code="OUT_OF_STOCK",
                )
            _apply_publish_status(listing, publish_immediately=True)
        else:
            listing.listing_status = payload.listing_status

    listing.updated_at = utcnow()
    db.commit()
    invalidate_marketplace_cache()
    reloaded = db.execute(
        select(CouponListing)
        .options(joinedload(CouponListing.brand), joinedload(CouponListing.category))
        .where(CouponListing.id == listing.id)
    ).scalar_one()
    counts = _inventory_counts_by_listing(db, [listing.id])
    return _serialize_seller_listing(reloaded, counts.get(listing.id, {}))


def get_listing_inventory_for_seller(
    db: Session,
    *,
    user: User,
    listing_id: int,
) -> list[SellerInventoryUnitOut]:
    listing = _require_owned_listing(db, user=user, listing_id=listing_id)
    items = (
        db.execute(
            select(CouponInventoryItem)
            .where(CouponInventoryItem.listing_id == listing.id)
            .order_by(CouponInventoryItem.id.asc())
        )
        .scalars()
        .all()
    )
    now = utcnow()
    listing_expired = ensure_utc(listing.expires_at) <= now
    out: list[SellerInventoryUnitOut] = []
    for item in items:
        effective = item.inventory_status
        if effective == "AVAILABLE" and (
            listing_expired or (item.expires_at is not None and ensure_utc(item.expires_at) <= now)
        ):
            effective = "EXPIRED"
        out.append(
            SellerInventoryUnitOut(
                id=item.id,
                code_hint=item.code_hint,
                inventory_mode="INTERNAL_ENTITLEMENT"
                if getattr(item, "inventory_mode", "REAL") == "INTERNAL_ENTITLEMENT"
                else "REAL",
                inventory_status=item.inventory_status,
                effective_status=effective,
                order_item_id=item.order_item_id,
                expires_at=item.expires_at,
                created_at=item.created_at,
            )
        )
    return out


def list_seller_orders(db: Session, user: User) -> list[SellerOrderLineOut]:
    _require_active_seller_profile(db, user)
    rows = db.execute(
        select(OrderItem, Order)
        .join(Order, Order.id == OrderItem.order_id)
        .options(selectinload(Order.payment_records))
        .where(OrderItem.seller_id == user.id)
        .order_by(Order.created_at.desc())
    ).all()

    out: list[SellerOrderLineOut] = []
    for item, order in rows:
        payment_status = (
            order.payment_records[0].payment_status if order.payment_records else "PENDING"
        )
        out.append(
            SellerOrderLineOut(
                order_id=order.id,
                order_number=order.order_number,
                order_status=order.order_status,
                payment_status=payment_status,
                listing_id=item.listing_id,
                listing_title=item.listing_title_snapshot,
                brand_name=item.brand_name_snapshot,
                quantity=item.quantity,
                unit_price=item.unit_price,
                line_total=item.line_total,
                created_at=order.created_at,
            )
        )
    return out


_CSV_MAX_ROWS = 500
_PLACEHOLDER_EXACT = {
    "EXAMPLE-DO-NOT-USE-0000",
    "SAMPLE-CODE-EXAMPLE",
    "YOUR-COUPON-CODE",
}
_PLACEHOLDER_PREFIXES = (
    "EXAMPLE-DO-NOT-USE",
    "FAKE-",
    "DUMMY-CODE",
    "PLACEHOLDER-",
    "CM-ENT-",
    "CM-DEMO-",
    "DEMO-ONLY",
)
_DATE_ONLY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def generate_inventory_csv_template() -> str:
    """Return a downloadable CSV template containing column headers and one rejected example row."""
    return "coupon_code,expires_at\nEXAMPLE-DO-NOT-USE-0000,2027-06-30\n"


def _parse_csv_expiry(
    raw_expiry: str, now: datetime
) -> tuple[Optional[datetime], Optional[tuple[str, str]]]:
    cleaned = raw_expiry.strip()
    if not cleaned:
        return None, None
    try:
        if _DATE_ONLY_RE.match(cleaned):
            parsed_date = datetime.strptime(cleaned, "%Y-%m-%d").date()
            dt = datetime.combine(parsed_date, time(23, 59, 59), tzinfo=timezone.utc)
        else:
            dt = ensure_utc(datetime.fromisoformat(cleaned.replace("Z", "+00:00")))
    except ValueError:
        return None, (
            "INVALID_EXPIRY_DATE",
            f"Invalid expiry '{cleaned}'. Use YYYY-MM-DD or ISO-8601 format.",
        )

    if dt <= now:
        return dt, ("EXPIRED_CODE", "Coupon unit expiry date must be in the future.")
    return dt, None


def _validate_csv_row(
    *,
    raw_code: str,
    raw_expiry: str,
    now: datetime,
    seen_hashes: set[str],
    existing_hashes: set[str],
) -> tuple[Optional[tuple[str, str]], Optional[str], Optional[datetime]]:
    cleaned = raw_code.strip()
    if not cleaned:
        return ("MISSING_CODE", "Coupon code is missing."), None, None
    if len(cleaned) < 4 or len(cleaned) > 120:
        return (
            ("INVALID_CODE_LENGTH", "Coupon code must be between 4 and 120 characters."),
            None,
            None,
        )

    upper = cleaned.upper()
    if upper in _PLACEHOLDER_EXACT or any(upper.startswith(p) for p in _PLACEHOLDER_PREFIXES):
        return (
            (
                "PLACEHOLDER_CODE_REJECTED",
                "Template placeholder/example codes are automatically rejected.",
            ),
            None,
            None,
        )

    code_hash = hash_coupon_code(cleaned)
    if code_hash in seen_hashes:
        return ("DUPLICATE_IN_FILE", "Duplicate coupon code in this CSV upload."), code_hash, None
    if code_hash in existing_hashes:
        return (
            ("DUPLICATE_IN_LISTING", "Coupon code already exists in this listing inventory."),
            code_hash,
            None,
        )

    parsed_exp, exp_err = _parse_csv_expiry(raw_expiry, now)
    if exp_err is not None:
        return exp_err, code_hash, parsed_exp
    return None, code_hash, parsed_exp


def _evaluate_inventory_csv(
    db: Session,
    *,
    listing: CouponListing,
    csv_content: str,
) -> tuple[SellerCsvPreviewOut, list[tuple[str, Optional[datetime]]]]:
    text = (csv_content or "").lstrip("\ufeff").strip()
    if not text:
        raise APIException(
            message="CSV content is empty. Download the template and add coupon codes.",
            status_code=422,
            error_code="EMPTY_CSV",
        )

    reader = csv.DictReader(io.StringIO(text))
    headers = [h.strip().lower() for h in (reader.fieldnames or []) if h is not None]
    if "coupon_code" not in headers:
        raise APIException(
            message="CSV must include a 'coupon_code' header column.",
            status_code=422,
            error_code="INVALID_CSV_HEADER",
        )

    normalized_rows: list[dict[str, str]] = []
    for raw_row in reader:
        norm = {
            k.strip().lower(): (v.strip() if isinstance(v, str) else "")
            for k, v in raw_row.items()
            if k is not None
        }
        if all(not val for val in norm.values()):
            continue
        normalized_rows.append(norm)
        if len(normalized_rows) > _CSV_MAX_ROWS:
            raise APIException(
                message=f"CSV upload cannot exceed {_CSV_MAX_ROWS} coupon rows per batch.",
                status_code=422,
                error_code="CSV_TOO_MANY_ROWS",
            )

    if not normalized_rows:
        raise APIException(
            message="CSV contains headers only and no coupon rows.",
            status_code=422,
            error_code="EMPTY_CSV",
        )

    existing_hashes = set(
        db.execute(
            select(CouponInventoryItem.code_hash).where(
                CouponInventoryItem.listing_id == listing.id
            )
        )
        .scalars()
        .all()
    )

    now = utcnow()
    seen_hashes: set[str] = set()
    preview_rows: list[SellerCsvPreviewRowOut] = []
    valid_tuples: list[tuple[str, Optional[datetime]]] = []
    invalid_count = 0
    duplicate_count = 0
    expired_count = 0
    missing_code_count = 0

    for idx, row in enumerate(normalized_rows, start=1):
        raw_code = row.get("coupon_code", "")
        raw_exp = row.get("expires_at", "")
        err, code_hash, parsed_exp = _validate_csv_row(
            raw_code=raw_code,
            raw_expiry=raw_exp,
            now=now,
            seen_hashes=seen_hashes,
            existing_hashes=existing_hashes,
        )
        hint = mask_coupon_code_hint(raw_code) if raw_code else "****"
        if err is not None:
            err_code, err_msg = err
            invalid_count += 1
            if err_code == "MISSING_CODE":
                missing_code_count += 1
            elif err_code in {"DUPLICATE_IN_FILE", "DUPLICATE_IN_LISTING"}:
                duplicate_count += 1
            elif err_code == "EXPIRED_CODE":
                expired_count += 1
            preview_rows.append(
                SellerCsvPreviewRowOut(
                    row_number=idx,
                    code_hint=hint,
                    expires_at=parsed_exp,
                    status="INVALID",
                    error_code=err_code,
                    error_message=err_msg,
                )
            )
        else:
            if code_hash is not None:
                seen_hashes.add(code_hash)
            valid_tuples.append((raw_code, parsed_exp))
            preview_rows.append(
                SellerCsvPreviewRowOut(
                    row_number=idx,
                    code_hint=hint,
                    expires_at=parsed_exp,
                    status="VALID",
                )
            )

    preview = SellerCsvPreviewOut(
        listing_id=listing.id,
        total_rows=len(preview_rows),
        valid_count=len(valid_tuples),
        invalid_count=invalid_count,
        duplicate_count=duplicate_count,
        expired_count=expired_count,
        missing_code_count=missing_code_count,
        confirm_eligible=bool(valid_tuples and invalid_count == 0),
        rows=preview_rows,
    )
    return preview, valid_tuples


def preview_inventory_csv(
    db: Session,
    *,
    user: User,
    listing_id: int,
    csv_content: str,
) -> SellerCsvPreviewOut:
    """Validate and preview uploaded CSV coupon codes without writing database records."""
    listing = _require_owned_listing(db, user=user, listing_id=listing_id)
    preview, _ = _evaluate_inventory_csv(db, listing=listing, csv_content=csv_content)
    return preview


def confirm_inventory_csv(
    db: Session,
    *,
    user: User,
    listing_id: int,
    csv_content: str,
    convert_and_publish: bool = False,
    declare_transferable: Optional[bool] = None,
) -> SellerCsvConfirmOut:
    """Persist validated encrypted CSV coupon inventory and optionally convert showcase to live."""
    listing = _require_owned_listing(db, user=user, listing_id=listing_id)
    preview, valid_tuples = _evaluate_inventory_csv(db, listing=listing, csv_content=csv_content)
    if not preview.confirm_eligible:
        raise APIException(
            message="Resolve invalid or duplicate CSV rows before confirming upload.",
            status_code=422,
            error_code="CSV_VALIDATION_FAILED",
            extra={"preview": preview.model_dump(mode="json")},
        )

    now = utcnow()
    try:
        for raw_code, unit_exp in valid_tuples:
            db.add(
                CouponInventoryItem(
                    listing_id=listing.id,
                    code_ciphertext=encrypt_coupon_code(raw_code),
                    code_hash=hash_coupon_code(raw_code),
                    code_hint=mask_coupon_code_hint(raw_code),
                    inventory_mode="REAL",
                    inventory_status="AVAILABLE",
                    expires_at=unit_exp,
                    created_at=now,
                    updated_at=now,
                )
            )
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise APIException(
            message="Duplicate coupon codes detected while saving inventory.",
            status_code=400,
            error_code="DUPLICATE_COUPON_CODE",
        ) from exc

    converted = False
    if listing.is_sample_showcase and convert_and_publish:
        transferable = (
            declare_transferable
            if declare_transferable is not None
            else listing.is_transferable_declared
        )
        if not transferable:
            db.rollback()
            raise APIException(
                message="Confirm ownership and transferability before publishing as purchasable.",
                status_code=422,
                error_code="TRANSFERABILITY_REQUIRED",
            )
        if ensure_utc(listing.expires_at) <= now:
            db.rollback()
            raise APIException(
                message="Update listing expiry date to the future before publishing.",
                status_code=400,
                error_code="LISTING_EXPIRED",
            )
        internal_units = (
            db.execute(
                select(CouponInventoryItem).where(
                    CouponInventoryItem.listing_id == listing.id,
                    CouponInventoryItem.inventory_mode == "INTERNAL_ENTITLEMENT",
                    CouponInventoryItem.inventory_status == "AVAILABLE",
                )
            )
            .scalars()
            .all()
        )
        for d_unit in internal_units:
            d_unit.inventory_status = "VOIDED"
            d_unit.updated_at = now
        listing.is_sample_showcase = False
        listing.fulfillment_method = "ENCRYPTED_CODE_VAULT"
        listing.is_transferable_declared = True
        _apply_publish_status(listing, publish_immediately=True)
        converted = True
    elif (
        not listing.is_sample_showcase
        and listing.listing_status == "SOLD_OUT"
        and ensure_utc(listing.expires_at) > now
    ):
        _apply_publish_status(listing, publish_immediately=True)

    listing.updated_at = now
    db.commit()
    invalidate_marketplace_cache()
    reloaded = db.execute(
        select(CouponListing)
        .options(joinedload(CouponListing.brand), joinedload(CouponListing.category))
        .where(CouponListing.id == listing.id)
    ).scalar_one()
    counts = _inventory_counts_by_listing(db, [listing.id])
    return SellerCsvConfirmOut(
        listing=_serialize_seller_listing(reloaded, counts.get(listing.id, {})),
        imported_count=len(valid_tuples),
        converted_to_purchasable=converted,
    )


def convert_showcase_to_purchasable(
    db: Session,
    *,
    user: User,
    listing_id: int,
    payload: SellerConvertListingRequest,
) -> SellerListingOut:
    """Explicitly promote a showcase listing into REAL purchasable stock when valid codes exist."""
    listing = _require_owned_listing(db, user=user, listing_id=listing_id)
    now = utcnow()
    if ensure_utc(listing.expires_at) <= now:
        raise APIException(
            message="Update the listing expiry date into the future before converting.",
            status_code=400,
            error_code="LISTING_EXPIRED",
        )

    counts = _inventory_counts_by_listing(db, [listing.id])
    avail = counts.get(listing.id, {}).get("REAL", {}).get("AVAILABLE", 0)
    if avail <= 0:
        raise APIException(
            message=(
                "Upload at least one valid, non-expired coupon code via CSV before converting "
                "this offer into purchasable inventory."
            ),
            status_code=400,
            error_code="INSUFFICIENT_VALID_INVENTORY",
        )

    internal_units = (
        db.execute(
            select(CouponInventoryItem).where(
                CouponInventoryItem.listing_id == listing.id,
                CouponInventoryItem.inventory_mode == "INTERNAL_ENTITLEMENT",
                CouponInventoryItem.inventory_status == "AVAILABLE",
            )
        )
        .scalars()
        .all()
    )
    for d_unit in internal_units:
        d_unit.inventory_status = "VOIDED"
        d_unit.updated_at = now

    fields_set = payload.model_fields_set
    if "redemption_instructions" in fields_set:
        listing.redemption_instructions = (payload.redemption_instructions or "").strip() or None
    if "min_purchase_amount" in fields_set:
        listing.min_purchase_amount = payload.min_purchase_amount
    listing.is_transferable_declared = True
    listing.is_sample_showcase = False
    listing.fulfillment_method = "ENCRYPTED_CODE_VAULT"
    _apply_publish_status(listing, publish_immediately=payload.publish_immediately)
    listing.updated_at = now
    db.commit()
    invalidate_marketplace_cache()
    reloaded = db.execute(
        select(CouponListing)
        .options(joinedload(CouponListing.brand), joinedload(CouponListing.category))
        .where(CouponListing.id == listing.id)
    ).scalar_one()
    counts = _inventory_counts_by_listing(db, [listing.id])
    return _serialize_seller_listing(reloaded, counts.get(listing.id, {}))
