import json
import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select

from app.core.config import settings
from app.core.security import get_password_hash
from app.db.seed_marketplace_showcase import (
    build_showcase_specs,
    seed_internal_entitlement_inventory,
    seed_showcase_offers,
)
from app.models.catalog import Brand, CatalogProduct, Category
from app.models.marketplace import (
    CouponInventoryItem,
    CouponListing,
    PromoEntitlement,
    SellerProfile,
)
from app.models.role import Role, UserRole
from app.models.user import User
from app.services import auth_service, payment_service
from tests.test_marketplace_cart import _create_verified_user_and_login
from tests.test_payments_razorpay import _FakeRazorpayClient, _sign_payment, _sign_webhook


def _seed_full_taxonomy_for_unit_tests(db_session):
    auth_service.ensure_roles_seeded(db_session)
    seller_role = db_session.execute(select(Role).where(Role.name == "SELLER")).scalar_one()
    buyer_role = db_session.execute(select(Role).where(Role.name == "BUYER")).scalar_one()

    now = datetime.now(timezone.utc)
    seller = User(
        full_name="Sudarshan Singh",
        email="sudarshankushwaha1435@gmail.com",
        password_hash=get_password_hash("StrongPassword#2026"),
        is_email_verified=True,
        email_verified_at=now,
        account_status="ACTIVE",
    )
    db_session.add(seller)
    db_session.flush()
    db_session.add_all(
        [
            UserRole(user_id=seller.id, role_id=buyer_role.id, assignment_reason="test"),
            UserRole(user_id=seller.id, role_id=seller_role.id, assignment_reason="test"),
            SellerProfile(
                user_id=seller.id,
                display_name="SUDARSHAN SINGH",
                seller_status="ACTIVE",
                accepted_terms_at=now,
            ),
        ]
    )

    depts = [
        ("Electronics & Tech", "electronics-tech", ("mobiles-accessories", "laptops-audio")),
        ("Fashion & Lifestyle", "fashion-lifestyle", ("apparel-footwear", "beauty-personal-care")),
        ("Food & Dining", "food-dining", ("food-delivery", "restaurants-cafes")),
        ("Travel & Hospitality", "travel-hospitality", ("flights-hotels", "rides-transit")),
        ("Entertainment & OTT", "entertainment-ott", ("streaming-plans", "movies-events")),
        ("Grocery & Essentials", "grocery-essentials", ("quick-commerce", "home-living")),
        ("Education & Learning", "education-learning", ("online-courses",)),
        ("Finance & Services", "finance-services", ("utility-bill-pay",)),
        ("Gaming & Digital", "gaming-digital", ("pc-console-topups",)),
    ]
    dept_objs = {}
    for idx, (name, slug, _) in enumerate(depts, start=1):
        cat = Category(name=name, slug=slug, display_order=idx, is_active=True)
        db_session.add(cat)
        dept_objs[slug] = cat
    db_session.flush()

    seen_subs = set()
    for _, dept_slug, subs in depts:
        parent = dept_objs[dept_slug]
        for s_idx, sub_slug in enumerate(subs, start=1):
            if sub_slug in seen_subs:
                continue
            seen_subs.add(sub_slug)
            db_session.add(
                Category(
                    name=sub_slug.replace("-", " ").title(),
                    slug=sub_slug,
                    parent_id=parent.id,
                    display_order=s_idx,
                    is_active=True,
                )
            )
    db_session.flush()

    brand_defs = [
        ("Amazon", "amazon", "electronics-tech", True),
        ("Flipkart", "flipkart", "electronics-tech", True),
        ("Myntra", "myntra", "fashion-lifestyle", True),
        ("Zomato", "zomato", "food-dining", True),
        ("Swiggy", "swiggy", "food-dining", True),
        ("Netflix", "netflix", "entertainment-ott", True),
        ("MakeMyTrip", "makemytrip", "travel-hospitality", True),
        ("AJIO", "ajio", "fashion-lifestyle", True),
        ("Nykaa", "nykaa", "fashion-lifestyle", True),
        ("BigBasket", "bigbasket", "grocery-essentials", False),
        ("BookMyShow", "bookmyshow", "entertainment-ott", False),
        ("Udemy", "udemy", "education-learning", False),
        ("Steam", "steam", "gaming-digital", False),
        ("Uber", "uber", "travel-hospitality", False),
    ]
    for b_idx, (b_name, b_slug, dept_slug, featured) in enumerate(brand_defs, start=1):
        brand = Brand(
            name=b_name,
            slug=b_slug,
            primary_category_id=dept_objs[dept_slug].id,
            is_featured=featured,
            display_order=b_idx,
            is_active=True,
        )
        db_session.add(brand)
        db_session.flush()
        db_session.add(
            CatalogProduct(
                brand_id=brand.id,
                category_id=dept_objs[dept_slug].id,
                name=f"{b_name} Pass",
                slug=f"{b_slug}-pass",
                is_active=True,
            )
        )
    db_session.commit()


