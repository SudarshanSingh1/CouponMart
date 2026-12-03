import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import razorpay
from sqlalchemy import func, select

from app.core.config import settings
from app.models.auth_audit_event import AuthAuditEvent
from app.models.commerce import Order, PaymentRecord, PaymentWebhookEvent
from app.models.marketplace import CouponInventoryItem, CouponListing, UserNotification
from app.services import order_service, payment_service
from tests.test_marketplace_cart import _create_verified_user_and_login, _seed_catalog_entities


def _sign_payment(order_id: str, payment_id: str, secret: str) -> str:
    payload = f"{order_id}|{payment_id}".encode("utf-8")
    return hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()


def _sign_webhook(raw_body: bytes, secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()


class _FakeOrdersAPI:
    def __init__(self, state: dict):
        self._state = state

    def create(self, data: dict, timeout: int = 10) -> dict:
        self._state["order_create_calls"].append(data)
        self._state["seq"] += 1
        rzp_id = f"order_rzp_mock_{self._state['seq']}"
        return {
            "id": rzp_id,
            "amount": data["amount"],
            "currency": data["currency"],
            "receipt": data["receipt"],
            "status": "created",
        }


class _FakePaymentsAPI:
    def __init__(self, state: dict):
        self._state = state

    def fetch(self, payment_id: str, timeout: int = 10) -> dict:
        self._state["payment_fetch_calls"].append(payment_id)
        if payment_id in self._state["payment_responses"]:
            return self._state["payment_responses"][payment_id]
        return {
            "id": payment_id,
            "order_id": self._state.get("default_order_id", ""),
            "amount": self._state.get("default_amount", 0),
            "currency": self._state.get("default_currency", "INR"),
            "status": self._state.get("default_status", "captured"),
        }


class _FakeRazorpayClient:
    def __init__(self, key_id: str, key_secret: str, state: dict):
        self.utility = razorpay.Client(auth=(key_id, key_secret)).utility
        self.order = _FakeOrdersAPI(state)
        self.payment = _FakePaymentsAPI(state)


def _setup_marketplace_and_cart(
    client,
    db_session,
    captured_emails,
    monkeypatch,
    *,
    selling_price: float = 435.50,
    face_value: float = 500.00,
    codes: list[str] | None = None,
    configure_razorpay: bool = True,
):
    if codes is None:
        codes = ["AMZN-RZP-1001", "AMZN-RZP-1002"]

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

    key_id = "rzp_test_couponmart_123"
    key_secret = "rzp_test_secret_abc987654"
    webhook_secret = "whsec_couponmart_secret_xyz"

    if configure_razorpay:
        monkeypatch.setattr(settings, "RAZORPAY_KEY_ID", key_id)
        monkeypatch.setattr(settings, "RAZORPAY_KEY_SECRET", key_secret)
        monkeypatch.setattr(settings, "RAZORPAY_WEBHOOK_SECRET", webhook_secret)
        monkeypatch.setattr(
            payment_service,
            "get_razorpay_client",
            lambda: _FakeRazorpayClient(key_id, key_secret, state),
        )

    catalog_ids = _seed_catalog_entities(db_session)
    seller_token, seller_user = _create_verified_user_and_login(
        client, captured_emails, "seller.rzp@example.com", "RZP Seller Store"
    )
    act = client.post(
        "/api/v1/seller/activate",
        headers={"Authorization": f"Bearer {seller_token}"},
        json={"display_name": "RZP Seller Store", "accepted_seller_terms": True},
    )
    assert act.status_code == 200
    seller_token = act.json()["access_token"]

    expiry = (datetime.now(timezone.utc) + timedelta(days=60)).isoformat()
    lst_res = client.post(
        "/api/v1/seller/listings",
        headers={"Authorization": f"Bearer {seller_token}"},
        json={
            "category_id": catalog_ids["electronics_id"],
            "brand_id": catalog_ids["amazon_id"],
            "catalog_product_id": catalog_ids["amzn_gc_id"],
            "title": "Amazon Pay Voucher Pack",
            "short_description": "Verified Amazon Pay gift balance coupon.",
            "coupon_type": "GIFT_CARD",
            "face_value": face_value,
            "selling_price": selling_price,
            "expires_at": expiry,
            "terms_and_conditions": "Applicable across eligible purchases.",
            "is_transferable_declared": True,
            "coupon_codes": codes,
            "publish_immediately": True,
        },
    )
    assert lst_res.status_code == 201
    listing = lst_res.json()

    buyer_token, buyer_user = _create_verified_user_and_login(
        client, captured_emails, "buyer.rzp@example.com", "RZP Buyer"
    )
    add_cart = client.post(
        "/api/v1/cart/items",
        headers={
            "Authorization": f"Bearer {buyer_token}",
            "Origin": "http://localhost:3000",
        },
        json={"listing_id": listing["id"], "quantity": 1},
    )
    assert add_cart.status_code == 200

    return {
        "state": state,
        "key_id": key_id,
        "key_secret": key_secret,
        "webhook_secret": webhook_secret,
        "listing": listing,
        "seller_token": seller_token,
        "seller_user": seller_user,
        "buyer_token": buyer_token,
        "buyer_user": buyer_user,
    }


def test_missing_razorpay_credentials_returns_503(client, db_session, captured_emails, monkeypatch):
    ctx = _setup_marketplace_and_cart(
        client, db_session, captured_emails, monkeypatch, configure_razorpay=False
    )
    cfg = client.get("/api/v1/payments/config")
    assert cfg.status_code == 200
    assert cfg.json()["configured"] is False
    assert cfg.json()["webhook_configured"] is False
    assert cfg.json()["key_id"] is None

    res = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "missing-creds-key-1"},
    )
    assert res.status_code == 503
    assert res.json()["error_code"] == "PAYMENT_GATEWAY_NOT_CONFIGURED"


