import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.config import settings
from app.models.catalog import Brand, CatalogProduct, Category
from app.models.marketplace import CouponInventoryItem
from app.services import payment_service
from tests.conftest import extract_otp_from_email


def _create_verified_user_and_login(client, captured_emails, email: str, full_name: str):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": "StrongPassword#2026",
            "confirm_password": "StrongPassword#2026",
        },
    )
    assert reg.status_code == 201
    otp = extract_otp_from_email(captured_emails[-1])
    ver = client.post("/api/v1/auth/verify-email", json={"email": email, "code": otp})
    assert ver.status_code == 200

    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPassword#2026"},
    )
    assert login.status_code == 200
    return login.json()["access_token"], login.json()["user"]


def _seed_catalog_entities(db_session) -> dict[str, int]:
    electronics = Category(
        slug="electronics-tech",
        name="Electronics & Tech",
        icon_key="electronics",
        display_order=1,
        is_active=True,
    )
    food = Category(
        slug="food-dining",
        name="Food & Dining",
        icon_key="food",
        display_order=2,
        is_active=True,
    )
    db_session.add_all([electronics, food])
    db_session.flush()

    audio = Category(
        slug="audio-headphones",
        name="Audio & Headphones",
        icon_key="electronics",
        parent_id=electronics.id,
        display_order=1,
        is_active=True,
    )
    db_session.add(audio)

    amazon = Brand(
        slug="amazon",
        name="Amazon",
        logo_url="/brands/amazon.svg",
        description="Gift cards and shopping vouchers.",
        is_featured=True,
        is_active=True,
    )
    zomato = Brand(
        slug="zomato",
        name="Zomato",
        logo_url="/brands/zomato.svg",
        description="Food ordering & Gold dining coupons.",
        is_featured=True,
        is_active=True,
    )
    db_session.add_all([amazon, zomato])
    db_session.flush()

    amzn_gc = CatalogProduct(
        slug="amazon-pay-gift-card",
        brand_id=amazon.id,
        category_id=electronics.id,
        name="Amazon Pay Gift Card",
        is_active=True,
    )
    zomato_pass = CatalogProduct(
        slug="zomato-food-voucher",
        brand_id=zomato.id,
        category_id=food.id,
        name="Zomato Food Voucher",
        is_active=True,
    )
    db_session.add_all([amzn_gc, zomato_pass])
    db_session.commit()

    return {
        "electronics_id": electronics.id,
        "food_id": food.id,
        "audio_id": audio.id,
        "amazon_id": amazon.id,
        "zomato_id": zomato.id,
        "amzn_gc_id": amzn_gc.id,
        "zomato_pass_id": zomato_pass.id,
    }


def _activate_seller_and_publish_sample_listings(
    client, captured_emails, catalog_ids: dict[str, int]
):
    seller_token, seller_user = _create_verified_user_and_login(
        client,
        captured_emails,
        "marketplace.seller@example.com",
        "Trusted Deals Store",
    )
    act = client.post(
        "/api/v1/seller/activate",
        headers={"Authorization": f"Bearer {seller_token}"},
        json={
            "display_name": "Trusted Deals Store",
            "bio": "Verified gift card seller",
            "accepted_seller_terms": True,
        },
    )
    assert act.status_code == 200
    seller_token = act.json()["access_token"]

    expiry_soon = (datetime.now(timezone.utc) + timedelta(days=15)).isoformat()
    expiry_later = (datetime.now(timezone.utc) + timedelta(days=90)).isoformat()

    resp_a = client.post(
        "/api/v1/seller/listings",
        headers={"Authorization": f"Bearer {seller_token}"},
        json={
            "category_id": catalog_ids["electronics_id"],
            "brand_id": catalog_ids["amazon_id"],
            "catalog_product_id": catalog_ids["amzn_gc_id"],
            "title": "Amazon Pay 500 Voucher",
            "short_description": "Instant digital Amazon Pay voucher for shopping and bills.",
            "coupon_type": "GIFT_CARD",
            "face_value": 500.00,
            "selling_price": 435.00,
            "expires_at": expiry_later,
            "terms_and_conditions": "Valid on Amazon India orders with standard gift terms.",
            "usage_restrictions": "Non-transferable after redemption.",
            "is_transferable_declared": True,
            "coupon_codes": ["SECRET-AMZN-9901", "SECRET-AMZN-9902"],
            "publish_immediately": True,
        },
    )
    assert resp_a.status_code == 201

    resp_b = client.post(
        "/api/v1/seller/listings",
        headers={"Authorization": f"Bearer {seller_token}"},
        json={
            "category_id": catalog_ids["food_id"],
            "brand_id": catalog_ids["zomato_id"],
            "catalog_product_id": catalog_ids["zomato_pass_id"],
            "title": "Zomato Dinner Discount Pack",
            "short_description": "Save flat INR 150 on food delivery above minimum basket.",
            "coupon_type": "DISCOUNT_CODE",
            "face_value": 150.00,
            "selling_price": 95.00,
            "expires_at": expiry_soon,
            "terms_and_conditions": "Minimum cart INR 399 required for food delivery checkout.",
            "usage_restrictions": "Single-use only.",
            "is_transferable_declared": True,
            "coupon_codes": ["SECRET-ZOM-7701"],
            "publish_immediately": True,
        },
    )
    assert resp_b.status_code == 201
    return seller_token, seller_user, resp_a.json(), resp_b.json()


