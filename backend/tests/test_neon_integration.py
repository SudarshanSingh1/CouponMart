from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError, OperationalError

from app.core.security import (
    encrypt_coupon_code,
    get_password_hash,
    hash_coupon_code,
)
from app.db.session import SessionLocal, engine
from app.models.catalog import Brand, CatalogProduct, Category
from app.models.commerce import (
    Order,
    OrderItem,
    PaymentRecord,
    PaymentWebhookEvent,
)
from app.models.marketplace import (
    CouponDefinition,
    CouponInventoryItem,
    CouponListing,
    SellerProfile,
)
from app.models.role import Role, UserRole
from app.models.user import User
from app.services import order_service
from app.utils.datetime_utils import utcnow


def test_neon_postgresql_runtime_transaction_and_celebration_persistence():
    assert engine.dialect.name == "postgresql"
    assert engine.url.host and engine.url.host.endswith(".neon.tech")

    tag = uuid4().hex[:10]
    buyer_id = None
    seller_id = None
    definition_id = None
    listing_id = None
    order_id = None
    webhook_event_id = None

    with SessionLocal() as db:
        alembic_rev = db.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        assert alembic_rev == "50c3f1f37210"

        # Historical settled orders preserved in Neon must have celebration_seen_at already set
        hist_orders = (
            db.execute(select(Order).where(Order.id.in_([2, 3]), Order.order_status == "COMPLETED"))
            .scalars()
            .all()
        )
        for hist in hist_orders:
            assert hist.celebration_seen_at is not None

    try:
        with SessionLocal() as db:
            buyer_role = db.execute(select(Role).where(Role.name == "BUYER")).scalar_one()
            seller_role = db.execute(select(Role).where(Role.name == "SELLER")).scalar_one()
            category = db.execute(select(Category).limit(1)).scalar_one()
            brand = db.execute(select(Brand).limit(1)).scalar_one()
            product = db.execute(select(CatalogProduct).limit(1)).scalar_one()

            now = utcnow()
            buyer = User(
                full_name="Neon Integration Buyer",
                email=f"neon.buyer.{tag}@example.com",
                password_hash=get_password_hash("NeonVerify@2026!"),
                is_email_verified=True,
                email_verified_at=now,
                account_status="ACTIVE",
            )
            seller = User(
                full_name="Neon Integration Seller",
                email=f"neon.seller.{tag}@example.com",
                password_hash=get_password_hash("NeonVerify@2026!"),
                is_email_verified=True,
                email_verified_at=now,
                account_status="ACTIVE",
            )
            db.add_all([buyer, seller])
            db.flush()
            buyer_id = buyer.id
            seller_id = seller.id

            seller_profile = SellerProfile(
                user_id=seller_id,
                display_name=f"Neon Seller {tag}",
                accepted_terms_at=now,
                seller_status="ACTIVE",
            )
            db.add_all(
                [
                    UserRole(
                        user_id=buyer_id, role_id=buyer_role.id, assignment_reason="neon_test"
                    ),
                    UserRole(
                        user_id=seller_id, role_id=buyer_role.id, assignment_reason="neon_test"
                    ),
                    UserRole(
                        user_id=seller_id, role_id=seller_role.id, assignment_reason="neon_test"
                    ),
                    seller_profile,
                ]
            )
            db.flush()

            definition = CouponDefinition(
                created_by_user_id=seller_id,
                category_id=category.id,
                brand_id=brand.id,
                catalog_product_id=product.id,
                title=f"Neon Voucher {tag}",
                coupon_type="GIFT_CARD",
                face_value=Decimal("500.00"),
                standard_terms="Neon persistence test voucher.",
            )
            db.add(definition)
            db.flush()
            definition_id = definition.id

            listing = CouponListing(
                coupon_definition_id=definition_id,
                seller_id=seller_id,
                seller_profile_id=seller_profile.id,
                category_id=category.id,
                brand_id=brand.id,
                catalog_product_id=product.id,
                slug=f"neon-voucher-{tag}",
                title=f"Neon Voucher {tag}",
                short_description="Neon persistence verification offer.",
                coupon_type="GIFT_CARD",
                face_value=Decimal("500.00"),
                selling_price=Decimal("425.00"),
                currency="INR",
                expires_at=now + timedelta(days=30),
                terms_and_conditions="Neon persistence test voucher.",
                listing_status="ACTIVE",
                is_transferable_declared=True,
                published_at=now,
            )
            db.add(listing)
            db.flush()
            listing_id = listing.id

            secret_code = f"NEON-{tag.upper()}-CODE"
            order = Order(
                order_number=f"CM-NEON-{tag[:6].upper()}",
                buyer_id=buyer_id,
                order_status="PENDING_PAYMENT",
                currency="INR",
                subtotal_amount=Decimal("425.00"),
                platform_fee_amount=Decimal("0.00"),
                total_amount=Decimal("425.00"),
                idempotency_key=f"neon-idem-{tag}",
                reservation_expires_at=now + timedelta(minutes=15),
                created_at=now,
                updated_at=now,
            )
            db.add(order)
            db.flush()
            order_id = order.id

            order_item = OrderItem(
                order_id=order_id,
                listing_id=listing_id,
                seller_id=seller_id,
                listing_title_snapshot=listing.title,
                brand_name_snapshot=brand.name,
                quantity=1,
                unit_price=Decimal("425.00"),
                line_total=Decimal("425.00"),
                created_at=now,
            )
            db.add(order_item)
            db.flush()

            inv = CouponInventoryItem(
                listing_id=listing_id,
                code_ciphertext=encrypt_coupon_code(secret_code),
                code_hash=hash_coupon_code(secret_code),
                code_hint=f"****{secret_code[-4:]}",
                inventory_status="RESERVED",
                order_item_id=order_item.id,
                reserved_until=now + timedelta(minutes=15),
                created_at=now,
                updated_at=now,
            )
            pay_rec = PaymentRecord(
                order_id=order_id,
                user_id=buyer_id,
                provider="razorpay",
                provider_order_id=f"order_neon_{tag}",
                provider_payment_id=f"pay_neon_{tag}",
                provider_signature_verified=True,
                payment_status="CREATED",
                amount=Decimal("425.00"),
                amount_subunits=42500,
                currency="INR",
                idempotency_key=f"neon-idem-{tag}",
                created_at=now,
                updated_at=now,
            )
            wh_evt = PaymentWebhookEvent(
                provider="razorpay",
                event_dedupe_key=f"evt_neon_{tag}",
                provider_event_id=f"evt_neon_{tag}",
                event_type="payment.captured",
                provider_order_id=f"order_neon_{tag}",
                provider_payment_id=f"pay_neon_{tag}",
                signature_valid=True,
                processing_status="PROCESSED",
                received_at=now,
                processed_at=now,
            )
            db.add_all([inv, pay_rec, wh_evt])
            db.flush()
            webhook_event_id = wh_evt.id

            fulfilled = order_service.fulfill_paid_order(
                db,
                order=order,
                payment_record=pay_rec,
                source="neon_integration_test",
            )
            assert fulfilled.order_status == "COMPLETED"
            db.commit()

        # Verify in a completely fresh Neon session that everything committed & celebration is once
        with SessionLocal() as verify_db:
            persisted_buyer = verify_db.execute(
                select(User).where(User.id == buyer_id)
            ).scalar_one()
            first_read = order_service.get_buyer_order(verify_db, persisted_buyer, order_id)
            assert first_read.order_status == "COMPLETED"
            assert first_read.celebration_eligible is True
            assert first_read.celebration_seen_at is None
            assert first_read.payment_records[0].payment_status == "CAPTURED"
            assert first_read.payment_records[0].user_id == buyer_id
            assert first_read.payment_records[0].captured_at is not None

            ack_1 = order_service.acknowledge_order_celebration(
                verify_db, persisted_buyer, order_id, phase="started"
            )
            assert ack_1.celebration_seen_at is not None
            assert ack_1.celebration_eligible is False

            ack_2 = order_service.acknowledge_order_celebration(
                verify_db, persisted_buyer, order_id, phase="completed"
            )
            assert ack_2.celebration_completed_at is not None
            assert ack_2.celebration_eligible is False

            # Duplicate unique provider_payment_id constraint must fail in Neon
            with pytest.raises(IntegrityError):
                verify_db.add(
                    PaymentRecord(
                        order_id=order_id,
                        user_id=buyer_id,
                        provider="razorpay",
                        provider_order_id=f"order_neon_dup_{tag}",
                        provider_payment_id=f"pay_neon_{tag}",
                        payment_status="CREATED",
                        amount=Decimal("425.00"),
                        amount_subunits=42500,
                        currency="INR",
                    )
                )
                verify_db.flush()
            verify_db.rollback()
    finally:
        # Remove only the isolated synthetic test records created above
        with SessionLocal() as cleanup_db:
            if webhook_event_id is not None:
                cleanup_db.execute(
                    text("DELETE FROM payment_webhook_events WHERE id = :id"),
                    {"id": webhook_event_id},
                )
            if order_id is not None:
                cleanup_db.execute(
                    text("DELETE FROM orders WHERE id = :id"),
                    {"id": order_id},
                )
            if listing_id is not None:
                cleanup_db.execute(
                    text("DELETE FROM coupon_listings WHERE id = :id"),
                    {"id": listing_id},
                )
            if definition_id is not None:
                cleanup_db.execute(
                    text("DELETE FROM coupon_definitions WHERE id = :id"),
                    {"id": definition_id},
                )
            for uid in (buyer_id, seller_id):
                if uid is not None:
                    cleanup_db.execute(
                        text("DELETE FROM auth_audit_events WHERE user_id = :uid"), {"uid": uid}
                    )
                    cleanup_db.execute(
                        text("DELETE FROM user_notifications WHERE user_id = :uid"), {"uid": uid}
                    )
                    cleanup_db.execute(text("DELETE FROM users WHERE id = :uid"), {"uid": uid})
            cleanup_db.commit()