def test_payment_config_exposes_only_public_key_id(
    client, db_session, captured_emails, monkeypatch
):
    ctx = _setup_marketplace_and_cart(client, db_session, captured_emails, monkeypatch)
    cfg = client.get("/api/v1/payments/config")
    assert cfg.status_code == 200
    body = cfg.json()
    assert body["provider"] == "razorpay"
    assert body["configured"] is True
    assert body["webhook_configured"] is True
    assert body["currency"] == "INR"
    assert body["key_id"] == ctx["key_id"]

    raw_text = json.dumps(body)
    assert ctx["key_secret"] not in raw_text
    assert ctx["webhook_secret"] not in raw_text


def test_to_subunits_and_create_razorpay_order_reserves_inventory(
    client, db_session, captured_emails, monkeypatch
):
    assert payment_service.to_subunits(Decimal("123.45")) == 12345
    assert payment_service.to_subunits(Decimal("0.01")) == 1
    assert payment_service.to_subunits(Decimal("435.505")) == 43551

    ctx = _setup_marketplace_and_cart(
        client, db_session, captured_emails, monkeypatch, selling_price=123.45
    )
    res = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "create-order-key-123", "notes": "Fast delivery"},
    )
    assert res.status_code == 201
    data = res.json()
    assert data["razorpay_key_id"] == ctx["key_id"]
    assert data["razorpay_order_id"] == "order_rzp_mock_1"
    assert data["amount_subunits"] == 12345
    assert Decimal(str(data["amount"])) == Decimal("123.45")
    assert data["currency"] == "INR"
    assert data["order"]["order_status"] == "PENDING_PAYMENT"
    assert data["order"]["payment_records"][0]["payment_status"] == "CREATED"
    assert data["order"]["reservation_expires_at"] is not None

    # Cart should be converted/empty and inventory reserved
    cart_res = client.get("/api/v1/cart", headers={"Authorization": f"Bearer {ctx['buyer_token']}"})
    assert cart_res.json()["total_quantity"] == 0
    inv = (
        db_session.execute(
            select(CouponInventoryItem).where(
                CouponInventoryItem.listing_id == ctx["listing"]["id"]
            )
        )
        .scalars()
        .all()
    )
    assert sorted(i.inventory_status for i in inv) == ["AVAILABLE", "RESERVED"]


def test_create_order_rejects_empty_cart_out_of_range_and_wrong_currency(
    client, db_session, captured_emails, monkeypatch
):
    ctx = _setup_marketplace_and_cart(
        client, db_session, captured_emails, monkeypatch, selling_price=123.45
    )

    # Unsupported currency configured
    monkeypatch.setattr(settings, "RAZORPAY_CURRENCY", "USD")
    monkeypatch.setattr(settings, "RAZORPAY_MIN_AMOUNT_INR", 1)
    bad_cur = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "wrong-currency-key"},
    )
    assert bad_cur.status_code == 400
    assert bad_cur.json()["error_code"] == "INVALID_CURRENCY"

    # Out of permitted range
    monkeypatch.setattr(settings, "RAZORPAY_CURRENCY", "INR")
    monkeypatch.setattr(settings, "RAZORPAY_MIN_AMOUNT_INR", 200)
    too_low = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "amount-too-low-key"},
    )
    assert too_low.status_code == 400
    assert too_low.json()["error_code"] == "AMOUNT_OUT_OF_RANGE"

    # Empty cart
    monkeypatch.setattr(settings, "RAZORPAY_MIN_AMOUNT_INR", 1)
    buyer2_token, _ = _create_verified_user_and_login(
        client, captured_emails, "empty.buyer@example.com", "Empty Buyer"
    )
    empty_res = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {buyer2_token}"},
        json={"idempotency_key": "empty-cart-key-1"},
    )
    assert empty_res.status_code == 400
    assert empty_res.json()["error_code"] == "EMPTY_CART"


def test_create_order_rejects_insufficient_inventory_and_self_purchase(
    client, db_session, captured_emails, monkeypatch
):
    ctx = _setup_marketplace_and_cart(
        client,
        db_session,
        captured_emails,
        monkeypatch,
        codes=["SINGLE-UNIT-CODE"],
    )
    # Buyer 2 also adds the single unit before Buyer 1 reserves it
    buyer2_token, _ = _create_verified_user_and_login(
        client, captured_emails, "race.buyer@example.com", "Race Buyer"
    )
    assert (
        client.post(
            "/api/v1/cart/items",
            headers={"Authorization": f"Bearer {buyer2_token}", "Origin": "http://localhost:3000"},
            json={"listing_id": ctx["listing"]["id"], "quantity": 1},
        ).status_code
        == 200
    )

    first_res = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "race-winner-key-1"},
    )
    assert first_res.status_code == 201

    second_res = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {buyer2_token}"},
        json={"idempotency_key": "race-loser-key-2"},
    )
    assert second_res.status_code == 409
    assert second_res.json()["error_code"] == "INSUFFICIENT_INVENTORY"

    # Self-purchase block
    self_add = client.post(
        "/api/v1/cart/items",
        headers={
            "Authorization": f"Bearer {ctx['seller_token']}",
            "Origin": "http://localhost:3000",
        },
        json={"listing_id": ctx["listing"]["id"], "quantity": 1},
    )
    assert self_add.status_code == 400
    assert self_add.json()["error_code"] == "SELF_PURCHASE_FORBIDDEN"


