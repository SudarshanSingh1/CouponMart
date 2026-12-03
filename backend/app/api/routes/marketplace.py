from decimal import Decimal
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_optional_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.marketplace import (
    BannerOut,
    BrandDetailOut,
    BrandSummaryOut,
    CatalogProductOut,
    CategoryDetailOut,
    CategoryTreeOut,
    HomepageResponse,
    ListingDetailOut,
    ListingSearchResponse,
    OfferFormatType,
    SearchSuggestionOut,
)
from app.services import marketplace_service

router = APIRouter()


def _apply_public_cache_headers(
    response: Response,
    *,
    current_user: Optional[User] = None,
    max_age: int = 15,
    stale_while_revalidate: int = 45,
) -> None:
    response.headers["Vary"] = "Authorization"
    if current_user is not None:
        response.headers["Cache-Control"] = "private, no-store"
    else:
        response.headers["Cache-Control"] = (
            f"public, max-age={max_age}, stale-while-revalidate={stale_while_revalidate}"
        )


@router.get("/homepage", response_model=HomepageResponse, status_code=status.HTTP_200_OK)
def read_homepage(
    response: Response,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    _apply_public_cache_headers(
        response, current_user=current_user, max_age=20, stale_while_revalidate=60
    )
    return marketplace_service.get_homepage_data(db, user=current_user)


@router.get("/banners", response_model=list[BannerOut], status_code=status.HTTP_200_OK)
def read_banners(
    response: Response,
    banner_type: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    _apply_public_cache_headers(response, max_age=60, stale_while_revalidate=120)
    return marketplace_service.get_active_banners(db, banner_type=banner_type)


@router.get("/categories", response_model=list[CategoryTreeOut], status_code=status.HTTP_200_OK)
def read_categories(response: Response, db: Session = Depends(get_db)):
    _apply_public_cache_headers(response, max_age=60, stale_while_revalidate=120)
    return marketplace_service.get_category_tree(db)


@router.get("/categories/{slug}", response_model=CategoryDetailOut, status_code=status.HTTP_200_OK)
def read_category_detail(
    slug: str,
    response: Response,
    brand: Optional[str] = Query(default=None),
    coupon_type: Optional[
        Literal["GIFT_CARD", "DISCOUNT_CODE", "SUBSCRIPTION_CODE", "CASHBACK_VOUCHER"]
    ] = None,
    offer_format: Optional[OfferFormatType] = None,
    min_discount: Optional[int] = Query(default=None, ge=1, le=99),
    min_price: Optional[Decimal] = Query(default=None, ge=0),
    max_price: Optional[Decimal] = Query(default=None, ge=0),
    sort: Literal["newest", "price_asc", "price_desc", "discount_desc", "expiring_soon"] = "newest",
    page: int = Query(default=1, ge=1, le=200),
    page_size: int = Query(default=12, ge=1, le=48),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    _apply_public_cache_headers(response, current_user=current_user)
    return marketplace_service.get_category_detail(
        db,
        slug,
        user=current_user,
        brand_slug=brand,
        coupon_type=coupon_type,
        offer_format=offer_format,
        min_discount=min_discount,
        min_price=min_price,
        max_price=max_price,
        sort=sort,
        page=page,
        page_size=page_size,
    )


@router.get("/brands", response_model=list[BrandSummaryOut], status_code=status.HTTP_200_OK)
def read_brands(
    response: Response,
    featured: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    _apply_public_cache_headers(response, max_age=60, stale_while_revalidate=120)
    return marketplace_service.get_brands(db, featured_only=featured)


@router.get("/brands/{slug}", response_model=BrandDetailOut, status_code=status.HTTP_200_OK)
def read_brand_detail(
    slug: str,
    response: Response,
    category: Optional[str] = Query(default=None),
    coupon_type: Optional[
        Literal["GIFT_CARD", "DISCOUNT_CODE", "SUBSCRIPTION_CODE", "CASHBACK_VOUCHER"]
    ] = None,
    offer_format: Optional[OfferFormatType] = None,
    min_discount: Optional[int] = Query(default=None, ge=1, le=99),
    min_price: Optional[Decimal] = Query(default=None, ge=0),
    max_price: Optional[Decimal] = Query(default=None, ge=0),
    sort: Literal["newest", "price_asc", "price_desc", "discount_desc", "expiring_soon"] = "newest",
    page: int = Query(default=1, ge=1, le=200),
    page_size: int = Query(default=12, ge=1, le=48),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    _apply_public_cache_headers(response, current_user=current_user)
    return marketplace_service.get_brand_detail(
        db,
        slug,
        user=current_user,
        category_slug=category,
        coupon_type=coupon_type,
        offer_format=offer_format,
        min_discount=min_discount,
        min_price=min_price,
        max_price=max_price,
        sort=sort,
        page=page,
        page_size=page_size,
    )


@router.get("/products", response_model=list[CatalogProductOut], status_code=status.HTTP_200_OK)
def read_catalog_products(
    response: Response,
    brand_id: Optional[int] = Query(default=None, ge=1),
    category_id: Optional[int] = Query(default=None, ge=1),
    db: Session = Depends(get_db),
):
    _apply_public_cache_headers(response, max_age=60, stale_while_revalidate=120)
    return marketplace_service.get_catalog_products(db, brand_id=brand_id, category_id=category_id)


@router.get("/listings", response_model=ListingSearchResponse, status_code=status.HTTP_200_OK)
def search_listings(
    response: Response,
    q: Optional[str] = Query(default=None, max_length=120),
    category: Optional[str] = Query(default=None),
    brand: Optional[str] = Query(default=None),
    filter: Optional[Literal["trending", "recent", "new_arrivals", "deal_of_the_day"]] = None,
    coupon_type: Optional[
        Literal["GIFT_CARD", "DISCOUNT_CODE", "SUBSCRIPTION_CODE", "CASHBACK_VOUCHER"]
    ] = None,
    offer_format: Optional[OfferFormatType] = None,
    min_discount: Optional[int] = Query(default=None, ge=1, le=99),
    min_price: Optional[Decimal] = Query(default=None, ge=0),
    max_price: Optional[Decimal] = Query(default=None, ge=0),
    sort: Literal["newest", "price_asc", "price_desc", "discount_desc", "expiring_soon"] = "newest",
    page: int = Query(default=1, ge=1, le=200),
    page_size: int = Query(default=12, ge=1, le=48),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    _apply_public_cache_headers(response, current_user=current_user)
    return marketplace_service.search_listings(
        db,
        user=current_user,
        q=q,
        category_slug=category,
        brand_slug=brand,
        offer_filter=filter,
        coupon_type=coupon_type,
        offer_format=offer_format,
        min_discount=min_discount,
        min_price=min_price,
        max_price=max_price,
        sort=sort,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/search/suggestions",
    response_model=list[SearchSuggestionOut],
    status_code=status.HTTP_200_OK,
)
def read_search_suggestions(
    response: Response,
    q: str = Query(..., min_length=1, max_length=120),
    db: Session = Depends(get_db),
):
    _apply_public_cache_headers(response, max_age=30, stale_while_revalidate=60)
    return marketplace_service.get_search_suggestions(db, q)


@router.get("/listings/{slug}", response_model=ListingDetailOut, status_code=status.HTTP_200_OK)
def read_listing_detail(
    slug: str,
    response: Response,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    _apply_public_cache_headers(response, current_user=current_user)
    return marketplace_service.get_listing_detail(db, slug, user=current_user)