def test_public_catalog_search_and_no_secret_code_exposure(client, db_session, captured_emails):
    catalog_ids = _seed_catalog_entities(db_session)
    _, seller_user, listing_a, listing_b = _activate_seller_and_publish_sample_listings(
        client, captured_emails, catalog_ids
    )

    home = client.get("/api/v1/marketplace/homepage")
    assert home.status_code == 200
    home_json = home.json()
    assert len(home_json["departments"]) == 2
    assert len(home_json["recent_deals"]) >= 2

    # Critical security check: plaintext codes, ciphertext, and seller email never appear publicly
    raw_home = json.dumps(home_json)
    assert "SECRET-AMZN-9901" not in raw_home
    assert "SECRET-ZOM-7701" not in raw_home
    assert seller_user["email"] not in raw_home

    # Brand filtering & category filtering
    cat_res = client.get("/api/v1/marketplace/categories/electronics-tech")
    assert cat_res.status_code == 200
    assert cat_res.json()["listings"]["total"] == 1
    assert cat_res.json()["listings"]["items"][0]["slug"] == listing_a["slug"]

    brand_res = client.get("/api/v1/marketplace/brands/zomato")
    assert brand_res.status_code == 200
    assert brand_res.json()["listings"]["total"] == 1
    assert brand_res.json()["listings"]["items"][0]["slug"] == listing_b["slug"]

    # Search, sorting, suggestions
    search_asc = client.get("/api/v1/marketplace/listings?sort=price_asc")
    assert search_asc.status_code == 200
    assert [i["slug"] for i in search_asc.json()["items"]][:2] == [
        listing_b["slug"],
        listing_a["slug"],
    ]

    q_res = client.get("/api/v1/marketplace/listings?q=Amazon")
    assert q_res.status_code == 200
    assert q_res.json()["total"] == 1

    suggest_res = client.get("/api/v1/marketplace/search/suggestions?q=Zom")
    assert suggest_res.status_code == 200
    labels = [s["label"] for s in suggest_res.json()]
    assert any("Zomato" in lbl for lbl in labels)

    detail_res = client.get(f"/api/v1/marketplace/listings/{listing_a['slug']}")
    assert detail_res.status_code == 200
    detail_raw = json.dumps(detail_res.json())
    assert "SECRET-AMZN-9901" not in detail_raw
    assert "SECRET-AMZN-9902" not in detail_raw
    assert "code_ciphertext" not in detail_raw
    assert seller_user["email"] not in detail_raw
    assert detail_res.json()["available_quantity"] == 2


