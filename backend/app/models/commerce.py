from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import relationship

from app.db.base_class import Base
from app.utils.datetime_utils import utcnow


class Cart(Base):
    __tablename__ = "carts"

    id = Column(String(36), primary_key=True, index=True)
    cart_scope = Column(String(16), nullable=False, default="GUEST", server_default="GUEST")
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    guest_token_hash = Column(String(128), unique=True, nullable=True, index=True)
    status = Column(
        String(24),
        nullable=False,
        default="ACTIVE",
        server_default="ACTIVE",
        index=True,
    )
    expires_at = Column(DateTime(timezone=True), nullable=True, index=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
    )

    items = relationship(
        "CartItem",
        back_populates="cart",
        cascade="all, delete-orphan",
        order_by="CartItem.added_at",
    )

    __table_args__ = (
        CheckConstraint("cart_scope IN ('GUEST', 'USER')", name="ck_carts_scope_valid"),
        CheckConstraint(
            "status IN ('ACTIVE', 'CONVERTED', 'ABANDONED')",
            name="ck_carts_status_valid",
        ),
        Index("ix_carts_user_status", "user_id", "status"),
    )


class CartItem(Base):
    __tablename__ = "cart_items"

    id = Column(Integer, primary_key=True, index=True)
    cart_id = Column(
        String(36),
        ForeignKey("carts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    listing_id = Column(
        Integer,
        ForeignKey("coupon_listings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    quantity = Column(Integer, nullable=False, default=1, server_default="1")
    unit_price_snapshot = Column(Numeric(10, 2), nullable=False)
    added_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
    )

    cart = relationship("Cart", back_populates="items")
    listing = relationship("CouponListing")

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_cart_items_quantity_positive"),
        UniqueConstraint("cart_id", "listing_id", name="uq_cart_items_cart_listing"),
    )


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_number = Column(String(32), unique=True, index=True, nullable=False)
    buyer_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    order_status = Column(
        String(32),
        nullable=False,
        default="PENDING_PAYMENT",
        server_default="PENDING_PAYMENT",
        index=True,
    )
    order_mode = Column(
        String(32),
        nullable=False,
        default="REAL",
        server_default="REAL",
        index=True,
    )
    currency = Column(String(8), nullable=False, default="INR", server_default="INR")
    subtotal_amount = Column(Numeric(10, 2), nullable=False)
    platform_fee_amount = Column(Numeric(10, 2), nullable=False, default=0, server_default="0")
    total_amount = Column(Numeric(10, 2), nullable=False)
    idempotency_key = Column(String(64), nullable=False)
    notes = Column(Text, nullable=True)
    reservation_expires_at = Column(DateTime(timezone=True), nullable=True, index=True)
    paid_at = Column(DateTime(timezone=True), nullable=True)
    celebration_seen_at = Column(DateTime(timezone=True), nullable=True)
    celebration_completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
    )

    buyer = relationship("User")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    payment_records = relationship(
        "PaymentRecord",
        back_populates="order",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        CheckConstraint(
            "order_mode IN ('INTERNAL_ENTITLEMENT', 'REAL')",
            name="ck_orders_mode_valid",
        ),
        CheckConstraint(
            "order_status IN ('PENDING_PAYMENT', 'PAID', 'PROCESSING', 'COMPLETED', "
            "'CANCELLED', 'PAYMENT_FAILED', 'REFUNDED', 'DISPUTED')",
            name="ck_orders_status_valid",
        ),
        UniqueConstraint("buyer_id", "idempotency_key", name="uq_orders_buyer_idempotency_key"),
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(
        Integer,
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    listing_id = Column(
        Integer,
        ForeignKey("coupon_listings.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    seller_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    listing_title_snapshot = Column(String(160), nullable=False)
    brand_name_snapshot = Column(String(100), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(10, 2), nullable=False)
    line_total = Column(Numeric(10, 2), nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )

    order = relationship("Order", back_populates="items")
    listing = relationship("CouponListing")

    __table_args__ = (CheckConstraint("quantity > 0", name="ck_order_items_quantity_positive"),)


class PaymentRecord(Base):
    __tablename__ = "payment_records"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(
        Integer,
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = Column(
        Integer,
        ForeignKey("users.id", name="fk_payment_records_user_id_users", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    provider = Column(String(32), nullable=False, default="razorpay", server_default="razorpay")
    provider_order_id = Column(String(128), unique=True, index=True, nullable=True)
    provider_payment_id = Column(String(128), nullable=True)
    provider_signature_verified = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )
    payment_status = Column(
        String(40),
        nullable=False,
        default="CREATED",
        server_default="CREATED",
        index=True,
    )
    amount = Column(Numeric(10, 2), nullable=False)
    amount_subunits = Column(Integer, nullable=False, default=0, server_default="0")
    currency = Column(String(8), nullable=False, default="INR", server_default="INR")
    idempotency_key = Column(String(64), nullable=True, index=True)
    status_reason = Column(String(255), nullable=True)
    failure_code = Column(String(64), nullable=True)
    failure_description = Column(String(255), nullable=True)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    captured_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
    )

    order = relationship("Order", back_populates="payment_records")
    user = relationship("User")

    __table_args__ = (
        CheckConstraint(
            "payment_status IN ('CREATED', 'PENDING', 'AUTHORIZED', 'CAPTURED', "
            "'FAILED', 'CANCELLED', 'REFUNDED', 'PARTIALLY_REFUNDED')",
            name="ck_payment_records_status_valid",
        ),
        Index(
            "uq_payment_records_provider_payment_id",
            "provider_payment_id",
            unique=True,
            postgresql_where=text("provider_payment_id IS NOT NULL"),
            sqlite_where=text("provider_payment_id IS NOT NULL"),
        ),
    )


class PaymentWebhookEvent(Base):
    __tablename__ = "payment_webhook_events"

    id = Column(Integer, primary_key=True, index=True)
    provider = Column(String(32), nullable=False, default="razorpay", server_default="razorpay")
    event_dedupe_key = Column(String(128), unique=True, nullable=False, index=True)
    provider_event_id = Column(String(128), nullable=True, index=True)
    event_type = Column(String(64), nullable=False, index=True)
    provider_order_id = Column(String(128), nullable=True, index=True)
    provider_payment_id = Column(String(128), nullable=True, index=True)
    signature_valid = Column(Boolean, nullable=False, default=False, server_default="false")
    processing_status = Column(
        String(32), nullable=False, default="PROCESSED", server_default="PROCESSED"
    )
    processing_notes = Column(String(255), nullable=True)
    payload_summary = Column(Text, nullable=True)
    received_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )
    processed_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "processing_status IN ('PROCESSED', 'IGNORED', 'FAILED')",
            name="ck_payment_webhook_events_status_valid",
        ),
    )
