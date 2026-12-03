import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.security import decrypt_coupon_code, hash_coupon_code
from app.models.catalog import Brand, CatalogProduct, Category
from app.models.marketplace import CouponInventoryItem
from tests.test_marketplace_cart import _create_verified_user_and_login


def _seed_seller_catalog(db_session) -> dict[str, int]:
    cat = Category(
        slug="electronics-tech",
        name="Electronics & Tech",
        icon_key="electronics",
        display_order=1,
        is_active=True,
    )
    brand = Brand(
        slug="amazon",
        name="Amazon",
        logo_url="/brands/amazon.svg",
        description="Shopping and gift cards",
        is_featured=True,
        is_active=True,
    )
    db_session.add_all([cat, brand])
    db_session.flush()
    prod = CatalogProduct(
        slug="amazon-pay-gift-card",
        brand_id=brand.id,
        category_id=cat.id,
        name="Amazon Pay Gift Card",
        is_active=True,
    )
    db_session.add(prod)
    db_session.commit()
    return {"cat_id": cat.id, "brand_id": brand.id, "prod_id": prod.id}


def test_become_seller_role_transition_and_rbac_enforcement(client, db_session, captured_emails):
    _seed_seller_catalog(db_session)
    buyer_token, _ = _create_verified_user_and_login(
        client,
        captured_emails,
        "regular.buyer@example.com",
        "Regular Buyer",
    )

    # Buyer has no seller profile yet and cannot access seller routes
    status_before = client.get(
        "/api/v1/seller/status",
        headers={"Authorization": f"Bearer {buyer_token}"},
    )
    assert status_before.status_code == 200
    assert status_before.json() is None

    denied_dash = client.get(
        "/api/v1/seller/dashboard",
        headers={"Authorization": f"Bearer {buyer_token}"},
    )
    assert denied_dash.status_code == 403

    # Reject role escalation fields or unaccepted terms
    bad_terms = client.post(
        "/api/v1/seller/activate",
        headers={"Authorization": f"Bearer {buyer_token}"},
        json={
            "display_name": "Evil Seller",
            "accepted_seller_terms": False,
        },
    )
    assert bad_terms.status_code == 422

    bad_extra = client.post(
        "/api/v1/seller/activate",
        headers={"Authorization": f"Bearer {buyer_token}"},
        json={
            "display_name": "Evil Seller",
            "accepted_seller_terms": True,
            "roles": ["ADMIN"],
        },
    )
    assert bad_extra.status_code == 422

    # Valid activation grants SELLER while retaining BUYER
    activated = client.post(
        "/api/v1/seller/activate",
        headers={"Authorization": f"Bearer {buyer_token}"},
        json={
            "display_name": "Verified Deals Corner",
            "bio": "Unused rewards sold transparently",
            "accepted_seller_terms": True,
        },
    )
    assert activated.status_code == 200
    data = activated.json()
    assert set(data["user"]["roles"]) == {"BUYER", "SELLER"}
    assert data["seller_profile"]["display_name"] == "Verified Deals Corner"
    assert data["seller_profile"]["seller_status"] == "ACTIVE"

    seller_token = data["access_token"]
    dash = client.get(
        "/api/v1/seller/dashboard",
        headers={"Authorization": f"Bearer {seller_token}"},
    )
    assert dash.status_code == 200
    assert dash.json()["total_listings"] == 0

    # Seller activation notification recorded on backend
    notifs = client.get(
        "/api/v1/users/me/notifications",
        headers={"Authorization": f"Bearer {seller_token}"},
    )
    assert notifs.status_code == 200
    assert any(n["notification_type"] == "SELLER_ACTIVATED" for n in notifs.json()["items"])


