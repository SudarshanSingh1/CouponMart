import math
import secrets
from decimal import Decimal
from typing import Optional

from sqlalchemy import and_, case, exists, func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.cache import marketplace_cache
from app.core.config import settings
from app.core.exceptions import APIException
from app.core.security import decrypt_coupon_code
from app.models.catalog import Brand, CatalogProduct, Category
from app.models.commerce import Order, OrderItem
from app.models.marketplace import (
    CouponInventoryItem,
    CouponListing,
    PromoEntitlement,
    PromotionalBanner,
    UserNotification,
    WishlistItem,
)
from app.models.user import User
from app.schemas.commerce import (
    BuyerCouponEntryOut,
    PromoEntitlementOut,
    RedeemEntitlementRequest,
)
from app.schemas.marketplace import (
    BannerOut,
    BrandDetailOut,
    BrandSummaryOut,
    CatalogProductOut,
    CategoryDetailOut,
    CategorySummaryOut,
    CategoryTreeOut,
    HomepageResponse,
    ListingCardOut,
    ListingDetailOut,
    ListingSearchResponse,
    NotificationOut,
    NotificationsListResponse,
    SearchSuggestionOut,
    WishlistItemOut,
)
from app.utils.datetime_utils import ensure_utc, utcnow

_OFFER_FORMAT_SEARCH_TERMS: dict[str, str] = {
    "FLAT_DISCOUNT": "flat discount",
    "PERCENTAGE_DISCOUNT": "percentage discount",
    "CASHBACK_OFFER": "cashback offer",
    "BOGO_OFFER": "buy one get one bogo",
    "FIXED_VALUE_COUPON": "fixed value gift card voucher",
    "CATEGORY_DISCOUNT": "category specific discount",
    "BRAND_DISCOUNT": "brand specific discount",
    "PRODUCT_OFFER": "product specific offer",
    "SERVICE_OFFER": "service subscription offer",
    "LIMITED_PERIOD": "limited period flash deal",
    "SPECIAL_PROMOTIONAL": "special promotional offer",
}


def compute_discount(
    face_value: Optional[Decimal],
    selling_price: Decimal,
) -> tuple[Optional[int], Optional[str]]:
    if face_value is None or face_value <= selling_price or face_value <= 0:
        return None, None
    pct = int(round(((face_value - selling_price) / face_value) * 100))
    if pct < 1:
        return None, None
    return pct, f"{pct}% OFF"


def _expected_inventory_mode_expr():
    return case(
        (CouponListing.is_sample_showcase.is_(True), "INTERNAL_ENTITLEMENT"),
        else_="REAL",
    )


def _available_inventory_subquery(now):
    return (
        select(
            CouponInventoryItem.listing_id.label("inv_listing_id"),
            CouponInventoryItem.inventory_mode.label("inv_mode"),
            func.count(CouponInventoryItem.id).label("avail_qty"),
        )
        .where(
            CouponInventoryItem.inventory_status == "AVAILABLE",
            or_(
                CouponInventoryItem.expires_at.is_(None),
                CouponInventoryItem.expires_at > now,
            ),
        )
        .group_by(CouponInventoryItem.listing_id, CouponInventoryItem.inventory_mode)
        .subquery()
    )


def _active_listing_window_filters(now):
    filters = [
        CouponListing.listing_status == "ACTIVE",
        or_(CouponListing.starts_at.is_(None), CouponListing.starts_at <= now),
        CouponListing.expires_at > now,
    ]
    if not settings.is_promo_entitlements_enabled():
        filters.append(CouponListing.is_sample_showcase.is_(False))
    return filters


def get_available_counts(db: Session, listing_ids: list[int]) -> dict[int, int]:
    if not listing_ids:
        return {}
    now = utcnow()
    expected_mode = _expected_inventory_mode_expr()
    stmt = (
        select(CouponInventoryItem.listing_id, func.count(CouponInventoryItem.id))
        .join(CouponListing, CouponListing.id == CouponInventoryItem.listing_id)
        .where(
            CouponInventoryItem.listing_id.in_(listing_ids),
            CouponInventoryItem.inventory_mode == expected_mode,
            CouponInventoryItem.inventory_status == "AVAILABLE",
            or_(
                CouponInventoryItem.expires_at.is_(None),
                CouponInventoryItem.expires_at > now,
            ),
        )
    )
    if not settings.is_promo_entitlements_enabled():
        stmt = stmt.where(CouponListing.is_sample_showcase.is_(False))
    rows = db.execute(stmt.group_by(CouponInventoryItem.listing_id)).all()
    return {listing_id: int(cnt) for listing_id, cnt in rows}


def get_wishlisted_listing_ids(
    db: Session, user: Optional[User], listing_ids: list[int]
) -> set[int]:
    if user is None or not listing_ids:
        return set()
    rows = (
        db.execute(
            select(WishlistItem.listing_id).where(
                WishlistItem.user_id == user.id,
                WishlistItem.listing_id.in_(listing_ids),
            )
        )
        .scalars()
        .all()
    )
    return set(rows)


def serialize_listing_card(
    listing: CouponListing,
    *,
    available_quantity: int,
    wishlisted_ids: Optional[set[int]] = None,
) -> ListingCardOut:
    now = utcnow()
    discount_pct, computed_label = compute_discount(listing.face_value, listing.selling_price)
    discount_label = listing.discount_badge_text or computed_label
    is_internal = bool(getattr(listing, "is_sample_showcase", False))
    entitlements_enabled = settings.is_promo_entitlements_enabled()
    starts_at = getattr(listing, "starts_at", None)
    started = starts_at is None or ensure_utc(starts_at) <= now
    is_active_window = (
        listing.listing_status == "ACTIVE" and started and ensure_utc(listing.expires_at) > now
    )
    effective_available = available_quantity if (not is_internal or entitlements_enabled) else 0
    is_purchasable = (
        is_active_window and effective_available > 0 and ((not is_internal) or entitlements_enabled)
    )
    return ListingCardOut(
        id=listing.id,
        slug=listing.slug,
        title=listing.title,
        short_description=listing.short_description,
        coupon_type=listing.coupon_type,
        offer_format=getattr(listing, "offer_format", "FIXED_VALUE_COUPON"),
        face_value=listing.face_value,
        selling_price=listing.selling_price,
        min_purchase_amount=getattr(listing, "min_purchase_amount", None),
        currency=listing.currency,
        discount_percent=discount_pct,
        discount_label=discount_label,
        starts_at=starts_at,
        expires_at=listing.expires_at,
        available_quantity=effective_available,
        is_trending=listing.is_trending,
        is_featured=listing.is_featured,
        is_purchasable=is_purchasable,
        brand=BrandSummaryOut.model_validate(listing.brand),
        category=CategorySummaryOut.model_validate(listing.category),
        seller_display_name=(
            listing.seller_profile.display_name if listing.seller_profile else "Verified Seller"
        ),
        is_wishlisted=bool(wishlisted_ids and listing.id in wishlisted_ids),
    )