def test_showcase_seed_idempotent_filters_and_checkout_protection(
    client, db_session, captured_emails, monkeypatch
):
    _seed_full_taxonomy_for_unit_tests(db_session)

    # 1. Seed 126 catalog entries twice -> idempotent, zero duplicates, clean commercial wording
    first = seed_showcase_offers(db_session)
    assert first == {"created": 126, "updated": 0, "total_specs": 126}

    second = seed_showcase_offers(db_session)
    assert second == {"created": 0, "updated": 126, "total_specs": 126}

    inv_rows = db_session.execute(select(CouponInventoryItem)).scalars().all()
    assert inv_rows == []

    # When PROMO_ENTITLEMENTS_ENABLED=False, internal offers stay hidden & blocked from cart
    disabled_home = client.get("/api/v1/marketplace/homepage").json()
    assert disabled_home["trending_offers"] == []

    # Populate internal entitlement stock & enable PROMO_ENTITLEMENTS_ENABLED
    inv_seed = seed_internal_entitlement_inventory(db_session, units_per_offer=6)
    assert inv_seed["listings_processed"] == 126
    assert inv_seed["internal_units_created"] == 756
    monkeypatch.setattr(settings, "PROMO_ENTITLEMENTS_ENABLED", True)

    # 2. Homepage surfaces 12 clean purchasable offers per section without internal flags
    home_res = client.get("/api/v1/marketplace/homepage")
    assert home_res.status_code == 200
    home = home_res.json()
    assert len(home["trending_offers"]) == 12
    assert len(home["new_arrivals"]) == 12
    assert len(home["deal_of_the_day"]) == 12
    assert len(home["recent_deals"]) == 12
    banned_re = re.compile(r"demo|sample|showcase|preview", re.I)
    for item in home["trending_offers"]:
        assert item["is_purchasable"] is True
        assert item["available_quantity"] == 6
        assert "is_sample_showcase" not in item
        assert "is_demo_offer" not in item
        assert "demo_purchases_enabled" not in item
        assert "inventory_mode" not in item
        assert "offer_origin" not in item
        assert not banned_re.search(json.dumps(item))

    # 3. Department pagination shows 14 offers (12 page 1 + 2 page 2)
    elec_p1 = client.get("/api/v1/marketplace/categories/electronics-tech?page=1&page_size=12")
    assert elec_p1.status_code == 200
    assert elec_p1.json()["listings"]["total"] == 14
    assert elec_p1.json()["listings"]["total_pages"] == 2
    assert len(elec_p1.json()["listings"]["items"]) == 12

    elec_p2 = client.get("/api/v1/marketplace/categories/electronics-tech?page=2&page_size=12")
    assert elec_p2.status_code == 200
    assert len(elec_p2.json()["listings"]["items"]) == 2

    # 4. All 11 offer formats + discount filters + price ceiling work without listing_origin leakage
    specs = build_showcase_specs()
    assert len({s.offer_format for s in specs}) == 11
    for spec in specs:
        assert not banned_re.search(spec.slug)
        assert not banned_re.search(spec.title)
        assert not banned_re.search(spec.short_description)
        assert not banned_re.search(spec.usage_restrictions)

    bogo_res = client.get("/api/v1/marketplace/listings?offer_format=BOGO_OFFER&min_discount=50")
    assert bogo_res.status_code == 200
    assert bogo_res.json()["total"] >= 9
    assert all(
        item["offer_format"] == "BOGO_OFFER" and item["discount_percent"] >= 50
        for item in bogo_res.json()["items"]
    )

    under_400 = client.get("/api/v1/marketplace/listings?max_price=400")
    assert under_400.status_code == 200
    assert under_400.json()["total"] > 0
    assert all(
        Decimal(item["selling_price"]) <= Decimal("400") for item in under_400.json()["items"]
    )

    # 5. Disabled entitlement flag blocks purchase safely; detail exposes clean public fields
    sample_slug = home["trending_offers"][0]["slug"]
    sample_id = home["trending_offers"][0]["id"]
    detail_res = client.get(f"/api/v1/marketplace/listings/{sample_slug}")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert "is_sample_showcase" not in detail
    assert detail["is_purchasable"] is True
    assert detail["available_quantity"] == 6
    assert not banned_re.search(json.dumps(detail))

    buyer_token, _ = _create_verified_user_and_login(
        client, captured_emails, "showcase.buyer@example.com", "Marketplace Buyer"
    )
    monkeypatch.setattr(settings, "PROMO_ENTITLEMENTS_ENABLED", False)
    add_cart = client.post(
        "/api/v1/cart/items",
        headers={"Authorization": f"Bearer {buyer_token}"},
        json={"listing_id": sample_id, "quantity": 1},
    )
    assert add_cart.status_code == 400
    assert add_cart.json()["error_code"] == "PROMO_ENTITLEMENTS_DISABLED"
    monkeypatch.setattr(settings, "PROMO_ENTITLEMENTS_ENABLED", True)

    # 6. Seller ownership & read-only protection for showcase entries
    seller_login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "sudarshankushwaha1435@gmail.com",
            "password": "StrongPassword#2026",
        },
    )
    assert seller_login.status_code == 200
    seller_token = seller_login.json()["access_token"]

    default_seller_listings = client.get(
        "/api/v1/seller/listings",
        headers={"Authorization": f"Bearer {seller_token}"},
    )
    assert default_seller_listings.status_code == 200
    assert default_seller_listings.json() == []

    all_seller_listings = client.get(
        "/api/v1/seller/listings?include_showcase=true",
        headers={"Authorization": f"Bearer {seller_token}"},
    )
    assert all_seller_listings.status_code == 200
    assert len(all_seller_listings.json()) == 126

    patch_sample = client.patch(
        f"/api/v1/seller/listings/{sample_id}",
        headers={"Authorization": f"Bearer {seller_token}"},
        json={"listing_status": "ACTIVE"},
    )
    assert patch_sample.status_code == 400
    assert patch_sample.json()["error_code"] == "SAMPLE_SHOWCASE_READ_ONLY"

    other_patch = client.patch(
        f"/api/v1/seller/listings/{sample_id}",
        headers={"Authorization": f"Bearer {buyer_token}"},
        json={"listing_status": "PAUSED"},
    )
    assert other_patch.status_code == 403

    # 7. Expired showcase row (if expired later) never surfaces as active
    first_row = db_session.execute(
        select(CouponListing).where(CouponListing.id == sample_id)
    ).scalar_one()
    first_row.expires_at = datetime.now(timezone.utc) - timedelta(days=1)
    db_session.commit()

    after_expire = client.get(f"/api/v1/marketplace/listings/{sample_slug}")
    assert after_expire.status_code == 404
    search_expired = client.get(f"/api/v1/marketplace/listings?q={first_row.title}")
    assert all(item["id"] != sample_id for item in search_expired.json()["items"])