def test_verify_payment_rejects_invalid_signature_without_fulfilling(
    client, db_session, captured_emails, monkeypatch
):
    ctx = _setup_marketplace_and_cart(client, db_session, captured_emails, monkeypatch)
    created = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "bad-sig-key-1"},
    ).json()

    ver = client.post(
        "/api/v1/payments/razorpay/verify",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={
            "order_id": created["order"]["id"],
            "razorpay_order_id": created["razorpay_order_id"],
            "razorpay_payment_id": "pay_mock_forged_1",
            "razorpay_signature": "0" * 64,
        },
    )
    assert ver.status_code == 400
    assert ver.json()["error_code"] == "INVALID_PAYMENT_SIGNATURE"

    coupons = client.get(
        "/api/v1/users/me/coupons", headers={"Authorization": f"Bearer {ctx['buyer_token']}"}
    )
    assert coupons.status_code == 200
    assert coupons.json()[0]["revealed_codes"] == []
    assert "AMZN-RZP-1001" not in json.dumps(coupons.json())


def test_verify_payment_captures_and_unlocks_decrypted_codes(
    client, db_session, captured_emails, monkeypatch
):
    ctx = _setup_marketplace_and_cart(
        client, db_session, captured_emails, monkeypatch, selling_price=435.50
    )
    created = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "capture-success-key-1"},
    ).json()
    rzp_order_id = created["razorpay_order_id"]
    rzp_payment_id = "pay_rzp_captured_001"
    sig = _sign_payment(rzp_order_id, rzp_payment_id, ctx["key_secret"])

    ctx["state"]["payment_responses"][rzp_payment_id] = {
        "id": rzp_payment_id,
        "order_id": rzp_order_id,
        "amount": 43550,
        "currency": "INR",
        "status": "captured",
    }

    ver = client.post(
        "/api/v1/payments/razorpay/verify",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={
            "order_id": created["order"]["id"],
            "razorpay_order_id": rzp_order_id,
            "razorpay_payment_id": rzp_payment_id,
            "razorpay_signature": sig,
        },
    )
    assert ver.status_code == 200
    order_out = ver.json()
    assert order_out["order_status"] == "COMPLETED"
    assert order_out["paid_at"] is not None
    assert order_out["payment_records"][0]["payment_status"] == "CAPTURED"
    assert order_out["payment_records"][0]["provider_signature_verified"] is True

    inv = (
        db_session.execute(
            select(CouponInventoryItem).where(
                CouponInventoryItem.listing_id == ctx["listing"]["id"]
            )
        )
        .scalars()
        .all()
    )
    sold = [i for i in inv if i.inventory_status == "SOLD"]
    assert len(sold) == 1
    assert sold[0].sold_at is not None

    coupons = client.get(
        "/api/v1/users/me/coupons", headers={"Authorization": f"Bearer {ctx['buyer_token']}"}
    )
    assert coupons.status_code == 200
    assert coupons.json()[0]["code_release_status"] == "AVAILABLE_FOR_REDEMPTION"
    assert coupons.json()[0]["revealed_codes"] == ["AMZN-RZP-1001"]


def test_verify_payment_rejects_amount_and_currency_mismatch(
    client, db_session, captured_emails, monkeypatch
):
    ctx = _setup_marketplace_and_cart(
        client, db_session, captured_emails, monkeypatch, selling_price=435.50
    )
    created = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "mismatch-key-1"},
    ).json()
    rzp_order_id = created["razorpay_order_id"]

    pay_bad_amt = "pay_rzp_bad_amt"
    ctx["state"]["payment_responses"][pay_bad_amt] = {
        "id": pay_bad_amt,
        "order_id": rzp_order_id,
        "amount": 100,
        "currency": "INR",
        "status": "captured",
    }
    res_amt = client.post(
        "/api/v1/payments/razorpay/verify",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={
            "order_id": created["order"]["id"],
            "razorpay_order_id": rzp_order_id,
            "razorpay_payment_id": pay_bad_amt,
            "razorpay_signature": _sign_payment(rzp_order_id, pay_bad_amt, ctx["key_secret"]),
        },
    )
    assert res_amt.status_code == 400
    assert res_amt.json()["error_code"] == "PAYMENT_MISMATCH"

    pay_bad_cur = "pay_rzp_bad_cur"
    ctx["state"]["payment_responses"][pay_bad_cur] = {
        "id": pay_bad_cur,
        "order_id": rzp_order_id,
        "amount": 43550,
        "currency": "USD",
        "status": "captured",
    }
    res_cur = client.post(
        "/api/v1/payments/razorpay/verify",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={
            "order_id": created["order"]["id"],
            "razorpay_order_id": rzp_order_id,
            "razorpay_payment_id": pay_bad_cur,
            "razorpay_signature": _sign_payment(rzp_order_id, pay_bad_cur, ctx["key_secret"]),
        },
    )
    assert res_cur.status_code == 400
    assert res_cur.json()["error_code"] == "PAYMENT_MISMATCH"