def test_guest_cart_persistence_csrf_and_login_merge_and_checkout(
    client, db_session, captured_emails, monkeypatch
):
    monkeypatch.setattr(settings, "RAZORPAY_KEY_ID", "rzp_test_marketplace_key")
    monkeypatch.setattr(settings, "RAZORPAY_KEY_SECRET", "rzp_test_marketplace_secret")

    class _MockOrdersApi:
        def create(self, data, timeout=10):
            return {
                "id": "order_rzp_cart_001",
                "amount": data["amount"],
                "currency": data["currency"],
                "receipt": data["receipt"],
                "status": "created",
            }

    class _MockRazorpayClient:
        orders = _MockOrdersApi()
        order = orders

    monkeypatch.setattr(payment_service, "get_razorpay_client", lambda: _MockRazorpayClient())

    catalog_ids = _seed_catalog_entities(db_session)
    seller_token, _, listing_a, listing_b = _activate_seller_and_publish_sample_listings(
        client, captured_emails, catalog_ids
    )

    # Reject cross-origin cart mutation
    bad_origin = client.post(
        "/api/v1/cart/items",
        headers={"Origin": "https://evil.example.com"},
        json={"listing_id": listing_a["id"], "quantity": 1},
    )
    assert bad_origin.status_code == 403

    # Guest adds 2 items of listing A + 1 item of listing B (with HttpOnly guest cart cookie)
    add1 = client.post(
        "/api/v1/cart/items",
        headers={"Origin": "http://localhost:3000"},
        json={"listing_id": listing_a["id"], "quantity": 2},
    )
    assert add1.status_code == 200
    assert settings.GUEST_CART_COOKIE_NAME in add1.cookies
    assert add1.json()["cart_scope"] == "GUEST"
    assert add1.json()["total_quantity"] == 2

    # Exceeding available inventory rejected
    over_stock = client.post(
        "/api/v1/cart/items",
        headers={"Origin": "http://localhost:3000"},
        json={"listing_id": listing_a["id"], "quantity": 1},
    )
    assert over_stock.status_code == 400
    assert over_stock.json()["error_code"] == "INSUFFICIENT_INVENTORY"

    add2 = client.post(
        "/api/v1/cart/items",
        headers={"Origin": "http://localhost:3000"},
        json={"listing_id": listing_b["id"], "quantity": 1},
    )
    assert add2.status_code == 200
    assert add2.json()["total_quantity"] == 3

    # Self-purchase block: seller trying to merge cart with own listing drops own items with warning
    self_merge = client.post(
        "/api/v1/cart/merge",
        headers={
            "Authorization": f"Bearer {seller_token}",
            "Origin": "http://localhost:3000",
        },
    )
    assert self_merge.status_code == 200
    assert self_merge.json()["cart"]["total_quantity"] == 0
    assert any("own listing" in w.lower() for w in self_merge.json()["warnings"])

    # Re-create fresh guest cart with valid buyer checkout test
    client.cookies.clear()
    g_add = client.post(
        "/api/v1/cart/items",
        headers={"Origin": "http://localhost:3000"},
        json={"listing_id": listing_a["id"], "quantity": 1},
    )
    assert g_add.status_code == 200

    # Login as verified buyer & merge guest cart into USER cart
    buyer_token, _ = _create_verified_user_and_login(
        client,
        captured_emails,
        "happy.buyer@example.com",
        "Happy Buyer",
    )
    merged = client.post(
        "/api/v1/cart/merge",
        headers={
            "Authorization": f"Bearer {buyer_token}",
            "Origin": "http://localhost:3000",
        },
    )
    assert merged.status_code == 200
    assert merged.json()["merged_items_count"] == 1
    assert merged.json()["cart"]["cart_scope"] == "USER"
    assert merged.json()["cart"]["total_quantity"] == 1

    # Wishlist toggle + verification on detail page
    wl_add = client.post(
        f"/api/v1/users/me/wishlist/{listing_a['id']}",
        headers={"Authorization": f"Bearer {buyer_token}"},
    )
    assert wl_add.status_code == 200
    detail_auth = client.get(
        f"/api/v1/marketplace/listings/{listing_a['slug']}",
        headers={"Authorization": f"Bearer {buyer_token}"},
    )
    assert detail_auth.json()["is_wishlisted"] is True

    # Checkout via Razorpay create-order with idempotency key -> PENDING_PAYMENT + CREATED
    idem_key = "checkout-idempotency-key-1"
    order1 = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {buyer_token}"},
        json={"idempotency_key": idem_key, "notes": "Checkout reservation test"},
    )
    assert order1.status_code == 201
    o_data = order1.json()["order"]
    assert o_data["order_status"] == "PENDING_PAYMENT"
    assert o_data["payment_records"][0]["payment_status"] == "CREATED"
    assert order1.json()["razorpay_order_id"] == "order_rzp_cart_001"
    assert order1.json()["amount_subunits"] == 43500

    # Retrying identical idempotency key returns identical order without double reserving
    order2 = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {buyer_token}"},
        json={"idempotency_key": idem_key, "notes": "Checkout reservation test"},
    )
    assert order2.status_code == 201
    assert order2.json()["order"]["id"] == o_data["id"]

    # Confirm 1 of 2 inventory units is RESERVED and 1 remains AVAILABLE
    inv_rows = (
        db_session.execute(
            select(CouponInventoryItem).where(CouponInventoryItem.listing_id == listing_a["id"])
        )
        .scalars()
        .all()
    )
    statuses = sorted(row.inventory_status for row in inv_rows)
    assert statuses == ["AVAILABLE", "RESERVED"]

    # Buyer coupons endpoint must NEVER reveal plaintext code while awaiting payment
    my_coupons = client.get(
        "/api/v1/users/me/coupons",
        headers={"Authorization": f"Bearer {buyer_token}"},
    )
    assert my_coupons.status_code == 200
    assert my_coupons.json()[0]["revealed_codes"] == []
    raw_coupons = json.dumps(my_coupons.json())
    assert "SECRET-AMZN-9901" not in raw_coupons
    assert "SECRET-AMZN-9902" not in raw_coupons

    # Cancelling releases reserved inventory back to AVAILABLE
    cancel = client.post(
        f"/api/v1/orders/{o_data['id']}/cancel",
        headers={"Authorization": f"Bearer {buyer_token}"},
    )
    assert cancel.status_code == 200
    assert cancel.json()["order_status"] == "CANCELLED"

    db_session.expire_all()
    inv_after = (
        db_session.execute(
            select(CouponInventoryItem).where(CouponInventoryItem.listing_id == listing_a["id"])
        )
        .scalars()
        .all()
    )
    assert [row.inventory_status for row in inv_after] == ["AVAILABLE", "AVAILABLE"]