def test_showcase_conversion_csv_schedule_and_razorpay_fulfillment(
    client, db_session, captured_emails, monkeypatch
):
    _seed_full_taxonomy_for_unit_tests(db_session)
    seed_showcase_offers(db_session)

    state = {
        "seq": 0,
        "order_create_calls": [],
        "payment_fetch_calls": [],
        "payment_responses": {},
        "default_order_id": "",
        "default_amount": 0,
        "default_currency": "INR",
        "default_status": "captured",
    }
    key_id = "rzp_test_showcase_123"
    key_secret = "rzp_test_secret_showcase_999"
    webhook_secret = "whsec_showcase_secret_777"
    monkeypatch.setattr(settings, "RAZORPAY_KEY_ID", key_id)
    monkeypatch.setattr(settings, "RAZORPAY_KEY_SECRET", key_secret)
    monkeypatch.setattr(settings, "RAZORPAY_WEBHOOK_SECRET", webhook_secret)
    monkeypatch.setattr(
        payment_service,
        "get_razorpay_client",
        lambda: _FakeRazorpayClient(key_id, key_secret, state),
    )

    seller_login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "sudarshankushwaha1435@gmail.com",
            "password": "StrongPassword#2026",
        },
    )
    assert seller_login.status_code == 200
    seller_token = seller_login.json()["access_token"]
    seller_headers = {"Authorization": f"Bearer {seller_token}"}

    buyer1_token, _ = _create_verified_user_and_login(
        client, captured_emails, "buyer1.conv@example.com", "Buyer One"
    )
    buyer2_token, _ = _create_verified_user_and_login(
        client, captured_emails, "buyer2.conv@example.com", "Buyer Two"
    )
    buyer1_headers = {
        "Authorization": f"Bearer {buyer1_token}",
        "Origin": "http://localhost:3000",
    }
    buyer2_headers = {
        "Authorization": f"Bearer {buyer2_token}",
        "Origin": "http://localhost:3000",
    }

    # 1. CSV template accessible only to sellers & contains rejected placeholder example
    denied_tmpl = client.get("/api/v1/seller/inventory/csv-template", headers=buyer1_headers)
    assert denied_tmpl.status_code == 403

    tmpl = client.get("/api/v1/seller/inventory/csv-template", headers=seller_headers)
    assert tmpl.status_code == 200
    assert "coupon_code,expires_at" in tmpl.text
    assert "EXAMPLE-DO-NOT-USE-0000" in tmpl.text

    listings_res = client.get(
        "/api/v1/seller/listings?include_showcase=true", headers=seller_headers
    )
    assert listings_res.status_code == 200
    sample = listings_res.json()[0]
    sample_id = sample["id"]
    sample_slug = sample["slug"]

    # 2. Seller edits showcase metadata without exposing redemption instructions publicly
    patch_meta = client.patch(
        f"/api/v1/seller/listings/{sample_id}",
        headers=seller_headers,
        json={
            "offer_format": "PERCENTAGE_DISCOUNT",
            "min_purchase_amount": 499,
            "discount_badge_text": "Save 35%",
            "redemption_instructions": "Redeem only above Rs 499 at partner checkout.",
        },
    )
    assert patch_meta.status_code == 200
    assert patch_meta.json()["offer_format"] == "PERCENTAGE_DISCOUNT"
    assert (
        patch_meta.json()["redemption_instructions"]
        == "Redeem only above Rs 499 at partner checkout."
    )

    pub_before = client.get(f"/api/v1/marketplace/listings/{sample_slug}").json()
    assert "redemption_instructions" not in pub_before
    assert "Redeem only above Rs 499" not in json.dumps(pub_before)

    # Cannot convert showcase without valid inventory
    early_conv = client.post(
        f"/api/v1/seller/listings/{sample_id}/convert-to-purchasable",
        headers=seller_headers,
        json={"is_transferable_declared": True, "publish_immediately": True},
    )
    assert early_conv.status_code == 400
    assert early_conv.json()["error_code"] == "INSUFFICIENT_VALID_INVENTORY"

    # 3. Invalid CSV preview catches missing, short, placeholder, duplicates, bad & past dates
    bad_csv = (
        "coupon_code,expires_at\n"
        ",2027-06-30\n"
        "ABC,2027-06-30\n"
        "EXAMPLE-DO-NOT-USE-0000,2027-06-30\n"
        "REAL-DUP-1001,2027-06-30\n"
        "REAL-DUP-1001,2027-06-30\n"
        "REAL-EXP-1002,2020-01-01\n"
        "REAL-BADDATE-3,not-a-date\n"
        "REAL-GOOD-1009,2027-09-30\n"
    )
    bad_prev = client.post(
        f"/api/v1/seller/listings/{sample_id}/inventory/csv-preview",
        headers=seller_headers,
        files={"file": ("invalid.csv", bad_csv.encode("utf-8"), "text/csv")},
    )
    assert bad_prev.status_code == 200
    bad_data = bad_prev.json()
    assert bad_data["total_rows"] == 8
    assert bad_data["valid_count"] == 2
    assert bad_data["invalid_count"] == 6
    assert bad_data["duplicate_count"] == 1
    assert bad_data["expired_count"] == 1
    assert bad_data["missing_code_count"] == 1
    assert bad_data["confirm_eligible"] is False
    error_codes = [row["error_code"] for row in bad_data["rows"] if row["error_code"]]
    assert set(error_codes) == {
        "MISSING_CODE",
        "INVALID_CODE_LENGTH",
        "PLACEHOLDER_CODE_REJECTED",
        "DUPLICATE_IN_FILE",
        "EXPIRED_CODE",
        "INVALID_EXPIRY_DATE",
    }

    bad_confirm = client.post(
        f"/api/v1/seller/listings/{sample_id}/inventory/csv-confirm",
        headers=seller_headers,
        json={"csv_content": bad_csv},
    )
    assert bad_confirm.status_code == 422
    assert bad_confirm.json()["error_code"] == "CSV_VALIDATION_FAILED"

    # Non-owner cannot preview/upload/convert another seller's listing
    other_prev = client.post(
        f"/api/v1/seller/listings/{sample_id}/inventory/csv-preview",
        headers=buyer1_headers,
        json={"csv_content": "coupon_code\nVALID-TEST-1\n"},
    )
    assert other_prev.status_code == 403

    # 4. Valid CSV upload + encryption + duplicate-in-listing + expired unit tracking
    valid_csv = "coupon_code,expires_at\nGOOD-UNIT-1111,2027-08-31\nGOOD-UNIT-2222,2027-08-31\n"
    ok_prev = client.post(
        f"/api/v1/seller/listings/{sample_id}/inventory/csv-preview",
        headers=seller_headers,
        files={"file": ("valid.csv", valid_csv.encode("utf-8"), "text/csv")},
    )
    assert ok_prev.status_code == 200
    assert ok_prev.json()["valid_count"] == 2
    assert ok_prev.json()["confirm_eligible"] is True
    assert "GOOD-UNIT-1111" not in json.dumps(ok_prev.json())

    ok_conf = client.post(
        f"/api/v1/seller/listings/{sample_id}/inventory/csv-confirm",
        headers=seller_headers,
        files={"file": ("valid.csv", valid_csv.encode("utf-8"), "text/csv")},
    )
    assert ok_conf.status_code == 201
    conf_data = ok_conf.json()
    assert conf_data["imported_count"] == 2
    assert conf_data["converted_to_purchasable"] is False
    assert conf_data["listing"]["eligible_for_conversion"] is True
    assert conf_data["listing"]["available_quantity"] == 2

    dup_prev = client.post(
        f"/api/v1/seller/listings/{sample_id}/inventory/csv-preview",
        headers=seller_headers,
        json={"csv_content": "coupon_code\nGOOD-UNIT-1111\n"},
    )
    assert dup_prev.status_code == 200
    assert dup_prev.json()["duplicate_count"] == 1
    assert dup_prev.json()["rows"][0]["error_code"] == "DUPLICATE_IN_LISTING"

    # Verify stored ciphertext never equals plaintext and past unit expiry is excluded cleanly
    db_items = (
        db_session.execute(
            select(CouponInventoryItem).where(CouponInventoryItem.listing_id == sample_id)
        )
        .scalars()
        .all()
    )
    assert len(db_items) == 2
    assert all(
        item.code_ciphertext not in {"GOOD-UNIT-1111", "GOOD-UNIT-2222"} for item in db_items
    )

    now = datetime.now(timezone.utc)
    db_session.add(
        CouponInventoryItem(
            listing_id=sample_id,
            code_ciphertext="encrypted-past-unit",
            code_hash="hash-past-unit-9999",
            code_hint="****9999",
            inventory_status="AVAILABLE",
            expires_at=now - timedelta(days=1),
            created_at=now,
            updated_at=now,
        )
    )
    db_session.commit()

    inv_list = client.get(
        f"/api/v1/seller/listings/{sample_id}/inventory", headers=seller_headers
    ).json()
    assert sum(1 for row in inv_list if row["effective_status"] == "AVAILABLE") == 2
    assert sum(1 for row in inv_list if row["effective_status"] == "EXPIRED") == 1

    # While still marked internal entitlement with flag disabled, buyer cart must remain blocked
    still_blocked = client.post(
        "/api/v1/cart/items",
        headers=buyer1_headers,
        json={"listing_id": sample_id, "quantity": 1},
    )
    assert still_blocked.status_code == 400
    assert still_blocked.json()["error_code"] == "PROMO_ENTITLEMENTS_DISABLED"

    # 5. Scheduled future starts_at hides converted offer until launch window opens
    future_start = (now + timedelta(days=3)).isoformat()
    sched_patch = client.patch(
        f"/api/v1/seller/listings/{sample_id}",
        headers=seller_headers,
        json={"starts_at": future_start},
    )
    assert sched_patch.status_code == 200

    conv = client.post(
        f"/api/v1/seller/listings/{sample_id}/convert-to-purchasable",
        headers=seller_headers,
        json={"is_transferable_declared": True, "publish_immediately": True},
    )
    assert conv.status_code == 200
    assert conv.json()["is_sample_showcase"] is False
    assert conv.json()["listing_status"] == "ACTIVE"

    not_started = client.get(f"/api/v1/marketplace/listings/{sample_slug}")
    assert not_started.status_code == 404
    assert not_started.json()["error_code"] == "LISTING_NOT_STARTED"

    open_patch = client.patch(
        f"/api/v1/seller/listings/{sample_id}",
        headers=seller_headers,
        json={"starts_at": None},
    )
    assert open_patch.status_code == 200

    live_detail = client.get(f"/api/v1/marketplace/listings/{sample_slug}").json()
    assert "offer_origin" not in live_detail
    assert live_detail["is_purchasable"] is True
    assert live_detail["available_quantity"] == 2
    assert live_detail["min_purchase_amount"] == "499.00"
    assert "Redeem only above Rs 499" not in json.dumps(live_detail)

    # 6. Seller self-purchase blocked; Buyer cancel releases reservation; Razorpay verify unlocks
    self_buy = client.post(
        "/api/v1/cart/items",
        headers={**seller_headers, "Origin": "http://localhost:3000"},
        json={"listing_id": sample_id, "quantity": 1},
    )
    assert self_buy.status_code == 400
    assert self_buy.json()["error_code"] == "SELF_PURCHASE_FORBIDDEN"

    cart_add = client.post(
        "/api/v1/cart/items",
        headers=buyer1_headers,
        json={"listing_id": sample_id, "quantity": 1},
    )
    assert cart_add.status_code == 200

    reserved_order = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers=buyer1_headers,
        json={"idempotency_key": "showcase-cancel-1"},
    )
    assert reserved_order.status_code == 201
    reserved_id = reserved_order.json()["order"]["id"]

    cancelled = client.post(f"/api/v1/orders/{reserved_id}/cancel", headers=buyer1_headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["order_status"] == "CANCELLED"
    assert (
        client.get(f"/api/v1/marketplace/listings/{sample_slug}").json()["available_quantity"] == 2
    )

    assert (
        client.post(
            "/api/v1/cart/items",
            headers=buyer1_headers,
            json={"listing_id": sample_id, "quantity": 1},
        ).status_code
        == 200
    )
    checkout = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers=buyer1_headers,
        json={"idempotency_key": "showcase-buy-2"},
    )
    assert checkout.status_code == 201
    rzp_data = checkout.json()
    order_id = rzp_data["order"]["id"]
    rzp_order_id = rzp_data["razorpay_order_id"]
    rzp_payment_id = "pay_showcase_live_1"
    state["default_order_id"] = rzp_order_id
    state["default_amount"] = rzp_data["amount_subunits"]

    sig = _sign_payment(rzp_order_id, rzp_payment_id, key_secret)
    ver1 = client.post(
        "/api/v1/payments/razorpay/verify",
        headers=buyer1_headers,
        json={
            "order_id": order_id,
            "razorpay_order_id": rzp_order_id,
            "razorpay_payment_id": rzp_payment_id,
            "razorpay_signature": sig,
        },
    )
    assert ver1.status_code == 200
    assert ver1.json()["order_status"] == "COMPLETED"
    assert ver1.json()["payment_records"][0]["payment_status"] == "CAPTURED"

    # Duplicate verify & signed webhook replay must be idempotent without double deduction
    ver2 = client.post(
        "/api/v1/payments/razorpay/verify",
        headers=buyer1_headers,
        json={
            "order_id": order_id,
            "razorpay_order_id": rzp_order_id,
            "razorpay_payment_id": rzp_payment_id,
            "razorpay_signature": sig,
        },
    )
    assert ver2.status_code == 200

    wh_body = json.dumps(
        {
            "event": "payment.captured",
            "created_at": int(datetime.now(timezone.utc).timestamp()),
            "payload": {
                "payment": {
                    "entity": {
                        "id": rzp_payment_id,
                        "order_id": rzp_order_id,
                        "amount": rzp_data["amount_subunits"],
                        "currency": "INR",
                        "status": "captured",
                    }
                }
            },
        }
    ).encode("utf-8")
    wh_res = client.post(
        "/api/v1/payments/razorpay/webhook",
        content=wh_body,
        headers={
            "Content-Type": "application/json",
            "X-Razorpay-Signature": _sign_webhook(wh_body, webhook_secret),
            "X-Razorpay-Event-Id": "evt_showcase_idempotent_1",
        },
    )
    assert wh_res.status_code == 200
    assert (
        client.get(f"/api/v1/marketplace/listings/{sample_slug}").json()["available_quantity"] == 1
    )

    # Delivered coupon & redemption instructions visible to Buyer 1 ONLY, isolated from Buyer 2
    b1_coupons = client.get(f"/api/v1/users/me/coupons?order_id={order_id}", headers=buyer1_headers)
    assert b1_coupons.status_code == 200
    entries = b1_coupons.json()
    assert len(entries) == 1
    assert entries[0]["code_release_status"] == "AVAILABLE_FOR_REDEMPTION"
    assert len(entries[0]["revealed_codes"]) == 1
    assert entries[0]["revealed_codes"][0] in {"GOOD-UNIT-1111", "GOOD-UNIT-2222"}
    assert entries[0]["min_purchase_amount"] == "499.00"
    assert entries[0]["redemption_instructions"] == "Redeem only above Rs 499 at partner checkout."

    assert client.get(f"/api/v1/orders/{order_id}", headers=buyer2_headers).status_code == 403
    assert (
        client.get(f"/api/v1/users/me/coupons?order_id={order_id}", headers=buyer2_headers).json()
        == []
    )