def test_verify_payment_handles_authorized_and_failed_remote_status(
    client, db_session, captured_emails, monkeypatch
):
    ctx = _setup_marketplace_and_cart(
        client, db_session, captured_emails, monkeypatch, selling_price=300.00
    )
    created = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "auth-status-key-1"},
    ).json()
    rzp_order_id = created["razorpay_order_id"]

    pay_auth = "pay_rzp_auth_1"
    ctx["state"]["payment_responses"][pay_auth] = {
        "id": pay_auth,
        "order_id": rzp_order_id,
        "amount": 30000,
        "currency": "INR",
        "status": "authorized",
    }
    auth_res = client.post(
        "/api/v1/payments/razorpay/verify",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={
            "order_id": created["order"]["id"],
            "razorpay_order_id": rzp_order_id,
            "razorpay_payment_id": pay_auth,
            "razorpay_signature": _sign_payment(rzp_order_id, pay_auth, ctx["key_secret"]),
        },
    )
    assert auth_res.status_code == 200
    assert auth_res.json()["order_status"] == "PENDING_PAYMENT"
    assert auth_res.json()["payment_records"][0]["payment_status"] == "AUTHORIZED"

    pay_fail = "pay_rzp_failed_1"
    ctx["state"]["payment_responses"][pay_fail] = {
        "id": pay_fail,
        "order_id": rzp_order_id,
        "amount": 30000,
        "currency": "INR",
        "status": "failed",
        "error_code": "BAD_REQUEST_ERROR",
        "error_description": "Bank declined authorization.",
    }
    fail_res = client.post(
        "/api/v1/payments/razorpay/verify",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={
            "order_id": created["order"]["id"],
            "razorpay_order_id": rzp_order_id,
            "razorpay_payment_id": pay_fail,
            "razorpay_signature": _sign_payment(rzp_order_id, pay_fail, ctx["key_secret"]),
        },
    )
    assert fail_res.status_code == 400
    assert fail_res.json()["error_code"] == "PAYMENT_FAILED"


def test_fail_callback_and_payment_failed_webhook(client, db_session, captured_emails, monkeypatch):
    ctx = _setup_marketplace_and_cart(client, db_session, captured_emails, monkeypatch)
    created = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "fail-callback-key-1"},
    ).json()

    dismissed = client.post(
        "/api/v1/payments/razorpay/fail",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={
            "order_id": created["order"]["id"],
            "razorpay_order_id": created["razorpay_order_id"],
            "error_code": "CHECKOUT_DISMISSED",
            "error_description": "Modal dismissed",
            "cancelled_by_user": True,
        },
    )
    assert dismissed.status_code == 200
    assert dismissed.json()["order_status"] == "PENDING_PAYMENT"
    assert dismissed.json()["payment_records"][0]["payment_status"] == "PENDING"

    failed_cb = client.post(
        "/api/v1/payments/razorpay/fail",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={
            "order_id": created["order"]["id"],
            "razorpay_order_id": created["razorpay_order_id"],
            "razorpay_payment_id": "pay_failed_cb_1",
            "error_code": "GATEWAY_ERROR",
            "error_description": "UPI collect timed out.",
            "cancelled_by_user": False,
        },
    )
    assert failed_cb.status_code == 200
    assert failed_cb.json()["order_status"] == "PAYMENT_FAILED"
    assert failed_cb.json()["payment_records"][0]["payment_status"] == "FAILED"


def test_buyer_cancel_unpaid_and_completed_orders(client, db_session, captured_emails, monkeypatch):
    ctx = _setup_marketplace_and_cart(
        client, db_session, captured_emails, monkeypatch, codes=["SINGLE-CANCEL-1"]
    )
    created = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "cancel-test-key-1"},
    ).json()

    cancel = client.post(
        f"/api/v1/orders/{created['order']['id']}/cancel",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
    )
    assert cancel.status_code == 200
    assert cancel.json()["order_status"] == "CANCELLED"
    assert cancel.json()["payment_records"][0]["payment_status"] == "CANCELLED"

    # Single-unit listing should flip back from SOLD_OUT -> ACTIVE and unit AVAILABLE
    db_session.expire_all()
    lst = db_session.execute(
        select(CouponListing).where(CouponListing.id == ctx["listing"]["id"])
    ).scalar_one()
    inv = db_session.execute(
        select(CouponInventoryItem).where(CouponInventoryItem.listing_id == ctx["listing"]["id"])
    ).scalar_one()
    assert lst.listing_status == "ACTIVE"
    assert inv.inventory_status == "AVAILABLE"
    assert inv.reserved_until is None
    assert inv.order_item_id is None


def test_webhook_rejects_invalid_and_missing_signature(
    client, db_session, captured_emails, monkeypatch
):
    _setup_marketplace_and_cart(client, db_session, captured_emails, monkeypatch)
    body = json.dumps({"event": "payment.captured", "payload": {}}).encode("utf-8")

    missing = client.post(
        "/api/v1/payments/razorpay/webhook",
        content=body,
        headers={"Content-Type": "application/json"},
    )
    assert missing.status_code == 400
    assert missing.json()["error_code"] == "INVALID_WEBHOOK_SIGNATURE"

    wrong = client.post(
        "/api/v1/payments/razorpay/webhook",
        content=body,
        headers={
            "Content-Type": "application/json",
            "X-Razorpay-Signature": "deadbeef" * 8,
            "X-Razorpay-Event-Id": "evt_bad_1",
        },
    )
    assert wrong.status_code == 400
    assert wrong.json()["error_code"] == "INVALID_WEBHOOK_SIGNATURE"
    assert db_session.execute(select(func.count(PaymentWebhookEvent.id))).scalar_one() == 0


