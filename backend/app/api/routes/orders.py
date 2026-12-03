from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_client_ip, get_user_agent, require_permissions
from app.core.permissions import Permission
from app.db.session import get_db
from app.models.user import User
from app.schemas.commerce import CelebrationAckRequest, OrderOut
from app.services import order_service

router = APIRouter()


@router.get("", response_model=list[OrderOut], status_code=status.HTTP_200_OK)
def list_orders(
    current_user: User = Depends(require_permissions(Permission.CART_CHECKOUT)),
    db: Session = Depends(get_db),
):
    return order_service.list_buyer_orders(db, current_user)


@router.get("/{order_id}", response_model=OrderOut, status_code=status.HTTP_200_OK)
def read_order_detail(
    order_id: int,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.CART_CHECKOUT)),
    db: Session = Depends(get_db),
):
    return order_service.get_buyer_order(
        db,
        current_user,
        order_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )


@router.post(
    "/{order_id}/celebration/acknowledge",
    response_model=OrderOut,
    status_code=status.HTTP_200_OK,
)
def acknowledge_order_celebration(
    order_id: int,
    request: Request,
    payload: CelebrationAckRequest = CelebrationAckRequest(),
    current_user: User = Depends(require_permissions(Permission.CART_CHECKOUT)),
    db: Session = Depends(get_db),
):
    return order_service.acknowledge_order_celebration(
        db,
        current_user,
        order_id,
        phase=payload.phase,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )


@router.post("/{order_id}/cancel", response_model=OrderOut, status_code=status.HTTP_200_OK)
def cancel_order(
    order_id: int,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.CART_CHECKOUT)),
    db: Session = Depends(get_db),
):
    return order_service.cancel_buyer_order(
        db,
        user=current_user,
        order_id=order_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
