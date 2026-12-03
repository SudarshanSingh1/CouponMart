from typing import Optional

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import (
    get_current_user,
    get_optional_current_user,
    validate_cookie_csrf,
)
from app.core.config import settings
from app.db.session import get_db
from app.models.user import User
from app.schemas.commerce import (
    CartItemAddRequest,
    CartItemUpdateRequest,
    CartMergeResponse,
    CartOut,
)
from app.services import cart_service

router = APIRouter()


def _guest_cart_cookie_path() -> str:
    return settings.API_V1_STR


_CART_HINT_COOKIE_NAME = "cm_has_cart"


def _set_guest_cart_cookie(response: Response, raw_token: str) -> None:
    max_age = settings.GUEST_CART_EXPIRE_DAYS * 86400
    response.set_cookie(
        key=settings.GUEST_CART_COOKIE_NAME,
        value=raw_token,
        max_age=max_age,
        httponly=True,
        secure=bool(settings.COOKIE_SECURE),
        samesite=settings.COOKIE_SAMESITE,
        path=_guest_cart_cookie_path(),
        domain=settings.COOKIE_DOMAIN or None,
    )
    response.set_cookie(
        key=_CART_HINT_COOKIE_NAME,
        value="1",
        max_age=max_age,
        httponly=False,
        secure=bool(settings.COOKIE_SECURE),
        samesite=settings.COOKIE_SAMESITE,
        path="/",
        domain=settings.COOKIE_DOMAIN or None,
    )


def _clear_guest_cart_cookie(response: Response) -> None:
    response.delete_cookie(
        key=settings.GUEST_CART_COOKIE_NAME,
        httponly=True,
        secure=bool(settings.COOKIE_SECURE),
        samesite=settings.COOKIE_SAMESITE,
        path=_guest_cart_cookie_path(),
        domain=settings.COOKIE_DOMAIN or None,
    )
    response.delete_cookie(
        key=_CART_HINT_COOKIE_NAME,
        httponly=False,
        secure=bool(settings.COOKIE_SECURE),
        samesite=settings.COOKIE_SAMESITE,
        path="/",
        domain=settings.COOKIE_DOMAIN or None,
    )


@router.get("", response_model=CartOut, status_code=status.HTTP_200_OK)
def read_cart(
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    raw_guest_token = request.cookies.get(settings.GUEST_CART_COOKIE_NAME)
    return cart_service.get_current_cart(db, user=current_user, raw_guest_token=raw_guest_token)


@router.post("/items", response_model=CartOut, status_code=status.HTTP_200_OK)
def add_cart_item(
    payload: CartItemAddRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    validate_cookie_csrf(request)
    raw_guest_token = request.cookies.get(settings.GUEST_CART_COOKIE_NAME)
    cart_out, new_guest_token = cart_service.add_item_to_cart(
        db,
        user=current_user,
        raw_guest_token=raw_guest_token,
        listing_id=payload.listing_id,
        quantity=payload.quantity,
    )
    if new_guest_token:
        _set_guest_cart_cookie(response, new_guest_token)
    return cart_out


@router.patch("/items/{item_id}", response_model=CartOut, status_code=status.HTTP_200_OK)
def update_cart_item(
    item_id: int,
    payload: CartItemUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    validate_cookie_csrf(request)
    raw_guest_token = request.cookies.get(settings.GUEST_CART_COOKIE_NAME)
    return cart_service.update_cart_item(
        db,
        user=current_user,
        raw_guest_token=raw_guest_token,
        item_id=item_id,
        quantity=payload.quantity,
    )


@router.delete("/items/{item_id}", response_model=CartOut, status_code=status.HTTP_200_OK)
def delete_cart_item(
    item_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    validate_cookie_csrf(request)
    raw_guest_token = request.cookies.get(settings.GUEST_CART_COOKIE_NAME)
    return cart_service.remove_cart_item(
        db,
        user=current_user,
        raw_guest_token=raw_guest_token,
        item_id=item_id,
    )


@router.post("/merge", response_model=CartMergeResponse, status_code=status.HTTP_200_OK)
def merge_guest_cart(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    validate_cookie_csrf(request)
    raw_guest_token = request.cookies.get(settings.GUEST_CART_COOKIE_NAME)
    result = cart_service.merge_guest_cart_into_user(
        db,
        user=current_user,
        raw_guest_token=raw_guest_token,
    )
    if raw_guest_token:
        _clear_guest_cart_cookie(response)
    return result
