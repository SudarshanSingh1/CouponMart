from typing import Optional

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies.auth import (
    get_client_ip,
    get_current_user,
    get_user_agent,
    require_permissions,
)
from app.core.exceptions import APIException
from app.core.permissions import Permission, RoleName
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import MessageResponse, ProfileUpdateRequest, UserOut
from app.schemas.commerce import (
    BuyerCouponEntryOut,
    PromoEntitlementOut,
    RedeemEntitlementRequest,
)
from app.schemas.marketplace import NotificationsListResponse, WishlistItemOut
from app.services import auth_service, marketplace_service
from app.services.audit_service import record_auth_audit_event

router = APIRouter()


@router.get("/me", response_model=UserOut, status_code=status.HTTP_200_OK)
def read_current_user_profile(
    current_user: User = Depends(require_permissions(Permission.PROFILE_READ)),
):
    return auth_service.serialize_user(current_user)


@router.patch("/me", response_model=UserOut, status_code=status.HTTP_200_OK)
def update_current_user_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(require_permissions(Permission.PROFILE_UPDATE)),
    db: Session = Depends(get_db),
):
    return auth_service.update_user_profile(db, user=current_user, payload=payload)


@router.get("/me/wishlist", response_model=list[WishlistItemOut], status_code=status.HTTP_200_OK)
def read_wishlist(
    current_user: User = Depends(require_permissions(Permission.WISHLIST_MANAGE)),
    db: Session = Depends(get_db),
):
    return marketplace_service.get_user_wishlist(db, current_user)


@router.post(
    "/me/wishlist/{listing_id}",
    response_model=WishlistItemOut,
    status_code=status.HTTP_200_OK,
)
def add_wishlist_item(
    listing_id: int,
    current_user: User = Depends(require_permissions(Permission.WISHLIST_MANAGE)),
    db: Session = Depends(get_db),
):
    return marketplace_service.add_to_wishlist(db, current_user, listing_id)


@router.delete(
    "/me/wishlist/{listing_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def remove_wishlist_item(
    listing_id: int,
    current_user: User = Depends(require_permissions(Permission.WISHLIST_MANAGE)),
    db: Session = Depends(get_db),
):
    marketplace_service.remove_from_wishlist(db, current_user, listing_id)
    return MessageResponse(message="Removed from wishlist.")


@router.get(
    "/me/notifications",
    response_model=NotificationsListResponse,
    status_code=status.HTTP_200_OK,
)
def read_notifications(
    current_user: User = Depends(require_permissions(Permission.PROFILE_READ)),
    db: Session = Depends(get_db),
):
    return marketplace_service.list_user_notifications(db, current_user)


@router.post(
    "/me/notifications/read",
    response_model=NotificationsListResponse,
    status_code=status.HTTP_200_OK,
)
def mark_all_notifications_read(
    current_user: User = Depends(require_permissions(Permission.PROFILE_READ)),
    db: Session = Depends(get_db),
):
    return marketplace_service.mark_notifications_read(db, current_user)


@router.get(
    "/me/coupons",
    response_model=list[BuyerCouponEntryOut],
    status_code=status.HTTP_200_OK,
)
def read_buyer_coupons(
    order_id: Optional[int] = Query(default=None, ge=1),
    current_user: User = Depends(require_permissions(Permission.BUYER_ACCESS)),
    db: Session = Depends(get_db),
):
    return marketplace_service.list_buyer_coupons(db, current_user, order_id=order_id)


@router.post(
    "/me/entitlements/{entitlement_id}/redeem",
    response_model=PromoEntitlementOut,
    status_code=status.HTTP_200_OK,
)
def redeem_buyer_entitlement(
    entitlement_id: int,
    payload: RedeemEntitlementRequest,
    current_user: User = Depends(require_permissions(Permission.BUYER_ACCESS)),
    db: Session = Depends(get_db),
):
    return marketplace_service.redeem_buyer_entitlement(
        db,
        current_user,
        entitlement_id=entitlement_id,
        payload=payload,
    )


@router.get("/{user_id}", response_model=UserOut, status_code=status.HTTP_200_OK)
def read_user_by_id(
    user_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    roles = set(current_user.role_names)
    is_admin = RoleName.ADMIN.value in roles or RoleName.SUPER_ADMIN.value in roles
    if current_user.id != user_id and not is_admin:
        record_auth_audit_event(
            db,
            event_type="AUTHORIZATION_DENIED",
            outcome="DENIED",
            user_id=current_user.id,
            email=current_user.email,
            ip_address=get_client_ip(request),
            user_agent=get_user_agent(request),
            details={"target_user_id": user_id, "reason": "resource_ownership_violation"},
            commit=True,
        )
        raise APIException(
            message="You do not have permission to view this user profile.",
            status_code=403,
            error_code="FORBIDDEN",
        )

    target = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
    if target is None:
        raise APIException(
            message="User not found.",
            status_code=404,
            error_code="USER_NOT_FOUND",
        )
    return auth_service.serialize_user(target)