def test_webhook_duplicate_delivery_is_idempotent(client, db_session, captured_emails, monkeypatch):
    ctx = _setup_marketplace_and_cart(client, db_session, captured_emails, monkeypatch)
    created = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "dup-webhook-key-1"},
    ).json()

    raw_body = json.dumps(
        {
            "event": "payment.captured",
            "created_at": int(datetime.now(timezone.utc).timestamp()),
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_wh_dup_1",
                        "order_id": created["razorpay_order_id"],
                        "amount": created["amount_subunits"],
                        "currency": "INR",
                        "status": "captured",
                    }
                }
            },
        }
    ).encode("utf-8")
    sig = _sign_webhook(raw_body, ctx["webhook_secret"])
    headers = {
        "Content-Type": "application/json",
        "X-Razorpay-Signature": sig,
        "X-Razorpay-Event-Id": "evt_dup_001",
    }

    wh1 = client.post("/api/v1/payments/razorpay/webhook", content=raw_body, headers=headers)
    wh2 = client.post("/api/v1/payments/razorpay/webhook", content=raw_body, headers=headers)
    assert wh1.status_code == 200
    assert wh1.json()["status"] == "processed"
    assert wh2.status_code == 200
    assert wh2.json()["status"] == "duplicate_ignored"

    notif_count = db_session.execute(
        select(func.count(UserNotification.id)).where(
            UserNotification.user_id == ctx["buyer_user"]["id"],
            UserNotification.notification_type == "ORDER_CONFIRMED",
        )
    ).scalar_one()
    assert notif_count == 1


def test_webhook_before_callback_completes_order_idempotently(
    client, db_session, captured_emails, monkeypatch
):
    ctx = _setup_marketplace_and_cart(client, db_session, captured_emails, monkeypatch)
    created = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "wh-first-key-1"},
    ).json()
    rzp_order_id = created["razorpay_order_id"]
    rzp_payment_id = "pay_wh_first_001"

    raw_body = json.dumps(
        {
            "event": "order.paid",
            "created_at": int(datetime.now(timezone.utc).timestamp()),
            "payload": {
                "order": {
                    "entity": {
                        "id": rzp_order_id,
                        "amount_paid": created["amount_subunits"],
                        "currency": "INR",
                        "status": "paid",
                    }
                },
                "payment": {
                    "entity": {
                        "id": rzp_payment_id,
                        "order_id": rzp_order_id,
                        "amount": created["amount_subunits"],
                        "currency": "INR",
                        "status": "captured",
                    }
                },
            },
        }
    ).encode("utf-8")

    wh = client.post(
        "/api/v1/payments/razorpay/webhook",
        content=raw_body,
        headers={
            "Content-Type": "application/json",
            "X-Razorpay-Signature": _sign_webhook(raw_body, ctx["webhook_secret"]),
            "X-Razorpay-Event-Id": "evt_order_paid_first",
        },
    )
    assert wh.status_code == 200
    assert wh.json()["status"] == "processed"

    # Subsequent browser callback sees fulfilled order & verifies signature cleanly.
    ver = client.post(
        "/api/v1/payments/razorpay/verify",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={
            "order_id": created["order"]["id"],
            "razorpay_order_id": rzp_order_id,
            "razorpay_payment_id": rzp_payment_id,
            "razorpay_signature": _sign_payment(rzp_order_id, rzp_payment_id, ctx["key_secret"]),
        },
    )
    assert ver.status_code == 200
    assert ver.json()["order_status"] == "COMPLETED"
    assert ver.json()["payment_records"][0]["provider_signature_verified"] is True


def test_callback_before_webhook_keeps_idempotency(
    client, db_session, captured_emails, monkeypatch
):
    ctx = _setup_marketplace_and_cart(client, db_session, captured_emails, monkeypatch)
    created = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "cb-first-key-1"},
    ).json()
    rzp_order_id = created["razorpay_order_id"]
    rzp_payment_id = "pay_cb_first_001"
    ctx["state"]["payment_responses"][rzp_payment_id] = {
        "id": rzp_payment_id,
        "order_id": rzp_order_id,
        "amount": created["amount_subunits"],
        "currency": "INR",
        "status": "captured",
    }

    ver = client.post(
        "/api/v1/payments/razorpay/verify",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={
            "order_id": created["order"]["id"],
            "razorpay_order_id": rzp_order_id,
            "razorpay_payment_id": rzp_payment_id,
            "razorpay_signature": _sign_payment(rzp_order_id, rzp_payment_id, ctx["key_secret"]),
        },
    )
    assert ver.status_code == 200
    assert ver.json()["order_status"] == "COMPLETED"

    raw_body = json.dumps(
        {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": rzp_payment_id,
                        "order_id": rzp_order_id,
                        "amount": created["amount_subunits"],
                        "currency": "INR",
                        "status": "captured",
                    }
                }
            },
        }
    ).encode("utf-8")
    wh = client.post(
        "/api/v1/payments/razorpay/webhook",
        content=raw_body,
        headers={
            "Content-Type": "application/json",
            "X-Razorpay-Signature": _sign_webhook(raw_body, ctx["webhook_secret"]),
            "X-Razorpay-Event-Id": "evt_after_verify",
        },
    )
    assert wh.status_code == 200
    assert wh.json()["status"] == "processed"
    audit_count = db_session.execute(
        select(func.count(AuthAuditEvent.id)).where(AuthAuditEvent.event_type == "PAYMENT_CAPTURED")
    ).scalar_one()
    assert audit_count == 1


