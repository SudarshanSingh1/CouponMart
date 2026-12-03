from sqlalchemy import select

from app.core.permissions import AccountStatus, RoleName
from app.models.role import Role, UserRole
from app.models.user import User
from tests.conftest import extract_otp_from_email


def _create_verified_user_and_login(
    client, captured_emails, email: str, full_name: str = "Test User"
):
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
    assert (
        client.post("/api/v1/auth/verify-email", json={"email": email, "code": otp}).status_code
        == 200
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPassword#2026"},
    )
    assert login.status_code == 200
    return login.json()["access_token"], login.json()["user"]


def test_unauthenticated_access_denied(client):
    for path in [
        "/api/v1/auth/me",
        "/api/v1/users/me",
        "/api/v1/dashboard/buyer",
        "/api/v1/dashboard/seller",
        "/api/v1/dashboard/admin",
        "/api/v1/dashboard/super-admin",
    ]:
        resp = client.get(path)
        assert resp.status_code == 401


def test_role_escalation_attempts_blocked(client, captured_emails):
    for forbidden_payload in [
        {
            "full_name": "Evil Admin",
            "email": "evil1@example.com",
            "password": "StrongPassword#2026",
            "confirm_password": "StrongPassword#2026",
            "role": "ADMIN",
        },
        {
            "full_name": "Evil SuperAdmin",
            "email": "evil2@example.com",
            "password": "StrongPassword#2026",
            "confirm_password": "StrongPassword#2026",
            "roles": ["SUPER_ADMIN"],
        },
        {
            "full_name": "Evil Superuser",
            "email": "evil3@example.com",
            "password": "StrongPassword#2026",
            "confirm_password": "StrongPassword#2026",
            "is_superuser": True,
        },
    ]:
        resp = client.post("/api/v1/auth/register", json=forbidden_payload)
        assert resp.status_code == 422

    token, _ = _create_verified_user_and_login(client, captured_emails, "buyer_esc@example.com")
    patch_role = client.patch(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"full_name": "Updated Name", "role": "SUPER_ADMIN"},
    )
    assert patch_role.status_code == 422

    patch_ok = client.patch(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"full_name": "Updated Name"},
    )
    assert patch_ok.status_code == 200
    assert patch_ok.json()["roles"] == ["BUYER"]


def test_rbac_enforcement_across_all_panels_and_resource_ownership(
    client, db_session, captured_emails
):
    buyer_token, buyer_user = _create_verified_user_and_login(
        client, captured_emails, "buyer_rbac@example.com", "Buyer User"
    )
    other_token, other_user = _create_verified_user_and_login(
        client, captured_emails, "other_rbac@example.com", "Other User"
    )

    # Buyer cannot read another user's profile
    other_profile = client.get(
        f"/api/v1/users/{other_user['id']}",
        headers={"Authorization": f"Bearer {buyer_token}"},
    )
    assert other_profile.status_code == 403

    # Buyer can read own profile and buyer dashboard, denied on seller/admin/super-admin
    assert (
        client.get(
            "/api/v1/dashboard/buyer", headers={"Authorization": f"Bearer {buyer_token}"}
        ).status_code
        == 200
    )
    for forbidden_panel in ("seller", "admin", "super-admin"):
        assert (
            client.get(
                f"/api/v1/dashboard/{forbidden_panel}",
                headers={"Authorization": f"Bearer {buyer_token}"},
            ).status_code
            == 403
        )

    # Grant SELLER role via backend DB (simulating authorized future approval)
    seller_role = db_session.execute(
        select(Role).where(Role.name == RoleName.SELLER.value)
    ).scalar_one()
    db_session.add(
        UserRole(user_id=buyer_user["id"], role_id=seller_role.id, assignment_reason="Test seller")
    )
    db_session.commit()

    # Seller retains buyer access AND gets seller access, denied admin & super-admin
    assert (
        client.get(
            "/api/v1/dashboard/buyer", headers={"Authorization": f"Bearer {buyer_token}"}
        ).status_code
        == 200
    )
    assert (
        client.get(
            "/api/v1/dashboard/seller", headers={"Authorization": f"Bearer {buyer_token}"}
        ).status_code
        == 200
    )
    assert (
        client.get(
            "/api/v1/dashboard/admin", headers={"Authorization": f"Bearer {buyer_token}"}
        ).status_code
        == 403
    )
    assert (
        client.get(
            "/api/v1/dashboard/super-admin", headers={"Authorization": f"Bearer {buyer_token}"}
        ).status_code
        == 403
    )

    # Grant ADMIN role to other_user -> can access admin + read another user, denied super-admin
    admin_role = db_session.execute(
        select(Role).where(Role.name == RoleName.ADMIN.value)
    ).scalar_one()
    db_session.add(
        UserRole(user_id=other_user["id"], role_id=admin_role.id, assignment_reason="Test admin")
    )
    db_session.commit()

    assert (
        client.get(
            "/api/v1/dashboard/admin", headers={"Authorization": f"Bearer {other_token}"}
        ).status_code
        == 200
    )
    assert (
        client.get(
            f"/api/v1/users/{buyer_user['id']}",
            headers={"Authorization": f"Bearer {other_token}"},
        ).status_code
        == 200
    )
    assert (
        client.get(
            "/api/v1/dashboard/super-admin", headers={"Authorization": f"Bearer {other_token}"}
        ).status_code
        == 403
    )

    # Grant SUPER_ADMIN role -> super-admin panel succeeds
    super_role = db_session.execute(
        select(Role).where(Role.name == RoleName.SUPER_ADMIN.value)
    ).scalar_one()
    db_session.add(
        UserRole(
            user_id=other_user["id"], role_id=super_role.id, assignment_reason="Test super admin"
        )
    )
    db_session.commit()
    assert (
        client.get(
            "/api/v1/dashboard/super-admin", headers={"Authorization": f"Bearer {other_token}"}
        ).status_code
        == 200
    )

    # Suspending an active user immediately invalidates existing Bearer token access
    db_buyer = db_session.execute(select(User).where(User.id == buyer_user["id"])).scalar_one()
    db_buyer.account_status = AccountStatus.SUSPENDED.value
    db_session.commit()
    assert (
        client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {buyer_token}"}
        ).status_code
        == 403
    )