def test_health_returns_503_cleanly_when_database_unavailable(
    client, monkeypatch: pytest.MonkeyPatch
):
    from contextlib import contextmanager

    from app import main as main_module

    @contextmanager
    def broken_session_local():
        raise OperationalError("SELECT 1", {}, Exception("Neon connection lost"))
        yield  # pragma: no cover

    monkeypatch.setattr(main_module, "SessionLocal", broken_session_local)
    res = client.get("/health")
    assert res.status_code == 503
    assert res.json()["status"] == "degraded"
    assert res.json()["database"] == "unavailable"


def test_neon_marketplace_showcase_and_single_demo_seller_integrity():
    """Verify Neon live catalog counts, single demo seller constraint, and preserved records."""
    from app.utils.datetime_utils import ensure_utc, utcnow

    with SessionLocal() as db:
        # 1. Exact one retained demo/showcase seller profile active
        showcase_profiles = db.execute(
            select(SellerProfile, User)
            .join(User, User.id == SellerProfile.user_id)
            .where(SellerProfile.is_demo_showcase.is_(True))
        ).all()
        assert len(showcase_profiles) == 1
        sp, su = showcase_profiles[0]
        assert sp.seller_status == "ACTIVE"
        assert su.email == "sudarshankushwaha1435@gmail.com"

        # 2. All three real owner accounts and both historical orders remain intact
        owner_emails = set(
            db.execute(select(User.email).where(User.id.in_([2, 9, 11]))).scalars().all()
        )
        assert owner_emails == {
            "krsudarshan234@gmail.com",
            "sudarshankushwaha1435@gmail.com",
            "krsudarshan1435@gmail.com",
        }
        hist_listings = (
            db.execute(select(CouponListing).where(CouponListing.id.in_([10, 11]))).scalars().all()
        )
        assert len(hist_listings) == 2
        assert all(
            lst.listing_status == "ACTIVE" and not lst.is_sample_showcase for lst in hist_listings
        )

        # 3. 126 showcase catalog entries across all 9 departments (14 each), zero fake coupon codes
        showcase_rows = (
            db.execute(select(CouponListing).where(CouponListing.is_sample_showcase.is_(True)))
            .scalars()
            .all()
        )
        assert len(showcase_rows) == 126
        assert len({r.slug for r in showcase_rows}) == 126

        now = utcnow()
        for row in showcase_rows:
            assert row.listing_status == "ACTIVE"
            assert ensure_utc(row.expires_at) > now
            assert row.is_transferable_declared is False
            assert row.face_value is not None and row.face_value > row.selling_price > 0

        showcase_ids = [row.id for row in showcase_rows]
        real_on_showcase = db.execute(
            select(text("COUNT(*)"))
            .select_from(CouponInventoryItem.__table__)
            .where(
                CouponInventoryItem.listing_id.in_(showcase_ids),
                CouponInventoryItem.inventory_mode == "REAL",
            )
        ).scalar_one()
        assert int(real_on_showcase) == 0

        internal_total_on_showcase = db.execute(
            select(text("COUNT(*)"))
            .select_from(CouponInventoryItem.__table__)
            .where(
                CouponInventoryItem.listing_id.in_(showcase_ids),
                CouponInventoryItem.inventory_mode == "INTERNAL_ENTITLEMENT",
            )
        ).scalar_one()
        assert int(internal_total_on_showcase) >= 126 * 8

        avail_internal_per_listing = db.execute(
            select(CouponInventoryItem.listing_id, text("COUNT(*)"))
            .where(
                CouponInventoryItem.listing_id.in_(showcase_ids),
                CouponInventoryItem.inventory_mode == "INTERNAL_ENTITLEMENT",
                CouponInventoryItem.inventory_status == "AVAILABLE",
            )
            .group_by(CouponInventoryItem.listing_id)
        ).all()
        assert len(avail_internal_per_listing) == 126
        assert all(int(cnt) >= 1 for _, cnt in avail_internal_per_listing)

        import re

        banned_re = re.compile(r"demo|sample|showcase|preview", re.I)
        for row in showcase_rows:
            assert row.fulfillment_method == "PROMO_ENTITLEMENT"
            for field in (
                row.slug,
                row.title,
                row.short_description,
                row.terms_and_conditions,
                row.usage_restrictions or "",
                row.redemption_instructions or "",
            ):
                assert not banned_re.search(field), f"Banned term in {row.slug}: {field}"

        # 4. At least 14 showcase offers per top-level department; no duplicate slugs/names
        top_depts = (
            db.execute(
                select(Category).where(Category.parent_id.is_(None), Category.is_active.is_(True))
            )
            .scalars()
            .all()
        )
        assert len(top_depts) == 9
        for dept in top_depts:
            child_ids = (
                db.execute(select(Category.id).where(Category.parent_id == dept.id)).scalars().all()
            )
            dept_count = sum(1 for r in showcase_rows if r.category_id in {dept.id, *child_ids})
            assert dept_count == 14

        all_brands = db.execute(select(Brand)).scalars().all()
        assert len(all_brands) == 14
        assert len({b.slug for b in all_brands}) == 14