def test_cancelled_order_never_resurrected_by_late_webhook(
    client, db_session, captured_emails, monkeypatch
):
    ctx = _setup_marketplace_and_cart(client, db_session, captured_emails, monkeypatch)
    created = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "cancel-late-wh-key"},
    ).json()

    cancel = client.post(
        f"/api/v1/orders/{created['order']['id']}/cancel",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
    )
    assert cancel.status_code == 200

    raw_body = json.dumps(
        {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_late_for_cancelled",
                        "order_id": created["razorpay_order_id"],
                        "amount": created["amount_subunits"],
                        "currency": "INR",
                        "status": "captured",
                    }
                }
            },
        }
    ).encode("utf-8")
    wh = client.post(
        "/api/v1/payments/razorpay/webhook",
        content=raw_body,
        headers={
            "Content-Type": "application/json",
            "X-Razorpay-Signature": _sign_webhook(raw_body, ctx["webhook_secret"]),
            "X-Razorpay-Event-Id": "evt_late_cancelled",
        },
    )
    assert wh.status_code == 200
    assert wh.json()["status"] == "ignored_cancelled_order"

    db_session.expire_all()
    order_row = db_session.execute(
        select(Order).where(Order.id == created["order"]["id"])
    ).scalar_one()
    assert order_row.order_status == "CANCELLED"
    inv = (
        db_session.execute(
            select(CouponInventoryItem).where(
                CouponInventoryItem.listing_id == ctx["listing"]["id"]
            )
        )
        .scalars()
        .all()
    )
    assert sorted(i.inventory_status for i in inv) == ["AVAILABLE", "AVAILABLE"]


def test_expired_reservation_cleanup_releases_stock(
    client, db_session, captured_emails, monkeypatch
):
    ctx = _setup_marketplace_and_cart(
        client, db_session, captured_emails, monkeypatch, codes=["EXPIRY-CODE-ONLY"]
    )
    created = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "expiry-key-1"},
    ).json()

    order_row = db_session.execute(
        select(Order).where(Order.id == created["order"]["id"])
    ).scalar_one()
    order_row.reservation_expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
    db_session.commit()

    released = order_service.release_expired_reservations(db_session)
    assert released == 1

    db_session.expire_all()
    refreshed_order = db_session.execute(
        select(Order).where(Order.id == created["order"]["id"])
    ).scalar_one()
    refreshed_payment = db_session.execute(
        select(PaymentRecord).where(PaymentRecord.order_id == created["order"]["id"])
    ).scalar_one()
    inv = db_session.execute(
        select(CouponInventoryItem).where(CouponInventoryItem.listing_id == ctx["listing"]["id"])
    ).scalar_one()

    assert refreshed_order.order_status == "CANCELLED"
    assert refreshed_payment.payment_status == "CANCELLED"
    assert inv.inventory_status == "AVAILABLE"
    assert inv.order_item_id is None


def test_retry_flow_after_payment_failure_succeeds(
    client, db_session, captured_emails, monkeypatch
):
    ctx = _setup_marketplace_and_cart(
        client, db_session, captured_emails, monkeypatch, selling_price=250.00
    )
    attempt1 = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "retry-flow-attempt-1"},
    ).json()
    order_id = attempt1["order"]["id"]

    fail_res = client.post(
        "/api/v1/payments/razorpay/fail",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={
            "order_id": order_id,
            "razorpay_order_id": attempt1["razorpay_order_id"],
            "error_code": "NETWORK_ERROR",
            "error_description": "UPI bank timeout",
            "cancelled_by_user": False,
        },
    )
    assert fail_res.status_code == 200
    assert fail_res.json()["order_status"] == "PAYMENT_FAILED"

    attempt2 = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "retry-flow-attempt-2", "order_id": order_id},
    )
    assert attempt2.status_code == 201
    rzp_order_2 = attempt2.json()["razorpay_order_id"]
    assert rzp_order_2 != attempt1["razorpay_order_id"]

    pay_2 = "pay_rzp_retry_success"
    ctx["state"]["payment_responses"][pay_2] = {
        "id": pay_2,
        "order_id": rzp_order_2,
        "amount": 25000,
        "currency": "INR",
        "status": "captured",
    }
    ver = client.post(
        "/api/v1/payments/razorpay/verify",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={
            "order_id": order_id,
            "razorpay_order_id": rzp_order_2,
            "razorpay_payment_id": pay_2,
            "razorpay_signature": _sign_payment(rzp_order_2, pay_2, ctx["key_secret"]),
        },
    )
    assert ver.status_code == 200
    assert ver.json()["order_status"] == "COMPLETED"
    assert len(ver.json()["payment_records"]) == 2


