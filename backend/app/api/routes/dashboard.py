from fastapi import APIRouter, Depends, status

from app.api.dependencies.auth import require_permissions
from app.core.permissions import Permission
from app.models.user import User
from app.schemas.auth import DashboardPanelResponse
from app.services.auth_service import serialize_user

router = APIRouter()


@router.get("/buyer", response_model=DashboardPanelResponse, status_code=status.HTTP_200_OK)
def buyer_dashboard(
    current_user: User = Depends(require_permissions(Permission.BUYER_ACCESS)),
):
    return DashboardPanelResponse(
        panel="BUYER",
        authorized=True,
        message="Buyer account access verified.",
        user=serialize_user(current_user),
    )


@router.get("/seller", response_model=DashboardPanelResponse, status_code=status.HTTP_200_OK)
def seller_dashboard(
    current_user: User = Depends(require_permissions(Permission.SELLER_ACCESS)),
):
    return DashboardPanelResponse(
        panel="SELLER",
        authorized=True,
        message="Seller panel access verified.",
        user=serialize_user(current_user),
    )


@router.get("/admin", response_model=DashboardPanelResponse, status_code=status.HTTP_200_OK)
def admin_dashboard(
    current_user: User = Depends(require_permissions(Permission.ADMIN_ACCESS)),
):
    return DashboardPanelResponse(
        panel="ADMIN",
        authorized=True,
        message="Admin panel access verified.",
        user=serialize_user(current_user),
    )


@router.get("/super-admin", response_model=DashboardPanelResponse, status_code=status.HTTP_200_OK)
def super_admin_dashboard(
    current_user: User = Depends(require_permissions(Permission.SUPER_ADMIN_ACCESS)),
):
    return DashboardPanelResponse(
        panel="SUPER_ADMIN",
        authorized=True,
        message="Super Admin panel access verified.",
        user=serialize_user(current_user),
    )