def _active_public_listing_filters():
    now = utcnow()
    has_real_stock = exists(
        select(CouponInventoryItem.id).where(
            CouponInventoryItem.listing_id == CouponListing.id,
            CouponInventoryItem.inventory_mode == "REAL",
            CouponInventoryItem.inventory_status == "AVAILABLE",
            or_(
                CouponInventoryItem.expires_at.is_(None),
                CouponInventoryItem.expires_at > now,
            ),
        )
    )
    if not settings.is_promo_entitlements_enabled():
        return [
            CouponListing.listing_status == "ACTIVE",
            or_(CouponListing.starts_at.is_(None), CouponListing.starts_at <= now),
            CouponListing.expires_at > now,
            CouponListing.is_sample_showcase.is_(False),
            has_real_stock,
        ]
    has_internal_stock = exists(
        select(CouponInventoryItem.id).where(
            CouponInventoryItem.listing_id == CouponListing.id,
            CouponInventoryItem.inventory_mode == "INTERNAL_ENTITLEMENT",
            CouponInventoryItem.inventory_status == "AVAILABLE",
            or_(
                CouponInventoryItem.expires_at.is_(None),
                CouponInventoryItem.expires_at > now,
            ),
        )
    )
    return [
        CouponListing.listing_status == "ACTIVE",
        or_(CouponListing.starts_at.is_(None), CouponListing.starts_at <= now),
        CouponListing.expires_at > now,
        or_(
            and_(CouponListing.is_sample_showcase.is_(False), has_real_stock),
            and_(CouponListing.is_sample_showcase.is_(True), has_internal_stock),
        ),
    ]


def _cache_scope_tag() -> str:
    return f"{int(settings.is_promo_entitlements_enabled())}:{settings.ENVIRONMENT}"


def _apply_wishlist_to_cards(
    db: Session,
    user: Optional[User],
    cards: list[ListingCardOut],
) -> list[ListingCardOut]:
    if user is None or not cards:
        return cards
    wishlisted = get_wishlisted_listing_ids(db, user, [c.id for c in cards])
    if not wishlisted:
        return cards
    return [
        c.model_copy(update={"is_wishlisted": True}) if c.id in wishlisted else c for c in cards
    ]


def _apply_wishlist_to_search(
    db: Session,
    user: Optional[User],
    result: ListingSearchResponse,
) -> ListingSearchResponse:
    if user is None or not result.items:
        return result
    updated_items = _apply_wishlist_to_cards(db, user, result.items)
    if updated_items is result.items:
        return result
    return result.model_copy(update={"items": updated_items})


def _apply_wishlist_to_homepage(
    db: Session,
    user: Optional[User],
    homepage: HomepageResponse,
) -> HomepageResponse:
    if user is None:
        return homepage
    all_ids = list(
        {
            c.id
            for section in (
                homepage.trending_offers,
                homepage.new_arrivals,
                homepage.deal_of_the_day,
                homepage.recent_deals,
            )
            for c in section
        }
    )
    if not all_ids:
        return homepage
    wishlisted = get_wishlisted_listing_ids(db, user, all_ids)
    if not wishlisted:
        return homepage

    def _mark(cards: list[ListingCardOut]) -> list[ListingCardOut]:
        return [
            c.model_copy(update={"is_wishlisted": True}) if c.id in wishlisted else c for c in cards
        ]

    return homepage.model_copy(
        update={
            "trending_offers": _mark(homepage.trending_offers),
            "new_arrivals": _mark(homepage.new_arrivals),
            "deal_of_the_day": _mark(homepage.deal_of_the_day),
            "recent_deals": _mark(homepage.recent_deals),
        }
    )


def get_active_banners(db: Session, banner_type: Optional[str] = None) -> list[BannerOut]:
    cache_key = f"banners:{_cache_scope_tag()}:{banner_type or 'ALL'}"

    def _load() -> list[BannerOut]:
        now = utcnow()
        stmt = (
            select(PromotionalBanner)
            .where(PromotionalBanner.is_active.is_(True))
            .order_by(PromotionalBanner.display_priority.asc(), PromotionalBanner.id.asc())
        )
        if banner_type:
            stmt = stmt.where(PromotionalBanner.banner_type == banner_type)

        rows = db.execute(stmt).scalars().all()
        active_rows = []
        for row in rows:
            if row.starts_at and ensure_utc(row.starts_at) > now:
                continue
            if row.ends_at and ensure_utc(row.ends_at) <= now:
                continue
            active_rows.append(BannerOut.model_validate(row))
        return active_rows

    return marketplace_cache.get_or_load(cache_key, ttl_seconds=120.0, loader=_load)


def get_category_tree(db: Session) -> list[CategoryTreeOut]:
    cache_key = f"category_tree:{_cache_scope_tag()}"

    def _load() -> list[CategoryTreeOut]:
        categories = (
            db.execute(
                select(Category)
                .where(Category.is_active.is_(True))
                .order_by(Category.display_order.asc(), Category.id.asc())
            )
            .scalars()
            .all()
        )

        children_by_parent: dict[Optional[int], list[CategorySummaryOut]] = {}
        for cat in categories:
            children_by_parent.setdefault(cat.parent_id, []).append(
                CategorySummaryOut.model_validate(cat)
            )

        top_levels = [cat for cat in categories if cat.parent_id is None]
        result: list[CategoryTreeOut] = []
        for dept in top_levels:
            base = CategorySummaryOut.model_validate(dept).model_dump()
            base["children"] = children_by_parent.get(dept.id, [])
            result.append(CategoryTreeOut(**base))
        return result

    return marketplace_cache.get_or_load(cache_key, ttl_seconds=120.0, loader=_load)


