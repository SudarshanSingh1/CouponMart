from fastapi import APIRouter

from app.api.routes import auth, cart, dashboard, marketplace, orders, payments, seller, users

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
api_router.include_router(marketplace.router, prefix="/marketplace", tags=["marketplace"])
api_router.include_router(cart.router, prefix="/cart", tags=["cart"])
api_router.include_router(seller.router, prefix="/seller", tags=["seller"])
api_router.include_router(orders.router, prefix="/orders", tags=["orders"])
api_router.include_router(payments.router, prefix="/payments", tags=["payments"])