def test_seller_listing_encryption_validation_and_ownership_isolation(
    client, db_session, captured_emails
):
    ids = _seed_seller_catalog(db_session)

    # Create Seller A
    token_a, _ = _create_verified_user_and_login(
        client, captured_emails, "sellera@example.com", "Seller A"
    )
    act_a = client.post(
        "/api/v1/seller/activate",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"display_name": "Store A", "accepted_seller_terms": True},
    )
    assert act_a.status_code == 200
    token_a = act_a.json()["access_token"]

    # Create Seller B
    token_b, _ = _create_verified_user_and_login(
        client, captured_emails, "sellerb@example.com", "Seller B"
    )
    act_b = client.post(
        "/api/v1/seller/activate",
        headers={"Authorization": f"Bearer {token_b}"},
        json={"display_name": "Store B", "accepted_seller_terms": True},
    )
    assert act_b.status_code == 200
    token_b = act_b.json()["access_token"]

    future_exp = (datetime.now(timezone.utc) + timedelta(days=45)).isoformat()
    past_exp = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()

    # Invalid listing cases rejected
    invalid_cases = [
        # Selling price above face value
        {
            "category_id": ids["cat_id"],
            "brand_id": ids["brand_id"],
            "title": "Bad Price Gift Card",
            "short_description": "This price exceeds face value intentionally.",
            "coupon_type": "GIFT_CARD",
            "face_value": 100.00,
            "selling_price": 120.00,
            "expires_at": future_exp,
            "terms_and_conditions": "Valid only for testing negative case.",
            "is_transferable_declared": True,
            "coupon_codes": ["TEST-BAD-1111"],
            "publish_immediately": True,
        },
        # Past expiry
        {
            "category_id": ids["cat_id"],
            "brand_id": ids["brand_id"],
            "title": "Expired Gift Card",
            "short_description": "This expiry timestamp is in the past.",
            "coupon_type": "GIFT_CARD",
            "face_value": 200.00,
            "selling_price": 150.00,
            "expires_at": past_exp,
            "terms_and_conditions": "Valid only for testing expired case.",
            "is_transferable_declared": True,
            "coupon_codes": ["TEST-EXP-2222"],
            "publish_immediately": True,
        },
        # Duplicate code inside same listing
        {
            "category_id": ids["cat_id"],
            "brand_id": ids["brand_id"],
            "title": "Duplicate Codes Gift Card",
            "short_description": "Repeated code within single creation payload.",
            "coupon_type": "GIFT_CARD",
            "face_value": 200.00,
            "selling_price": 150.00,
            "expires_at": future_exp,
            "terms_and_conditions": "Valid only for testing duplicate validation.",
            "is_transferable_declared": True,
            "coupon_codes": ["DUP-CODE-1111", "dup-code-1111"],
            "publish_immediately": True,
        },
    ]
    for bad_payload in invalid_cases:
        res = client.post(
            "/api/v1/seller/listings",
            headers={"Authorization": f"Bearer {token_a}"},
            json=bad_payload,
        )
        assert res.status_code == 422

    # Valid listing creation by Seller A
    secret_code_1 = "AMZN-LIVE-9876-WXYZ"
    secret_code_2 = "AMZN-LIVE-5432-UVWX"
    created = client.post(
        "/api/v1/seller/listings",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "category_id": ids["cat_id"],
            "brand_id": ids["brand_id"],
            "catalog_product_id": ids["prod_id"],
            "title": "Amazon Digital Voucher 1000",
            "short_description": "Legitimate Amazon Pay gift balance code for fast redemption.",
            "coupon_type": "GIFT_CARD",
            "face_value": 1000.00,
            "selling_price": 880.00,
            "expires_at": future_exp,
            "terms_and_conditions": "Redeemable once in Amazon Pay gift card wallet.",
            "usage_restrictions": "Valid across India account balances.",
            "is_transferable_declared": True,
            "coupon_codes": [secret_code_1, secret_code_2],
            "publish_immediately": True,
        },
    )
    assert created.status_code == 201
    listing_data = created.json()
    listing_id = listing_data["id"]
    assert listing_data["listing_status"] == "ACTIVE"
    assert listing_data["available_quantity"] == 2

    # Encrypted at rest check in DB
    db_units = (
        db_session.execute(
            select(CouponInventoryItem)
            .where(CouponInventoryItem.listing_id == listing_id)
            .order_by(CouponInventoryItem.id.asc())
        )
        .scalars()
        .all()
    )
    assert len(db_units) == 2
    assert db_units[0].code_ciphertext != secret_code_1
    assert secret_code_1 not in db_units[0].code_ciphertext
    assert decrypt_coupon_code(db_units[0].code_ciphertext) == secret_code_1
    assert db_units[0].code_hash == hash_coupon_code(secret_code_1)
    assert "WXYZ" in db_units[0].code_hint
    assert "9876" not in db_units[0].code_hint

    # Inventory endpoint returns hints only (never ciphertext/plaintext)
    inv_res = client.get(
        f"/api/v1/seller/listings/{listing_id}/inventory",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert inv_res.status_code == 200
    raw_inv = json.dumps(inv_res.json())
    assert secret_code_1 not in raw_inv
    assert secret_code_2 not in raw_inv
    assert "code_ciphertext" not in raw_inv

    # Cross-seller isolation: Seller B cannot pause or view inventory of Seller A's listing
    b_inv = client.get(
        f"/api/v1/seller/listings/{listing_id}/inventory",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert b_inv.status_code == 403

    b_patch = client.patch(
        f"/api/v1/seller/listings/{listing_id}",
        headers={"Authorization": f"Bearer {token_b}"},
        json={"listing_status": "PAUSED"},
    )
    assert b_patch.status_code == 403

    # Seller A pauses listing -> removed from public search; reactivates -> visible again
    a_pause = client.patch(
        f"/api/v1/seller/listings/{listing_id}",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"listing_status": "PAUSED"},
    )
    assert a_pause.status_code == 200
    assert a_pause.json()["listing_status"] == "PAUSED"

    pub_search = client.get("/api/v1/marketplace/listings?q=Amazon+Digital+Voucher+1000")
    assert pub_search.status_code == 200
    assert pub_search.json()["total"] == 0

    a_resume = client.patch(
        f"/api/v1/seller/listings/{listing_id}",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"listing_status": "ACTIVE"},
    )
    assert a_resume.status_code == 200
    pub_search_2 = client.get("/api/v1/marketplace/listings?q=Amazon+Digital+Voucher+1000")
    assert pub_search_2.json()["total"] == 1