def get_brands(db: Session, *, featured_only: bool = False) -> list[BrandSummaryOut]:
    cache_key = f"brands:{_cache_scope_tag()}:{int(featured_only)}"

    def _load() -> list[BrandSummaryOut]:
        stmt = (
            select(Brand)
            .where(Brand.is_active.is_(True))
            .order_by(Brand.display_order.asc(), Brand.name.asc())
        )
        if featured_only:
            stmt = stmt.where(Brand.is_featured.is_(True))
        return [BrandSummaryOut.model_validate(b) for b in db.execute(stmt).scalars().all()]

    return marketplace_cache.get_or_load(cache_key, ttl_seconds=120.0, loader=_load)


def get_catalog_products(
    db: Session,
    *,
    brand_id: Optional[int] = None,
    category_id: Optional[int] = None,
) -> list[CatalogProductOut]:
    cache_key = f"products:{_cache_scope_tag()}:{brand_id}:{category_id}"

    def _load() -> list[CatalogProductOut]:
        stmt = (
            select(CatalogProduct)
            .where(CatalogProduct.is_active.is_(True))
            .order_by(CatalogProduct.name.asc())
        )
        if brand_id is not None:
            stmt = stmt.where(CatalogProduct.brand_id == brand_id)
        if category_id is not None:
            stmt = stmt.where(CatalogProduct.category_id == category_id)
        return [CatalogProductOut.model_validate(p) for p in db.execute(stmt).scalars().all()]

    return marketplace_cache.get_or_load(cache_key, ttl_seconds=120.0, loader=_load)


def _to_category_summary(node: CategorySummaryOut) -> CategorySummaryOut:
    return CategorySummaryOut(
        id=node.id,
        name=node.name,
        slug=node.slug,
        description=node.description,
        icon_key=node.icon_key,
        image_url=node.image_url,
        parent_id=node.parent_id,
        display_order=node.display_order,
    )


def _find_category_in_tree(
    departments: list[CategoryTreeOut], slug: str
) -> tuple[Optional[CategorySummaryOut], Optional[CategorySummaryOut], list[CategorySummaryOut]]:
    for dept in departments:
        if dept.slug == slug:
            return _to_category_summary(dept), None, list(dept.children)
        for child in dept.children:
            if child.slug == slug:
                return _to_category_summary(child), _to_category_summary(dept), []
    return None, None, []


def _search_listings_base(
    db: Session,
    *,
    q: Optional[str] = None,
    category_slug: Optional[str] = None,
    brand_slug: Optional[str] = None,
    offer_filter: Optional[str] = None,
    coupon_type: Optional[str] = None,
    offer_format: Optional[str] = None,
    min_discount: Optional[int] = None,
    min_price: Optional[Decimal] = None,
    max_price: Optional[Decimal] = None,
    sort: str = "newest",
    page: int = 1,
    page_size: int = 12,
    resolved_category_ids: Optional[list[int]] = None,
    resolved_brand_id: Optional[int] = None,
) -> ListingSearchResponse:
    now = utcnow()
    avail_sq = _available_inventory_subquery(now)
    expected_mode = _expected_inventory_mode_expr()
    base_filters = list(_active_listing_window_filters(now))

    if resolved_category_ids is not None:
        if not resolved_category_ids:
            return ListingSearchResponse(
                items=[], total=0, page=page, page_size=page_size, total_pages=0
            )
        base_filters.append(CouponListing.category_id.in_(resolved_category_ids))
    elif category_slug:
        cat_node, _, cat_children = _find_category_in_tree(get_category_tree(db), category_slug)
        if cat_node is not None:
            base_filters.append(
                CouponListing.category_id.in_([cat_node.id, *[c.id for c in cat_children]])
            )
        else:
            return ListingSearchResponse(
                items=[], total=0, page=page, page_size=page_size, total_pages=0
            )

    if resolved_brand_id is not None:
        base_filters.append(CouponListing.brand_id == resolved_brand_id)
    elif brand_slug:
        brand_match = next((b for b in get_brands(db) if b.slug == brand_slug), None)
        if brand_match is None:
            return ListingSearchResponse(
                items=[], total=0, page=page, page_size=page_size, total_pages=0
            )
        base_filters.append(CouponListing.brand_id == brand_match.id)

    if coupon_type:
        base_filters.append(CouponListing.coupon_type == coupon_type)

    if offer_format:
        base_filters.append(CouponListing.offer_format == offer_format)

    if min_discount is not None:
        base_filters.append(CouponListing.face_value.is_not(None))
        base_filters.append(CouponListing.face_value > CouponListing.selling_price)
        base_filters.append(
            ((CouponListing.face_value - CouponListing.selling_price) * Decimal("100.0"))
            >= (Decimal(min_discount) * CouponListing.face_value)
        )

    if min_price is not None:
        base_filters.append(CouponListing.selling_price >= min_price)
    if max_price is not None:
        base_filters.append(CouponListing.selling_price <= max_price)

    if offer_filter == "trending":
        base_filters.append(CouponListing.is_trending.is_(True))
    elif offer_filter == "deal_of_the_day":
        base_filters.append(CouponListing.is_featured.is_(True))

    total_window = func.count(CouponListing.id).over().label("_total_count")
    stmt = (
        select(CouponListing, avail_sq.c.avail_qty, total_window)
        .join(Brand, Brand.id == CouponListing.brand_id)
        .join(Category, Category.id == CouponListing.category_id)
        .join(
            avail_sq,
            and_(
                avail_sq.c.inv_listing_id == CouponListing.id,
                avail_sq.c.inv_mode == expected_mode,
                avail_sq.c.avail_qty > 0,
            ),
        )
        .outerjoin(CatalogProduct, CatalogProduct.id == CouponListing.catalog_product_id)
        .options(
            joinedload(CouponListing.brand),
            joinedload(CouponListing.category),
            joinedload(CouponListing.seller_profile),
        )
        .where(*base_filters)
    )

    if q and q.strip():
        pattern = f"%{q.strip()}%"
        q_lower = q.strip().lower()
        matching_formats = [
            fmt
            for fmt, terms in _OFFER_FORMAT_SEARCH_TERMS.items()
            if q_lower in terms or q_lower in fmt.lower()
        ]
        q_clauses = [
            CouponListing.title.ilike(pattern),
            CouponListing.short_description.ilike(pattern),
            Brand.name.ilike(pattern),
            Category.name.ilike(pattern),
            CatalogProduct.name.ilike(pattern),
        ]
        if matching_formats:
            q_clauses.append(CouponListing.offer_format.in_(matching_formats))
        stmt = stmt.where(or_(*q_clauses))

    if sort == "price_asc":
        stmt = stmt.order_by(CouponListing.selling_price.asc(), CouponListing.id.desc())
    elif sort == "price_desc":
        stmt = stmt.order_by(CouponListing.selling_price.desc(), CouponListing.id.desc())
    elif sort == "expiring_soon":
        stmt = stmt.order_by(CouponListing.expires_at.asc(), CouponListing.id.desc())
    elif sort == "discount_desc":
        discount_expr = (CouponListing.face_value - CouponListing.selling_price) / func.nullif(
            CouponListing.face_value, 0
        )
        stmt = stmt.order_by(discount_expr.desc().nullslast(), CouponListing.id.desc())
    elif offer_filter == "recent":
        stmt = stmt.order_by(
            CouponListing.updated_at.desc(),
            CouponListing.id.desc(),
        )
    else:
        stmt = stmt.order_by(
            CouponListing.published_at.desc().nullslast(),
            CouponListing.created_at.desc(),
            CouponListing.id.desc(),
        )

    safe_page = max(1, page)
    safe_size = max(1, min(page_size, 48))
    rows = db.execute(stmt.offset((safe_page - 1) * safe_size).limit(safe_size)).all()

    if rows:
        total = int(rows[0][2])
    elif safe_page > 1:
        count_stmt = (
            select(func.count(CouponListing.id))
            .join(Brand, Brand.id == CouponListing.brand_id)
            .join(Category, Category.id == CouponListing.category_id)
            .join(
                avail_sq,
                and_(
                    avail_sq.c.inv_listing_id == CouponListing.id,
                    avail_sq.c.inv_mode == expected_mode,
                    avail_sq.c.avail_qty > 0,
                ),
            )
            .outerjoin(CatalogProduct, CatalogProduct.id == CouponListing.catalog_product_id)
            .where(*base_filters)
        )
        if q and q.strip():
            count_stmt = count_stmt.where(or_(*q_clauses))
        total = int(db.execute(count_stmt).scalar_one())
    else:
        total = 0

    total_pages = math.ceil(total / safe_size) if total > 0 else 0
    return ListingSearchResponse(
        items=[
            serialize_listing_card(
                listing_row,
                available_quantity=int(avail_qty or 0),
                wishlisted_ids=None,
            )
            for listing_row, avail_qty, _ in rows
        ],
        total=total,
        page=safe_page,
        page_size=safe_size,
        total_pages=total_pages,
    )


