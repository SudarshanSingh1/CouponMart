from enum import StrEnum


class AccountStatus(StrEnum):
    PENDING_VERIFICATION = "PENDING_VERIFICATION"
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    DISABLED = "DISABLED"


class RoleName(StrEnum):
    BUYER = "BUYER"
    SELLER = "SELLER"
    ADMIN = "ADMIN"
    SUPER_ADMIN = "SUPER_ADMIN"


class Permission(StrEnum):
    BUYER_ACCESS = "buyer:access"
    PROFILE_READ = "profile:read"
    PROFILE_UPDATE = "profile:update"
    WISHLIST_MANAGE = "wishlist:manage"
    CART_CHECKOUT = "cart:checkout"
    SELLER_ACCESS = "seller:access"
    SELLER_MANAGE_LISTINGS = "seller:manage_listings"
    ADMIN_ACCESS = "admin:access"
    SUPER_ADMIN_ACCESS = "super_admin:access"


# Role-to-permission foundation. SELLER retains buyer capabilities.
ROLE_PERMISSIONS: dict[RoleName, frozenset[Permission]] = {
    RoleName.BUYER: frozenset(
        {
            Permission.BUYER_ACCESS,
            Permission.PROFILE_READ,
            Permission.PROFILE_UPDATE,
            Permission.WISHLIST_MANAGE,
            Permission.CART_CHECKOUT,
        }
    ),
    RoleName.SELLER: frozenset(
        {
            Permission.BUYER_ACCESS,
            Permission.SELLER_ACCESS,
            Permission.SELLER_MANAGE_LISTINGS,
            Permission.PROFILE_READ,
            Permission.PROFILE_UPDATE,
            Permission.WISHLIST_MANAGE,
            Permission.CART_CHECKOUT,
        }
    ),
    RoleName.ADMIN: frozenset(
        {
            Permission.BUYER_ACCESS,
            Permission.ADMIN_ACCESS,
            Permission.PROFILE_READ,
            Permission.PROFILE_UPDATE,
            Permission.WISHLIST_MANAGE,
            Permission.CART_CHECKOUT,
        }
    ),
    RoleName.SUPER_ADMIN: frozenset(
        {
            Permission.BUYER_ACCESS,
            Permission.SELLER_ACCESS,
            Permission.SELLER_MANAGE_LISTINGS,
            Permission.ADMIN_ACCESS,
            Permission.SUPER_ADMIN_ACCESS,
            Permission.PROFILE_READ,
            Permission.PROFILE_UPDATE,
            Permission.WISHLIST_MANAGE,
            Permission.CART_CHECKOUT,
        }
    ),
}

ROLE_DESCRIPTIONS: dict[RoleName, str] = {
    RoleName.BUYER: "Default marketplace buyer account",
    RoleName.SELLER: "Verified seller account with buyer capabilities",
    RoleName.ADMIN: "Platform administrator",
    RoleName.SUPER_ADMIN: "Highest-privilege platform super administrator",
}

ROLE_PRIORITY: tuple[RoleName, ...] = (
    RoleName.SUPER_ADMIN,
    RoleName.ADMIN,
    RoleName.SELLER,
    RoleName.BUYER,
)

DASHBOARD_ROUTES: dict[RoleName, str] = {
    RoleName.SUPER_ADMIN: "/dashboard/super-admin",
    RoleName.ADMIN: "/dashboard/admin",
    RoleName.SELLER: "/dashboard/seller",
    RoleName.BUYER: "/dashboard",
}


def resolve_permissions(role_names: list[str] | set[str]) -> list[str]:
    permissions: set[Permission] = set()
    for raw_role in role_names:
        try:
            role = RoleName(raw_role)
        except ValueError:
            continue
        permissions.update(ROLE_PERMISSIONS.get(role, frozenset()))
    return sorted(p.value for p in permissions)


def get_primary_dashboard_route(role_names: list[str] | set[str]) -> str:
    normalized = set(role_names)
    for role in ROLE_PRIORITY:
        if role.value in normalized:
            return DASHBOARD_ROUTES[role]
    return "/dashboard"