def test_order_ownership_isolation_across_buyers(client, db_session, captured_emails, monkeypatch):
    ctx = _setup_marketplace_and_cart(client, db_session, captured_emails, monkeypatch)
    created = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "isolation-order-key"},
    ).json()
    order_id = created["order"]["id"]
    rzp_order_id = created["razorpay_order_id"]

    attacker_token, _ = _create_verified_user_and_login(
        client, captured_emails, "attacker.buyer@example.com", "Attacker Buyer"
    )

    assert (
        client.post(
            "/api/v1/payments/razorpay/create-order",
            headers={"Authorization": f"Bearer {attacker_token}"},
            json={"idempotency_key": "hijack-retry-key", "order_id": order_id},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/payments/razorpay/verify",
            headers={"Authorization": f"Bearer {attacker_token}"},
            json={
                "order_id": order_id,
                "razorpay_order_id": rzp_order_id,
                "razorpay_payment_id": "pay_hijack_1",
                "razorpay_signature": "f" * 64,
            },
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/payments/razorpay/fail",
            headers={"Authorization": f"Bearer {attacker_token}"},
            json={"order_id": order_id, "error_description": "hijack"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/orders/{order_id}/cancel",
            headers={"Authorization": f"Bearer {attacker_token}"},
        ).status_code
        == 403
    )
    attacker_coupons = client.get(
        "/api/v1/users/me/coupons", headers={"Authorization": f"Bearer {attacker_token}"}
    )
    assert attacker_coupons.status_code == 200
    assert attacker_coupons.json() == []


def test_refund_webhook_updates_completed_order_to_refunded(
    client, db_session, captured_emails, monkeypatch
):
    ctx = _setup_marketplace_and_cart(client, db_session, captured_emails, monkeypatch)
    created = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "refund-wh-key"},
    ).json()
    rzp_order_id = created["razorpay_order_id"]
    rzp_payment_id = "pay_refund_target_1"
    ctx["state"]["payment_responses"][rzp_payment_id] = {
        "id": rzp_payment_id,
        "order_id": rzp_order_id,
        "amount": created["amount_subunits"],
        "currency": "INR",
        "status": "captured",
    }
    assert (
        client.post(
            "/api/v1/payments/razorpay/verify",
            headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
            json={
                "order_id": created["order"]["id"],
                "razorpay_order_id": rzp_order_id,
                "razorpay_payment_id": rzp_payment_id,
                "razorpay_signature": _sign_payment(
                    rzp_order_id, rzp_payment_id, ctx["key_secret"]
                ),
            },
        ).status_code
        == 200
    )

    refund_body = json.dumps(
        {
            "event": "refund.processed",
            "payload": {
                "payment": {
                    "entity": {
                        "id": rzp_payment_id,
                        "order_id": rzp_order_id,
                        "amount": created["amount_subunits"],
                        "currency": "INR",
                    }
                }
            },
        }
    ).encode("utf-8")
    wh = client.post(
        "/api/v1/payments/razorpay/webhook",
        content=refund_body,
        headers={
            "Content-Type": "application/json",
            "X-Razorpay-Signature": _sign_webhook(refund_body, ctx["webhook_secret"]),
            "X-Razorpay-Event-Id": "evt_refund_1",
        },
    )
    assert wh.status_code == 200
    assert wh.json()["status"] == "processed"

    db_session.expire_all()
    order_row = db_session.execute(
        select(Order).where(Order.id == created["order"]["id"])
    ).scalar_one()
    pay_row = db_session.execute(
        select(PaymentRecord).where(PaymentRecord.order_id == created["order"]["id"])
    ).scalar_one()
    assert order_row.order_status == "REFUNDED"
    assert pay_row.payment_status == "REFUNDED"


def test_order_detail_and_one_time_celebration_lifecycle(
    client, db_session, captured_emails, monkeypatch
):
    ctx = _setup_marketplace_and_cart(
        client, db_session, captured_emails, monkeypatch, selling_price=199.00
    )
    created = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "celebration-lifecycle-1"},
    ).json()
    order_id = created["order"]["id"]
    rzp_order_id = created["razorpay_order_id"]

    # Unpaid order cannot acknowledge celebration
    assert created["order"]["celebration_eligible"] is False
    unpaid_ack = client.post(
        f"/api/v1/orders/{order_id}/celebration/acknowledge",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"phase": "started"},
    )
    assert unpaid_ack.status_code == 409
    assert unpaid_ack.json()["error_code"] == "ORDER_NOT_COMPLETED"

    # Authorized-only payment must not enable celebration or unlock coupons
    pay_auth = "pay_rzp_auth_no_celebrate"
    ctx["state"]["payment_responses"][pay_auth] = {
        "id": pay_auth,
        "order_id": rzp_order_id,
        "amount": 19900,
        "currency": "INR",
        "status": "authorized",
    }
    auth_ver = client.post(
        "/api/v1/payments/razorpay/verify",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={
            "order_id": order_id,
            "razorpay_order_id": rzp_order_id,
            "razorpay_payment_id": pay_auth,
            "razorpay_signature": _sign_payment(rzp_order_id, pay_auth, ctx["key_secret"]),
        },
    )
    assert auth_ver.status_code == 200
    assert auth_ver.json()["celebration_eligible"] is False

    # Other buyers cannot view order or acknowledge celebration
    attacker_token, _ = _create_verified_user_and_login(
        client, captured_emails, "peek.buyer@example.com", "Peek Buyer"
    )
    assert (
        client.get(
            f"/api/v1/orders/{order_id}",
            headers={"Authorization": f"Bearer {attacker_token}"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/orders/{order_id}/celebration/acknowledge",
            headers={"Authorization": f"Bearer {attacker_token}"},
            json={"phase": "started"},
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/orders/{order_id + 9999}",
            headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        ).status_code
        == 404
    )

    # Verified captured payment marks celebration eligible once
    pay_cap = "pay_rzp_cap_celebrate_1"
    ctx["state"]["payment_responses"][pay_cap] = {
        "id": pay_cap,
        "order_id": rzp_order_id,
        "amount": 19900,
        "currency": "INR",
        "status": "captured",
    }
    ver = client.post(
        "/api/v1/payments/razorpay/verify",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={
            "order_id": order_id,
            "razorpay_order_id": rzp_order_id,
            "razorpay_payment_id": pay_cap,
            "razorpay_signature": _sign_payment(rzp_order_id, pay_cap, ctx["key_secret"]),
        },
    )
    assert ver.status_code == 200
    ver_body = ver.json()
    assert ver_body["order_status"] == "COMPLETED"
    assert ver_body["celebration_eligible"] is True
    assert ver_body["celebration_seen_at"] is None
    assert ver_body["payment_records"][0]["user_id"] == ctx["buyer_user"]["id"]
    assert ver_body["payment_records"][0]["captured_at"] is not None

    # Order-scoped coupons endpoint unlocks only after capture
    coupons = client.get(
        f"/api/v1/users/me/coupons?order_id={order_id}",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
    )
    assert coupons.status_code == 200
    assert len(coupons.json()) == 1
    assert coupons.json()[0]["revealed_codes"] == ["AMZN-RZP-1001"]
    assert (
        client.get(
            f"/api/v1/users/me/coupons?order_id={order_id}",
            headers={"Authorization": f"Bearer {attacker_token}"},
        ).json()
        == []
    )

    # First celebration start consumes eligibility permanently across refreshes/tabs
    ack_started = client.post(
        f"/api/v1/orders/{order_id}/celebration/acknowledge",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"phase": "started"},
    )
    assert ack_started.status_code == 200
    seen_ts = ack_started.json()["celebration_seen_at"]
    assert seen_ts is not None
    assert ack_started.json()["celebration_eligible"] is False

    refetch = client.get(
        f"/api/v1/orders/{order_id}",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
    )
    assert refetch.status_code == 200
    assert refetch.json()["celebration_eligible"] is False
    assert refetch.json()["celebration_seen_at"] == seen_ts

    ack_completed = client.post(
        f"/api/v1/orders/{order_id}/celebration/acknowledge",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"phase": "completed"},
    )
    assert ack_completed.status_code == 200
    assert ack_completed.json()["celebration_completed_at"] is not None
    assert ack_completed.json()["celebration_seen_at"] == seen_ts
    assert ack_completed.json()["celebration_eligible"] is False