def search_listings(
    db: Session,
    *,
    user: Optional[User] = None,
    q: Optional[str] = None,
    category_slug: Optional[str] = None,
    brand_slug: Optional[str] = None,
    offer_filter: Optional[str] = None,
    coupon_type: Optional[str] = None,
    offer_format: Optional[str] = None,
    min_discount: Optional[int] = None,
    min_price: Optional[Decimal] = None,
    max_price: Optional[Decimal] = None,
    sort: str = "newest",
    page: int = 1,
    page_size: int = 12,
) -> ListingSearchResponse:
    q_norm = q.strip().lower() if q and q.strip() else ""
    cache_key = (
        f"search:{_cache_scope_tag()}:{q_norm}:{category_slug}:{brand_slug}:"
        f"{offer_filter}:{coupon_type}:{offer_format}:{min_discount}:{min_price}:"
        f"{max_price}:{sort}:{page}:{page_size}"
    )

    def _load() -> ListingSearchResponse:
        return _search_listings_base(
            db,
            q=q,
            category_slug=category_slug,
            brand_slug=brand_slug,
            offer_filter=offer_filter,
            coupon_type=coupon_type,
            offer_format=offer_format,
            min_discount=min_discount,
            min_price=min_price,
            max_price=max_price,
            sort=sort,
            page=page,
            page_size=page_size,
        )

    base = marketplace_cache.get_or_load(cache_key, ttl_seconds=30.0, loader=_load)
    return _apply_wishlist_to_search(db, user, base)


def _load_homepage_sections(db: Session) -> dict[str, list[ListingCardOut]]:
    now = utcnow()
    avail_sq = _available_inventory_subquery(now)
    expected_mode = _expected_inventory_mode_expr()
    deal_discount_expr = (CouponListing.face_value - CouponListing.selling_price) / func.nullif(
        CouponListing.face_value, 0
    )

    ranked = (
        select(
            CouponListing.id.label("id"),
            CouponListing.is_trending.label("is_trending"),
            CouponListing.is_featured.label("is_featured"),
            avail_sq.c.avail_qty.label("avail_qty"),
            func.row_number()
            .over(
                order_by=(
                    CouponListing.published_at.desc().nullslast(),
                    CouponListing.created_at.desc(),
                    CouponListing.id.desc(),
                )
            )
            .label("rn_new"),
            func.row_number()
            .over(order_by=(CouponListing.updated_at.desc(), CouponListing.id.desc()))
            .label("rn_recent"),
            func.row_number()
            .over(
                partition_by=CouponListing.is_trending,
                order_by=(
                    CouponListing.published_at.desc().nullslast(),
                    CouponListing.created_at.desc(),
                    CouponListing.id.desc(),
                ),
            )
            .label("rn_trending"),
            func.row_number()
            .over(
                partition_by=CouponListing.is_featured,
                order_by=(deal_discount_expr.desc().nullslast(), CouponListing.id.desc()),
            )
            .label("rn_deal"),
        )
        .join(
            avail_sq,
            and_(
                avail_sq.c.inv_listing_id == CouponListing.id,
                avail_sq.c.inv_mode == expected_mode,
                avail_sq.c.avail_qty > 0,
            ),
        )
        .where(*_active_listing_window_filters(now))
        .cte("homepage_ranked")
    )

    stmt = (
        select(
            CouponListing,
            ranked.c.avail_qty,
            ranked.c.rn_new,
            ranked.c.rn_recent,
            ranked.c.rn_trending,
            ranked.c.rn_deal,
        )
        .join(ranked, ranked.c.id == CouponListing.id)
        .options(
            joinedload(CouponListing.brand),
            joinedload(CouponListing.category),
            joinedload(CouponListing.seller_profile),
        )
        .where(
            or_(
                ranked.c.rn_new <= 12,
                ranked.c.rn_recent <= 12,
                and_(ranked.c.is_trending.is_(True), ranked.c.rn_trending <= 12),
                and_(ranked.c.is_featured.is_(True), ranked.c.rn_deal <= 12),
            )
        )
    )
    rows = db.execute(stmt).all()

    cards_by_id: dict[int, ListingCardOut] = {}
    trending_entries: list[tuple[int, ListingCardOut]] = []
    new_entries: list[tuple[int, ListingCardOut]] = []
    deal_entries: list[tuple[int, ListingCardOut]] = []
    recent_entries: list[tuple[int, ListingCardOut]] = []

    for listing_row, avail_qty, rn_new, rn_recent, rn_trending, rn_deal in rows:
        card = cards_by_id.get(listing_row.id)
        if card is None:
            card = serialize_listing_card(
                listing_row,
                available_quantity=int(avail_qty or 0),
                wishlisted_ids=None,
            )
            cards_by_id[listing_row.id] = card
        if listing_row.is_trending and int(rn_trending) <= 12:
            trending_entries.append((int(rn_trending), card))
        if int(rn_new) <= 12:
            new_entries.append((int(rn_new), card))
        if listing_row.is_featured and int(rn_deal) <= 12:
            deal_entries.append((int(rn_deal), card))
        if int(rn_recent) <= 12:
            recent_entries.append((int(rn_recent), card))

    trending_entries.sort(key=lambda item: item[0])
    new_entries.sort(key=lambda item: item[0])
    deal_entries.sort(key=lambda item: item[0])
    recent_entries.sort(key=lambda item: item[0])

    return {
        "trending_offers": [c for _, c in trending_entries],
        "new_arrivals": [c for _, c in new_entries],
        "deal_of_the_day": [c for _, c in deal_entries],
        "recent_deals": [c for _, c in recent_entries],
    }


