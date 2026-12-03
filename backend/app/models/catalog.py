from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import relationship

from app.db.base_class import Base
from app.utils.datetime_utils import utcnow


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    slug = Column(String(120), unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)
    icon_key = Column(String(64), nullable=True)
    image_url = Column(String(512), nullable=True)
    parent_id = Column(
        Integer,
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    display_order = Column(Integer, nullable=False, default=0, server_default="0")
    is_active = Column(Boolean, nullable=False, default=True, server_default="true", index=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )

    parent = relationship("Category", remote_side=[id], back_populates="children")
    children = relationship("Category", back_populates="parent")
    brands = relationship("Brand", back_populates="primary_category")
    products = relationship("CatalogProduct", back_populates="category")


class Brand(Base):
    __tablename__ = "brands"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    slug = Column(String(120), unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)
    logo_url = Column(String(512), nullable=True)
    accent_color = Column(String(32), nullable=True)
    primary_category_id = Column(
        Integer,
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    is_featured = Column(Boolean, nullable=False, default=False, server_default="false", index=True)
    display_order = Column(Integer, nullable=False, default=0, server_default="0")
    is_active = Column(Boolean, nullable=False, default=True, server_default="true", index=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )

    primary_category = relationship("Category", back_populates="brands")
    products = relationship("CatalogProduct", back_populates="brand")


class CatalogProduct(Base):
    __tablename__ = "catalog_products"

    id = Column(Integer, primary_key=True, index=True)
    brand_id = Column(
        Integer,
        ForeignKey("brands.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    category_id = Column(
        Integer,
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    name = Column(String(150), nullable=False)
    slug = Column(String(160), unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)
    coupon_type = Column(
        String(32), nullable=False, default="GIFT_CARD", server_default="GIFT_CARD"
    )
    is_active = Column(Boolean, nullable=False, default=True, server_default="true", index=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )

    brand = relationship("Brand", back_populates="products")
    category = relationship("Category", back_populates="products")

    __table_args__ = (
        CheckConstraint(
            "coupon_type IN ('GIFT_CARD', 'DISCOUNT_CODE', "
            "'SUBSCRIPTION_CODE', 'CASHBACK_VOUCHER')",
            name="ck_catalog_products_coupon_type_valid",
        ),
    )