def test_homepage_contains_no_fabricated_listings_by_default(client, db_session):
    _seed_catalog_entities(db_session)
    home = client.get("/api/v1/marketplace/homepage")
    assert home.status_code == 200
    payload = home.json()
    assert payload["trending_offers"] == []
    assert payload["recent_deals"] == []
    assert "demo_mode_active" not in payload
    assert callable(hmac.compare_digest)
    assert callable(hashlib.sha256)


def test_public_marketplace_cache_invalidation_and_private_wishlist_isolation(
    client, db_session, captured_emails, monkeypatch
):
    from app.core.cache import invalidate_marketplace_cache, marketplace_cache
    from app.core.config import settings

    catalog_ids = _seed_catalog_entities(db_session)
    seller_token, _, listing_a, _ = _activate_seller_and_publish_sample_listings(
        client, captured_emails, catalog_ids
    )
    buyer_token, _ = _create_verified_user_and_login(
        client,
        captured_emails,
        "cache.buyer@example.com",
        "Cache Buyer",
    )

    # Temporarily enable cache under development environment to verify cache hits,
    # per-user wishlist isolation, and invalidation on seller mutation.
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")
    invalidate_marketplace_cache()

    try:
        # 1. Anonymous homepage populates cache and emits public Cache-Control + Vary
        anon_res = client.get("/api/v1/marketplace/homepage")
        assert anon_res.status_code == 200
        assert "public," in anon_res.headers.get("cache-control", "")
        assert "Authorization" in anon_res.headers.get("vary", "")
        assert len(marketplace_cache._entries) > 0

        # 2. Buyer adds listing_a to wishlist -> authenticated GET must NOT leak into public cache
        wish_res = client.post(
            f"/api/v1/users/me/wishlist/{listing_a['id']}",
            headers={"Authorization": f"Bearer {buyer_token}"},
        )
        assert wish_res.status_code == 200

        auth_res = client.get(
            "/api/v1/marketplace/homepage",
            headers={"Authorization": f"Bearer {buyer_token}"},
        )
        assert auth_res.status_code == 200
        assert "no-store" in auth_res.headers.get("cache-control", "")
        auth_cards = [c for c in auth_res.json()["recent_deals"] if c["id"] == listing_a["id"]]
        assert auth_cards and auth_cards[0]["is_wishlisted"] is True

        anon_again = client.get("/api/v1/marketplace/homepage")
        anon_cards = [c for c in anon_again.json()["recent_deals"] if c["id"] == listing_a["id"]]
        assert anon_cards and anon_cards[0]["is_wishlisted"] is False

        # 3. Seller listing mutation immediately invalidates marketplace cache
        patch_res = client.patch(
            f"/api/v1/seller/listings/{listing_a['id']}",
            json={"title": "Updated Cached Title 2500"},
            headers={"Authorization": f"Bearer {seller_token}"},
        )
        assert patch_res.status_code == 200
        fresh_home = client.get("/api/v1/marketplace/homepage")
        titles = [c["title"] for c in fresh_home.json()["recent_deals"]]
        assert "Updated Cached Title 2500" in titles
    finally:
        invalidate_marketplace_cache()