def get_homepage_data(db: Session, *, user: Optional[User] = None) -> HomepageResponse:
    cache_key = f"homepage:{_cache_scope_tag()}"

    def _load() -> HomepageResponse:
        banners = get_active_banners(db)
        hero_banners = [b for b in banners if b.banner_type == "HERO"]
        secondary_banners = [b for b in banners if b.banner_type == "SECONDARY"][:2]
        new_arrivals_banner = next(
            (b for b in banners if b.banner_type in ("NEW_ARRIVALS", "NEW_ARRALS")),
            None,
        )
        deal_banner = next((b for b in banners if b.banner_type == "DEAL_OF_THE_DAY"), None)
        trending_banner = next((b for b in banners if b.banner_type == "TRENDING"), None)

        departments = get_category_tree(db)
        featured_brands = get_brands(db, featured_only=True)
        sections = _load_homepage_sections(db)

        return HomepageResponse(
            hero_banners=hero_banners,
            secondary_banners=secondary_banners,
            new_arrivals_banner=new_arrivals_banner,
            deal_of_the_day_banner=deal_banner,
            recent_trends_banner=trending_banner,
            departments=departments,
            trending_offers=sections["trending_offers"],
            new_arrivals=sections["new_arrivals"],
            deal_of_the_day=sections["deal_of_the_day"],
            featured_brands=featured_brands,
            recent_deals=sections["recent_deals"],
        )

    base = marketplace_cache.get_or_load(cache_key, ttl_seconds=30.0, loader=_load)
    return _apply_wishlist_to_homepage(db, user, base)


def get_category_detail(
    db: Session,
    slug: str,
    *,
    user: Optional[User] = None,
    brand_slug: Optional[str] = None,
    coupon_type: Optional[str] = None,
    offer_format: Optional[str] = None,
    min_discount: Optional[int] = None,
    min_price: Optional[Decimal] = None,
    max_price: Optional[Decimal] = None,
    sort: str = "newest",
    page: int = 1,
    page_size: int = 12,
) -> CategoryDetailOut:
    cache_key = (
        f"cat_detail:{_cache_scope_tag()}:{slug}:{brand_slug}:{coupon_type}:"
        f"{offer_format}:{min_discount}:{min_price}:{max_price}:{sort}:{page}:{page_size}"
    )

    def _load() -> CategoryDetailOut:
        cat_summary, parent_summary, sub_summaries = _find_category_in_tree(
            get_category_tree(db), slug
        )
        if cat_summary is None:
            raise APIException(
                message="Category not found.", status_code=404, error_code="CATEGORY_NOT_FOUND"
            )

        breadcrumbs: list[CategorySummaryOut] = []
        if parent_summary is not None:
            breadcrumbs.append(parent_summary)
        breadcrumbs.append(cat_summary)

        cat_tree = CategoryTreeOut(**cat_summary.model_dump(), children=sub_summaries)

        relevant_cat_ids = {cat_summary.id, *[c.id for c in sub_summaries]}
        if cat_summary.parent_id:
            relevant_cat_ids.add(cat_summary.parent_id)
        brands = [b for b in get_brands(db) if b.primary_category_id in relevant_cat_ids]

        listings = _search_listings_base(
            db,
            resolved_category_ids=[cat_summary.id, *[c.id for c in sub_summaries]],
            brand_slug=brand_slug,
            coupon_type=coupon_type,
            offer_format=offer_format,
            min_discount=min_discount,
            min_price=min_price,
            max_price=max_price,
            sort=sort,
            page=page,
            page_size=page_size,
        )
        return CategoryDetailOut(
            category=cat_tree,
            breadcrumbs=breadcrumbs,
            subcategories=sub_summaries,
            brands=brands,
            listings=listings,
        )

    base = marketplace_cache.get_or_load(cache_key, ttl_seconds=30.0, loader=_load)
    if user is None or not base.listings.items:
        return base
    updated_listings = _apply_wishlist_to_search(db, user, base.listings)
    if updated_listings is base.listings:
        return base
    return base.model_copy(update={"listings": updated_listings})