def test_duplicate_provider_payment_id_and_inventory_mismatch_rejected(
    client, db_session, captured_emails, monkeypatch
):
    ctx = _setup_marketplace_and_cart(
        client,
        db_session,
        captured_emails,
        monkeypatch,
        selling_price=150.00,
        codes=["UNIT-DUP-1", "UNIT-DUP-2"],
    )
    order1 = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
        json={"idempotency_key": "dup-pay-id-order-1"},
    ).json()
    shared_pay_id = "pay_shared_unique_1"
    ctx["state"]["payment_responses"][shared_pay_id] = {
        "id": shared_pay_id,
        "order_id": order1["razorpay_order_id"],
        "amount": 15000,
        "currency": "INR",
        "status": "captured",
    }
    assert (
        client.post(
            "/api/v1/payments/razorpay/verify",
            headers={"Authorization": f"Bearer {ctx['buyer_token']}"},
            json={
                "order_id": order1["order"]["id"],
                "razorpay_order_id": order1["razorpay_order_id"],
                "razorpay_payment_id": shared_pay_id,
                "razorpay_signature": _sign_payment(
                    order1["razorpay_order_id"], shared_pay_id, ctx["key_secret"]
                ),
            },
        ).status_code
        == 200
    )

    # Buyer 2 creates Order 2; reusing shared_pay_id must fail unique constraint cleanly
    buyer2_token, _ = _create_verified_user_and_login(
        client, captured_emails, "buyer2.dup@example.com", "Buyer Two"
    )
    assert (
        client.post(
            "/api/v1/cart/items",
            headers={"Authorization": f"Bearer {buyer2_token}", "Origin": "http://localhost:3000"},
            json={"listing_id": ctx["listing"]["id"], "quantity": 1},
        ).status_code
        == 200
    )
    order2 = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers={"Authorization": f"Bearer {buyer2_token}"},
        json={"idempotency_key": "dup-pay-id-order-2"},
    ).json()

    ctx["state"]["payment_responses"][shared_pay_id] = {
        "id": shared_pay_id,
        "order_id": order2["razorpay_order_id"],
        "amount": 15000,
        "currency": "INR",
        "status": "captured",
    }
    dup_resp = client.post(
        "/api/v1/payments/razorpay/verify",
        headers={"Authorization": f"Bearer {buyer2_token}"},
        json={
            "order_id": order2["order"]["id"],
            "razorpay_order_id": order2["razorpay_order_id"],
            "razorpay_payment_id": shared_pay_id,
            "razorpay_signature": _sign_payment(
                order2["razorpay_order_id"], shared_pay_id, ctx["key_secret"]
            ),
        },
    )
    assert dup_resp.status_code == 409
    assert dup_resp.json()["error_code"] == "DUPLICATE_PAYMENT_CONFLICT"

    # Inventory mismatch guard prevents completing order when reserved inventory was lost
    inv_row = db_session.execute(
        select(CouponInventoryItem).where(
            CouponInventoryItem.listing_id == ctx["listing"]["id"],
            CouponInventoryItem.inventory_status == "RESERVED",
        )
    ).scalar_one()
    inv_row.inventory_status = "AVAILABLE"
    inv_row.order_item_id = None
    db_session.commit()

    other_pay_id = "pay_mismatch_inv_2"
    ctx["state"]["payment_responses"][other_pay_id] = {
        "id": other_pay_id,
        "order_id": order2["razorpay_order_id"],
        "amount": 15000,
        "currency": "INR",
        "status": "captured",
    }
    mismatch_resp = client.post(
        "/api/v1/payments/razorpay/verify",
        headers={"Authorization": f"Bearer {buyer2_token}"},
        json={
            "order_id": order2["order"]["id"],
            "razorpay_order_id": order2["razorpay_order_id"],
            "razorpay_payment_id": other_pay_id,
            "razorpay_signature": _sign_payment(
                order2["razorpay_order_id"], other_pay_id, ctx["key_secret"]
            ),
        },
    )
    assert mismatch_resp.status_code == 409
    assert mismatch_resp.json()["error_code"] == "INVENTORY_FULFILLMENT_MISMATCH"