def test_promo_entitlements_mode_inventory_razorpay_redeem_and_production_safety(
    client, db_session, captured_emails, monkeypatch
):
    from app.core.config import Settings

    _seed_full_taxonomy_for_unit_tests(db_session)
    seed_showcase_offers(db_session)
    first_seed = seed_internal_entitlement_inventory(db_session, units_per_offer=6)
    assert first_seed["listings_processed"] == 126
    assert first_seed["internal_units_created"] == 756

    second_seed = seed_internal_entitlement_inventory(db_session, units_per_offer=6)
    assert second_seed["internal_units_created"] == 0

    state = {
        "seq": 0,
        "order_create_calls": [],
        "payment_fetch_calls": [],
        "payment_responses": {},
        "default_order_id": "",
        "default_amount": 0,
        "default_currency": "INR",
        "default_status": "captured",
    }
    key_id = "rzp_test_ent_123"
    key_secret = "rzp_test_secret_ent_999"
    webhook_secret = "whsec_ent_secret_777"
    monkeypatch.setattr(settings, "PROMO_ENTITLEMENTS_ENABLED", True)
    monkeypatch.setattr(settings, "RAZORPAY_KEY_ID", key_id)
    monkeypatch.setattr(settings, "RAZORPAY_KEY_SECRET", key_secret)
    monkeypatch.setattr(settings, "RAZORPAY_WEBHOOK_SECRET", webhook_secret)
    monkeypatch.setattr(
        payment_service,
        "get_razorpay_client",
        lambda: _FakeRazorpayClient(key_id, key_secret, state),
    )

    health_json = client.get("/health").json()
    pay_cfg_json = client.get("/api/v1/payments/config").json()
    assert "demo_purchases_enabled" not in health_json
    assert "demo_purchases_enabled" not in pay_cfg_json

    # 1. All 9 departments and 126 offers are purchasable (count=6) with zero banned text
    banned_re = re.compile(r"demo|sample|showcase|preview", re.I)
    categories_res = client.get("/api/v1/marketplace/categories")
    assert categories_res.status_code == 200
    top_depts = categories_res.json()
    assert len(top_depts) == 9
    for dept in top_depts:
        dept_res = client.get(f"/api/v1/marketplace/categories/{dept['slug']}?page_size=24")
        assert dept_res.status_code == 200
        items = dept_res.json()["listings"]["items"]
        assert dept_res.json()["listings"]["total"] == 14
        for item in items:
            assert item["is_purchasable"] is True
            assert item["available_quantity"] == 6
            assert "is_sample_showcase" not in item
            assert "inventory_mode" not in item
            assert "is_demo_offer" not in item
            assert not banned_re.search(json.dumps(item))

    seller_token = client.post(
        "/api/v1/auth/login",
        json={
            "email": "sudarshankushwaha1435@gmail.com",
            "password": "StrongPassword#2026",
        },
    ).json()["access_token"]
    seller_headers = {"Authorization": f"Bearer {seller_token}"}

    # 2. Create one REAL verified seller listing alongside the 126 INTERNAL_ENTITLEMENT listings
    elec_cat_id = next(c["id"] for c in top_depts if c["slug"] == "electronics-tech")
    brands_res = client.get("/api/v1/marketplace/brands").json()
    amzn_brand_id = next(b["id"] for b in brands_res if b["slug"] == "amazon")
    real_listing = client.post(
        "/api/v1/seller/listings",
        headers=seller_headers,
        json={
            "category_id": elec_cat_id,
            "brand_id": amzn_brand_id,
            "title": "Real Verified Amazon Voucher",
            "short_description": "Genuine merchant inventory tracked separately from entitlements.",
            "coupon_type": "GIFT_CARD",
            "face_value": 500,
            "selling_price": 450,
            "expires_at": (datetime.now(timezone.utc) + timedelta(days=90)).isoformat(),
            "terms_and_conditions": "Official verified Amazon Pay gift card terms apply.",
            "is_transferable_declared": True,
            "coupon_codes": ["REAL-VOUCHER-9001"],
            "publish_immediately": True,
        },
    )
    assert real_listing.status_code == 201
    real_id = real_listing.json()["id"]

    all_public = client.get("/api/v1/marketplace/listings?page_size=48").json()
    assert all_public["total"] == 127

    seller_dash = client.get("/api/v1/seller/dashboard", headers=seller_headers).json()
    assert seller_dash["total_available_units"] == 1
    assert seller_dash["internal_available_units"] == 756
    assert seller_dash["showcase_listings"] == 126

    # Pick an internal entitlement offer that carries a min_purchase_amount condition
    min_spend_res = client.get(
        "/api/v1/marketplace/listings?offer_format=FLAT_DISCOUNT&page_size=12"
    ).json()
    ent_offer = min_spend_res["items"][0]
    ent_listing_id = ent_offer["id"]
    ent_listing_slug = ent_offer["slug"]
    assert Decimal(ent_offer["min_purchase_amount"]) > 0

    # Reject uploading CM-ENT-* and CM-DEMO-ONLY-* placeholder codes into REAL CSV inventory
    for blocked_code in ("CM-ENT-999-U01", "CM-DEMO-ONLY-999-U01"):
        csv_reject = client.post(
            f"/api/v1/seller/listings/{ent_listing_id}/inventory/csv-preview",
            headers=seller_headers,
            json={"csv_content": f"coupon_code,expires_at\n{blocked_code},2027-06-30\n"},
        )
        assert csv_reject.status_code == 200
        assert csv_reject.json()["rows"][0]["error_code"] == "PLACEHOLDER_CODE_REJECTED"

    # 3. Cart separation, oversell guard, failure release, Razorpay Test Mode & entitlement redeem
    buyer1_token, _ = _create_verified_user_and_login(
        client, captured_emails, "ent.buyer1@example.com", "Buyer One"
    )
    buyer2_token, _ = _create_verified_user_and_login(
        client, captured_emails, "ent.buyer2@example.com", "Buyer Two"
    )
    b1_headers = {"Authorization": f"Bearer {buyer1_token}", "Origin": "http://localhost:3000"}
    b2_headers = {"Authorization": f"Bearer {buyer2_token}", "Origin": "http://localhost:3000"}

    add_ent = client.post(
        "/api/v1/cart/items",
        headers=b1_headers,
        json={"listing_id": ent_listing_id, "quantity": 4},
    )
    assert add_ent.status_code == 200
    cart_body = add_ent.json()
    assert "cart_mode" not in cart_body
    assert "is_demo" not in cart_body["items"][0]
    assert "inventory_mode" not in cart_body["items"][0]
    assert Decimal(cart_body["subtotal_amount"]) == Decimal(ent_offer["selling_price"]) * 4

    # Mixing REAL and INTERNAL_ENTITLEMENT offers in one cart is rejected cleanly
    mix_err = client.post(
        "/api/v1/cart/items",
        headers=b1_headers,
        json={"listing_id": real_id, "quantity": 1},
    )
    assert mix_err.status_code == 400
    assert mix_err.json()["error_code"] == "CART_MIXED_FULFILLMENT_NOT_SUPPORTED"

    # Buyer 2 also queues 4 units in cart before reservation race
    assert (
        client.post(
            "/api/v1/cart/items",
            headers=b2_headers,
            json={"listing_id": ent_listing_id, "quantity": 4},
        ).status_code
        == 200
    )

    # Buyer 1 reserves 4 -> leaves 2; Buyer 2 cannot oversell 4
    b1_order_res = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers=b1_headers,
        json={"idempotency_key": "ent-reserve-race-1"},
    )
    assert b1_order_res.status_code == 201
    b1_order = b1_order_res.json()
    assert "order_mode" not in b1_order["order"]

    # Before payment is captured, Buyer 1 receives NO promo entitlements or revealed codes
    unsettled = client.get(
        f"/api/v1/users/me/coupons?order_id={b1_order['order']['id']}",
        headers=b1_headers,
    ).json()
    assert unsettled[0]["code_release_status"] == "SEALED_AWAITING_PAYMENT"
    assert unsettled[0]["entitlements"] == []
    assert unsettled[0]["revealed_codes"] == []

    b2_oversell = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers=b2_headers,
        json={"idempotency_key": "ent-oversell-2"},
    )
    assert b2_oversell.status_code == 409
    assert b2_oversell.json()["error_code"] == "INSUFFICIENT_INVENTORY"

    # Simulated failure + cancel releases reserved internal stock cleanly back to 6
    order_id = b1_order["order"]["id"]
    rzp_order_id = b1_order["razorpay_order_id"]
    fail_res = client.post(
        "/api/v1/payments/razorpay/fail",
        headers=b1_headers,
        json={
            "order_id": order_id,
            "razorpay_order_id": rzp_order_id,
            "error_code": "BAD_REQUEST_ERROR",
            "error_description": "Simulated payment decline",
        },
    )
    assert fail_res.status_code == 200
    assert fail_res.json()["order_status"] == "PAYMENT_FAILED"
    cancel_res = client.post(f"/api/v1/orders/{order_id}/cancel", headers=b1_headers)
    assert cancel_res.status_code == 200
    assert (
        client.get(f"/api/v1/marketplace/listings/{ent_listing_slug}").json()["available_quantity"]
        == 6
    )

    # Complete Razorpay Test Mode purchase & check idempotent callbacks + entitlement creation
    assert (
        client.post(
            "/api/v1/cart/items",
            headers=b1_headers,
            json={"listing_id": ent_listing_id, "quantity": 4},
        ).status_code
        == 200
    )
    rzp_checkout = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers=b1_headers,
        json={"idempotency_key": "ent-capture-success-1"},
    ).json()
    cap_order_id = rzp_checkout["order"]["id"]
    cap_rzp_order_id = rzp_checkout["razorpay_order_id"]
    cap_pay_id = "pay_ent_test_capture_1"
    state["default_order_id"] = cap_rzp_order_id
    state["default_amount"] = rzp_checkout["amount_subunits"]
    sig = _sign_payment(cap_rzp_order_id, cap_pay_id, key_secret)

    ver1 = client.post(
        "/api/v1/payments/razorpay/verify",
        headers=b1_headers,
        json={
            "order_id": cap_order_id,
            "razorpay_order_id": cap_rzp_order_id,
            "razorpay_payment_id": cap_pay_id,
            "razorpay_signature": sig,
        },
    )
    ver2 = client.post(
        "/api/v1/payments/razorpay/verify",
        headers=b1_headers,
        json={
            "order_id": cap_order_id,
            "razorpay_order_id": cap_rzp_order_id,
            "razorpay_payment_id": cap_pay_id,
            "razorpay_signature": sig,
        },
    )
    assert ver1.status_code == 200
    assert ver2.status_code == 200
    assert ver1.json()["order_status"] == "COMPLETED"
    assert "order_mode" not in ver1.json()
    assert (
        client.get(f"/api/v1/marketplace/listings/{ent_listing_slug}").json()["available_quantity"]
        == 2
    )

    b1_coupons = client.get(
        f"/api/v1/users/me/coupons?order_id={cap_order_id}", headers=b1_headers
    ).json()
    assert len(b1_coupons) == 1
    entry = b1_coupons[0]
    assert entry["fulfillment_method"] == "PROMO_ENTITLEMENT"
    assert "is_demo" not in entry
    assert "inventory_mode" not in entry
    assert len(entry["entitlements"]) == 4
    assert all(
        ent["entitlement_code"].startswith("CM-ENT-") and ent["entitlement_status"] == "ISSUED"
        for ent in entry["entitlements"]
    )
    assert not banned_re.search(json.dumps(entry))

    # Cross-buyer isolation: Buyer 2 cannot view order/coupons or redeem Buyer 1's entitlement
    ent_id_1 = entry["entitlements"][0]["id"]
    ent_id_2 = entry["entitlements"][1]["id"]
    assert client.get(f"/api/v1/orders/{cap_order_id}", headers=b2_headers).status_code == 403
    assert (
        client.get(f"/api/v1/users/me/coupons?order_id={cap_order_id}", headers=b2_headers).json()
        == []
    )
    assert (
        client.post(
            f"/api/v1/users/me/entitlements/{ent_id_1}/redeem",
            headers=b2_headers,
            json={"purchase_amount": 5000},
        ).status_code
        == 403
    )

    # Redemption conditions & single-use atomic redemption lifecycle
    low_spend = client.post(
        f"/api/v1/users/me/entitlements/{ent_id_1}/redeem",
        headers=b1_headers,
        json={"purchase_amount": 10.00, "reference": "BILL-LOW"},
    )
    assert low_spend.status_code == 400
    assert low_spend.json()["error_code"] == "MIN_PURCHASE_NOT_MET"

    redeemed_ok = client.post(
        f"/api/v1/users/me/entitlements/{ent_id_1}/redeem",
        headers=b1_headers,
        json={"purchase_amount": 5000.00, "reference": "ORDER-999"},
    )
    assert redeemed_ok.status_code == 200
    red_body = redeemed_ok.json()
    assert red_body["entitlement_status"] == "REDEEMED"
    assert red_body["redemption_receipt_code"].startswith("CM-RCPT-")
    assert red_body["redemption_order_reference"] == "ORDER-999"

    # Double redemption rejected
    double_redeem = client.post(
        f"/api/v1/users/me/entitlements/{ent_id_1}/redeem",
        headers=b1_headers,
        json={"purchase_amount": 5000.00},
    )
    assert double_redeem.status_code == 409
    assert double_redeem.json()["error_code"] == "ENTITLEMENT_ALREADY_REDEEMED"

    # Expired entitlement cannot be redeemed
    ent2_row = db_session.execute(
        select(PromoEntitlement).where(PromoEntitlement.id == ent_id_2)
    ).scalar_one()
    ent2_row.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
    db_session.commit()
    expired_redeem = client.post(
        f"/api/v1/users/me/entitlements/{ent_id_2}/redeem",
        headers=b1_headers,
        json={"purchase_amount": 5000.00},
    )
    assert expired_redeem.status_code == 409
    assert expired_redeem.json()["error_code"] == "ENTITLEMENT_EXPIRED"

    # 4. Production safety: internal entitlement checkout fails config & blocks cart/order
    try:
        Settings(
            ENVIRONMENT="production",
            PROMO_ENTITLEMENTS_ENABLED=True,
            DATABASE_URL=(
                "postgresql+psycopg://user:pass@ep-prod.us-east-2.aws.neon.tech/"
                "neondb?sslmode=require"
            ),
            AUTH_SECRET="super-strong-prod-secret-at-least-32-chars",
            FRONTEND_URL="https://couponmart.example",
            COOKIE_SECURE=True,
        )
        raise AssertionError("Production config with PROMO_ENTITLEMENTS_ENABLED=True must raise")
    except ValueError:
        pass

    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "PROMO_ENTITLEMENTS_ENABLED", False)
    assert settings.is_promo_entitlements_enabled() is False

    prod_blocked_checkout = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers=b2_headers,
        json={"idempotency_key": "ent-prod-blocked-1"},
    )
    assert prod_blocked_checkout.status_code == 403
    assert prod_blocked_checkout.json()["error_code"] == "PROMO_ENTITLEMENTS_DISABLED"

    prod_blocked_add = client.post(
        "/api/v1/cart/items",
        headers=b1_headers,
        json={"listing_id": ent_listing_id, "quantity": 1},
    )
    assert prod_blocked_add.status_code == 403
    assert prod_blocked_add.json()["error_code"] == "PROMO_ENTITLEMENTS_DISABLED"

    prod_detail = client.get(f"/api/v1/marketplace/listings/{ent_listing_slug}").json()
    assert prod_detail["is_purchasable"] is False
    assert prod_detail["available_quantity"] == 0

    # Real merchant inventory checkout STILL works in production
    real_add = client.post(
        "/api/v1/cart/items",
        headers=b1_headers,
        json={"listing_id": real_id, "quantity": 1},
    )
    assert real_add.status_code == 200
    real_checkout = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers=b1_headers,
        json={"idempotency_key": "real-prod-allowed-1"},
    )
    assert real_checkout.status_code == 201