def get_brand_detail(
    db: Session,
    slug: str,
    *,
    user: Optional[User] = None,
    category_slug: Optional[str] = None,
    coupon_type: Optional[str] = None,
    offer_format: Optional[str] = None,
    min_discount: Optional[int] = None,
    min_price: Optional[Decimal] = None,
    max_price: Optional[Decimal] = None,
    sort: str = "newest",
    page: int = 1,
    page_size: int = 12,
) -> BrandDetailOut:
    cache_key = (
        f"brand_detail:{_cache_scope_tag()}:{slug}:{category_slug}:{coupon_type}:"
        f"{offer_format}:{min_discount}:{min_price}:{max_price}:{sort}:{page}:{page_size}"
    )

    def _load() -> BrandDetailOut:
        brand_summary = next((b for b in get_brands(db) if b.slug == slug), None)
        if brand_summary is None:
            raise APIException(
                message="Brand not found.", status_code=404, error_code="BRAND_NOT_FOUND"
            )

        primary_cat = None
        if brand_summary.primary_category_id:
            for dept in get_category_tree(db):
                if dept.id == brand_summary.primary_category_id:
                    primary_cat = _to_category_summary(dept)
                    break
                for child in dept.children:
                    if child.id == brand_summary.primary_category_id:
                        primary_cat = _to_category_summary(child)
                        break
                if primary_cat is not None:
                    break

        products = get_catalog_products(db, brand_id=brand_summary.id)
        listings = _search_listings_base(
            db,
            resolved_brand_id=brand_summary.id,
            category_slug=category_slug,
            coupon_type=coupon_type,
            offer_format=offer_format,
            min_discount=min_discount,
            min_price=min_price,
            max_price=max_price,
            sort=sort,
            page=page,
            page_size=page_size,
        )
        return BrandDetailOut(
            brand=brand_summary,
            primary_category=primary_cat,
            products=products,
            listings=listings,
        )

    base = marketplace_cache.get_or_load(cache_key, ttl_seconds=30.0, loader=_load)
    if user is None or not base.listings.items:
        return base
    updated_listings = _apply_wishlist_to_search(db, user, base.listings)
    if updated_listings is base.listings:
        return base
    return base.model_copy(update={"listings": updated_listings})


def get_listing_detail(
    db: Session,
    slug: str,
    *,
    user: Optional[User] = None,
) -> ListingDetailOut:
    cache_key = f"listing_detail:{_cache_scope_tag()}:{slug}"

    def _load() -> ListingDetailOut:
        now = utcnow()
        avail_sq = _available_inventory_subquery(now)
        expected_mode = _expected_inventory_mode_expr()

        row = db.execute(
            select(CouponListing, func.coalesce(avail_sq.c.avail_qty, 0))
            .outerjoin(
                avail_sq,
                and_(
                    avail_sq.c.inv_listing_id == CouponListing.id,
                    avail_sq.c.inv_mode == expected_mode,
                ),
            )
            .options(
                joinedload(CouponListing.brand),
                joinedload(CouponListing.category),
                joinedload(CouponListing.catalog_product),
                joinedload(CouponListing.seller_profile),
            )
            .where(
                CouponListing.slug == slug,
                CouponListing.listing_status.in_(["ACTIVE", "SOLD_OUT"]),
            )
        ).first()

        if row is None:
            raise APIException(
                message="Coupon listing not found or unavailable.",
                status_code=404,
                error_code="LISTING_NOT_FOUND",
            )

        listing, available_qty_raw = row
        if ensure_utc(listing.expires_at) <= now:
            raise APIException(
                message="This coupon listing has expired.",
                status_code=404,
                error_code="LISTING_EXPIRED",
            )
        if listing.starts_at is not None and ensure_utc(listing.starts_at) > now:
            raise APIException(
                message="This coupon listing is scheduled for an upcoming release.",
                status_code=404,
                error_code="LISTING_NOT_STARTED",
            )

        available_qty = int(available_qty_raw or 0)
        if listing.is_sample_showcase and not settings.is_promo_entitlements_enabled():
            available_qty = 0

        base_card = serialize_listing_card(
            listing, available_quantity=available_qty, wishlisted_ids=None
        )

        related_rows = db.execute(
            select(CouponListing, avail_sq.c.avail_qty)
            .join(
                avail_sq,
                and_(
                    avail_sq.c.inv_listing_id == CouponListing.id,
                    avail_sq.c.inv_mode == expected_mode,
                    avail_sq.c.avail_qty > 0,
                ),
            )
            .options(
                joinedload(CouponListing.brand),
                joinedload(CouponListing.category),
                joinedload(CouponListing.seller_profile),
            )
            .where(
                *_active_listing_window_filters(now),
                CouponListing.id != listing.id,
                or_(
                    CouponListing.brand_id == listing.brand_id,
                    CouponListing.category_id == listing.category_id,
                ),
            )
            .order_by(CouponListing.published_at.desc().nullslast())
            .limit(4)
        ).all()

        related_cards = [
            serialize_listing_card(
                rel_listing, available_quantity=int(rel_qty or 0), wishlisted_ids=None
            )
            for rel_listing, rel_qty in related_rows
        ]

        return ListingDetailOut(
            **base_card.model_dump(),
            terms_and_conditions=listing.terms_and_conditions,
            usage_restrictions=listing.usage_restrictions,
            is_transferable_declared=listing.is_transferable_declared,
            listing_status=listing.listing_status,
            supporting_image_url=listing.supporting_image_url,
            product=(
                CatalogProductOut.model_validate(listing.catalog_product)
                if listing.catalog_product
                else None
            ),
            related_listings=related_cards,
        )

    detail = marketplace_cache.get_or_load(cache_key, ttl_seconds=30.0, loader=_load)
    if user is None:
        return detail
    all_ids = [detail.id, *[r.id for r in detail.related_listings]]
    wishlisted = get_wishlisted_listing_ids(db, user, all_ids)
    if not wishlisted:
        return detail
    return detail.model_copy(
        update={
            "is_wishlisted": detail.id in wishlisted,
            "related_listings": [
                r.model_copy(update={"is_wishlisted": True}) if r.id in wishlisted else r
                for r in detail.related_listings
            ],
        }
    )


def get_search_suggestions(db: Session, q: str) -> list[SearchSuggestionOut]:
    cleaned = q.strip()
    if len(cleaned) < 2:
        return []
    q_lower = cleaned.lower()
    cache_key = f"suggest:{_cache_scope_tag()}:{q_lower}"

    def _load() -> list[SearchSuggestionOut]:
        suggestions: list[SearchSuggestionOut] = []

        for b in get_brands(db):
            if q_lower in b.name.lower():
                suggestions.append(
                    SearchSuggestionOut(
                        kind="brand",
                        label=b.name,
                        subtitle="Brand",
                        href=f"/brands/{b.slug}",
                    )
                )
                if len(suggestions) >= 4:
                    break

        cat_matches = 0
        for dept in get_category_tree(db):
            for c in (dept, *dept.children):
                if q_lower in c.name.lower():
                    suggestions.append(
                        SearchSuggestionOut(
                            kind="category",
                            label=c.name,
                            subtitle="Category",
                            href=f"/categories/{c.slug}",
                        )
                    )
                    cat_matches += 1
                    if cat_matches >= 3:
                        break
            if cat_matches >= 3:
                break

        pattern = f"%{cleaned}%"
        now = utcnow()
        avail_sq = _available_inventory_subquery(now)
        expected_mode = _expected_inventory_mode_expr()
        listings = (
            db.execute(
                select(CouponListing)
                .join(
                    avail_sq,
                    and_(
                        avail_sq.c.inv_listing_id == CouponListing.id,
                        avail_sq.c.inv_mode == expected_mode,
                        avail_sq.c.avail_qty > 0,
                    ),
                )
                .options(joinedload(CouponListing.brand))
                .where(
                    *_active_listing_window_filters(now),
                    or_(
                        CouponListing.title.ilike(pattern),
                        CouponListing.short_description.ilike(pattern),
                    ),
                )
                .limit(4)
            )
            .scalars()
            .all()
        )
        for lst in listings:
            suggestions.append(
                SearchSuggestionOut(
                    kind="listing",
                    label=lst.title,
                    subtitle=lst.brand.name if lst.brand else "Offer",
                    href=f"/coupons/{lst.slug}",
                )
            )

        return suggestions[:10]

    return marketplace_cache.get_or_load(cache_key, ttl_seconds=45.0, loader=_load)


