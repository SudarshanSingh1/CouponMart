from typing import Optional

from fastapi import APIRouter, Depends, Header, Request, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_client_ip, get_user_agent, require_permissions
from app.core.permissions import Permission
from app.db.session import get_db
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
from app.services import payment_service

router = APIRouter()


@router.get("/config", response_model=PaymentConfigOut, status_code=status.HTTP_200_OK)
def read_payment_config():
    return payment_service.get_payment_config()


@router.post(
    "/razorpay/create-order",
    response_model=RazorpayCheckoutOrderOut,
    status_code=status.HTTP_201_CREATED,
)
def create_razorpay_order(
    payload: RazorpayCreateOrderRequest,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.CART_CHECKOUT)),
    db: Session = Depends(get_db),
):
    return payment_service.create_razorpay_order_for_user(
        db,
        user=current_user,
        payload=payload,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )


@router.post(
    "/razorpay/verify",
    response_model=OrderOut,
    status_code=status.HTTP_200_OK,
)
def verify_razorpay_payment(
    payload: RazorpayVerifyPaymentRequest,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.CART_CHECKOUT)),
    db: Session = Depends(get_db),
):
    return payment_service.verify_razorpay_payment(
        db,
        user=current_user,
        payload=payload,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )


@router.post(
    "/razorpay/fail",
    response_model=OrderOut,
    status_code=status.HTTP_200_OK,
)
def record_razorpay_failure(
    payload: RazorpayFailureRequest,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.CART_CHECKOUT)),
    db: Session = Depends(get_db),
):
    return payment_service.record_razorpay_failure(
        db,
        user=current_user,
        payload=payload,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )


@router.post(
    "/razorpay/webhook",
    response_model=WebhookAckOut,
    status_code=status.HTTP_200_OK,
)
async def handle_razorpay_webhook(
    request: Request,
    x_razorpay_signature: Optional[str] = Header(default=None, alias="X-Razorpay-Signature"),
    x_razorpay_event_id: Optional[str] = Header(default=None, alias="X-Razorpay-Event-Id"),
    db: Session = Depends(get_db),
):
    raw_body = await request.body()
    return payment_service.process_razorpay_webhook(
        db,
        raw_body=raw_body,
        signature=x_razorpay_signature,
        event_id=x_razorpay_event_id,
        ip_address=get_client_ip(request),
    )