def get_user_wishlist(db: Session, user: User) -> list[WishlistItemOut]:
    rows = (
        db.execute(
            select(WishlistItem)
            .options(
                selectinload(WishlistItem.listing).selectinload(CouponListing.brand),
                selectinload(WishlistItem.listing).selectinload(CouponListing.category),
                selectinload(WishlistItem.listing).selectinload(CouponListing.seller_profile),
            )
            .where(WishlistItem.user_id == user.id)
            .order_by(WishlistItem.created_at.desc())
        )
        .scalars()
        .all()
    )

    listing_ids = [r.listing_id for r in rows if r.listing is not None]
    counts = get_available_counts(db, listing_ids)
    wish_ids = set(listing_ids)
    return [
        WishlistItemOut(
            id=r.id,
            listing=serialize_listing_card(
                r.listing,
                available_quantity=counts.get(r.listing_id, 0),
                wishlisted_ids=wish_ids,
            ),
            created_at=r.created_at,
        )
        for r in rows
        if r.listing is not None
    ]


def add_to_wishlist(db: Session, user: User, listing_id: int) -> WishlistItemOut:
    listing = db.execute(
        select(CouponListing)
        .options(
            selectinload(CouponListing.brand),
            selectinload(CouponListing.category),
            selectinload(CouponListing.seller_profile),
        )
        .where(CouponListing.id == listing_id)
    ).scalar_one_or_none()
    if listing is None:
        raise APIException(
            message="Coupon listing not found.", status_code=404, error_code="LISTING_NOT_FOUND"
        )

    existing = db.execute(
        select(WishlistItem).where(
            WishlistItem.user_id == user.id,
            WishlistItem.listing_id == listing_id,
        )
    ).scalar_one_or_none()
    if existing is None:
        existing = WishlistItem(user_id=user.id, listing_id=listing_id)
        db.add(existing)
        db.commit()
        db.refresh(existing)

    counts = get_available_counts(db, [listing_id])
    return WishlistItemOut(
        id=existing.id,
        listing=serialize_listing_card(
            listing,
            available_quantity=counts.get(listing_id, 0),
            wishlisted_ids={listing_id},
        ),
        created_at=existing.created_at,
    )


def remove_from_wishlist(db: Session, user: User, listing_id: int) -> None:
    existing = db.execute(
        select(WishlistItem).where(
            WishlistItem.user_id == user.id,
            WishlistItem.listing_id == listing_id,
        )
    ).scalar_one_or_none()
    if existing is not None:
        db.delete(existing)
        db.commit()


def list_user_notifications(db: Session, user: User) -> NotificationsListResponse:
    rows = (
        db.execute(
            select(UserNotification)
            .where(UserNotification.user_id == user.id)
            .order_by(UserNotification.created_at.desc())
            .limit(25)
        )
        .scalars()
        .all()
    )
    unread_count = sum(1 for row in rows if not row.is_read)
    return NotificationsListResponse(
        items=[NotificationOut.model_validate(r) for r in rows],
        unread_count=unread_count,
    )


def mark_notifications_read(db: Session, user: User) -> NotificationsListResponse:
    rows = (
        db.execute(
            select(UserNotification).where(
                UserNotification.user_id == user.id,
                UserNotification.is_read.is_(False),
            )
        )
        .scalars()
        .all()
    )
    for row in rows:
        row.is_read = True
    if rows:
        db.commit()
    return list_user_notifications(db, user)


def _serialize_entitlement(ent: PromoEntitlement, *, now=None) -> PromoEntitlementOut:
    ref_now = now or utcnow()
    effective_status = (
        "EXPIRED"
        if (ent.entitlement_status == "ISSUED" and ensure_utc(ent.expires_at) <= ref_now)
        else ent.entitlement_status
    )
    return PromoEntitlementOut(
        id=ent.id,
        listing_id=ent.listing_id,
        title=ent.title_snapshot,
        benefit_summary=ent.benefit_summary,
        code_hint=ent.code_hint,
        entitlement_code=decrypt_coupon_code(ent.entitlement_code_ciphertext),
        entitlement_status=effective_status,
        min_purchase_amount=ent.min_purchase_amount,
        expires_at=ent.expires_at,
        issued_at=ent.issued_at,
        redeemed_at=ent.redeemed_at,
        redemption_receipt_code=ent.redemption_receipt_code,
        redemption_order_reference=ent.redemption_order_reference,
    )


def list_buyer_coupons(
    db: Session, user: User, *, order_id: Optional[int] = None
) -> list[BuyerCouponEntryOut]:
    query = (
        select(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.listing),
            selectinload(Order.payment_records),
        )
        .where(Order.buyer_id == user.id, Order.order_status != "CANCELLED")
    )
    if order_id is not None:
        query = query.where(Order.id == order_id)
    rows = db.execute(query.order_by(Order.created_at.desc())).scalars().all()

    now = utcnow()
    settled_order_map: dict[int, tuple[bool, str, str]] = {}
    settled_item_ids: list[int] = []
    for order in rows:
        sorted_payments = sorted(
            order.payment_records,
            key=lambda p: (ensure_utc(p.created_at), p.id),
            reverse=True,
        )
        payment_status = sorted_payments[0].payment_status if sorted_payments else "PENDING"
        is_settled = order.order_status in ("PAID", "COMPLETED") and payment_status == "CAPTURED"
        release_status = "AVAILABLE_FOR_REDEMPTION" if is_settled else "SEALED_AWAITING_PAYMENT"
        settled_order_map[order.id] = (is_settled, payment_status, release_status)
        if is_settled:
            settled_item_ids.extend(item.id for item in order.items)

    sold_by_item: dict[int, list[CouponInventoryItem]] = {}
    ents_by_item: dict[int, list[PromoEntitlementOut]] = {}
    if settled_item_ids:
        sold_rows = (
            db.execute(
                select(CouponInventoryItem)
                .where(
                    CouponInventoryItem.order_item_id.in_(settled_item_ids),
                    CouponInventoryItem.inventory_status == "SOLD",
                )
                .order_by(CouponInventoryItem.id.asc())
            )
            .scalars()
            .all()
        )
        for u in sold_rows:
            if u.order_item_id is not None:
                sold_by_item.setdefault(u.order_item_id, []).append(u)

        ent_rows = (
            db.execute(
                select(PromoEntitlement)
                .where(
                    PromoEntitlement.order_item_id.in_(settled_item_ids),
                    PromoEntitlement.buyer_id == user.id,
                )
                .order_by(PromoEntitlement.id.asc())
            )
            .scalars()
            .all()
        )
        for ent in ent_rows:
            ents_by_item.setdefault(ent.order_item_id, []).append(
                _serialize_entitlement(ent, now=now)
            )

    entries: list[BuyerCouponEntryOut] = []
    for order in rows:
        is_settled, payment_status, release_status = settled_order_map[order.id]
        for item in order.items:
            sold_units = sold_by_item.get(item.id, []) if is_settled else []
            entitlements = ents_by_item.get(item.id, []) if is_settled else []
            revealed_codes = (
                [decrypt_coupon_code(unit.code_ciphertext) for unit in sold_units]
                if is_settled
                else []
            )
            lst = item.listing
            is_entitlement_fulfillment = bool(
                getattr(order, "order_mode", "REAL") == "INTERNAL_ENTITLEMENT"
                or any(
                    getattr(u, "inventory_mode", "REAL") == "INTERNAL_ENTITLEMENT"
                    for u in sold_units
                )
                or (
                    lst is not None
                    and (
                        getattr(lst, "fulfillment_method", None) == "PROMO_ENTITLEMENT"
                        or bool(lst.is_sample_showcase)
                    )
                )
                or entitlements
            )
            fulfillment_method = (
                "PROMO_ENTITLEMENT" if is_entitlement_fulfillment else "ENCRYPTED_CODE_VAULT"
            )
            entries.append(
                BuyerCouponEntryOut(
                    order_id=order.id,
                    order_number=order.order_number,
                    order_status=order.order_status,
                    payment_status=payment_status,
                    fulfillment_method=fulfillment_method,
                    listing_title=item.listing_title_snapshot,
                    brand_name=item.brand_name_snapshot,
                    offer_format=lst.offer_format if lst else None,
                    min_purchase_amount=lst.min_purchase_amount if lst else None,
                    expires_at=lst.expires_at if lst else None,
                    redemption_instructions=(
                        (lst.redemption_instructions or lst.terms_and_conditions)
                        if (is_settled and lst is not None)
                        else None
                    ),
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                    code_release_status=release_status,
                    revealed_codes=revealed_codes,
                    entitlements=entitlements,
                    created_at=order.created_at,
                )
            )
    return entries


def redeem_buyer_entitlement(
    db: Session,
    user: User,
    *,
    entitlement_id: int,
    payload: RedeemEntitlementRequest,
) -> PromoEntitlementOut:
    ent = db.execute(
        select(PromoEntitlement).where(PromoEntitlement.id == entitlement_id).with_for_update()
    ).scalar_one_or_none()
    if ent is None:
        raise APIException(
            message="Promotional entitlement not found.",
            status_code=404,
            error_code="ENTITLEMENT_NOT_FOUND",
        )
    if ent.buyer_id != user.id:
        raise APIException(
            message="You do not have permission to redeem this promotional entitlement.",
            status_code=403,
            error_code="FORBIDDEN",
        )

    order = db.execute(
        select(Order).options(selectinload(Order.payment_records)).where(Order.id == ent.order_id)
    ).scalar_one_or_none()
    has_captured_payment = bool(
        order is not None
        and order.order_status in ("PAID", "COMPLETED")
        and any(p.payment_status == "CAPTURED" for p in order.payment_records)
    )
    if not has_captured_payment:
        raise APIException(
            message=(
                "Payment for this order must be captured before the promotional entitlement "
                "can be redeemed."
            ),
            status_code=409,
            error_code="ENTITLEMENT_NOT_SETTLED",
        )

    now = utcnow()
    if ent.entitlement_status == "REDEEMED":
        raise APIException(
            message="This promotional entitlement has already been redeemed.",
            status_code=409,
            error_code="ENTITLEMENT_ALREADY_REDEEMED",
        )
    if ent.entitlement_status == "CANCELLED":
        raise APIException(
            message="This promotional entitlement has been cancelled.",
            status_code=409,
            error_code="ENTITLEMENT_CANCELLED",
        )
    if ent.entitlement_status == "EXPIRED" or ensure_utc(ent.expires_at) <= now:
        if ent.entitlement_status == "ISSUED":
            ent.entitlement_status = "EXPIRED"
            db.commit()
        raise APIException(
            message="This promotional entitlement has expired.",
            status_code=409,
            error_code="ENTITLEMENT_EXPIRED",
        )

    if ent.min_purchase_amount is not None and ent.min_purchase_amount > 0:
        if payload.purchase_amount is None or payload.purchase_amount < ent.min_purchase_amount:
            raise APIException(
                message=(
                    f"Minimum qualifying order value of ₹{ent.min_purchase_amount:.2f} "
                    "is required to redeem this promotional entitlement."
                ),
                status_code=400,
                error_code="MIN_PURCHASE_NOT_MET",
            )

    receipt_code = f"CM-RCPT-{now.strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}"
    cleaned_reference = (
        payload.reference.strip() if payload.reference and payload.reference.strip() else None
    )
    ent.entitlement_status = "REDEEMED"
    ent.redeemed_at = now
    ent.redemption_receipt_code = receipt_code
    ent.redemption_order_reference = cleaned_reference
    db.add(
        UserNotification(
            user_id=user.id,
            notification_type="ENTITLEMENT_REDEEMED",
            title="Promotional Entitlement Redeemed",
            body=(f"{ent.title_snapshot} was redeemed on CouponMart " f"(Receipt {receipt_code})."),
            link_url="/dashboard/coupons",
        )
    )
    db.commit()
    db.refresh(ent)
    return _serialize_entitlement(ent, now=now)
