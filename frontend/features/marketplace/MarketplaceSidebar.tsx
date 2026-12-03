"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useAuth } from "@/features/auth/AuthContext";
import { AuthPromptDialog } from "./AuthPromptDialog";

interface MarketplaceSidebarProps {
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

interface SidebarNavItem {
  label: string;
  href: string;
  protected?: boolean;
  protectedTitle?: string;
  protectedDescription?: string;
  icon: React.ReactNode;
}

const PUBLIC_ITEMS: SidebarNavItem[] = [
  {
    label: "Home",
    href: "/",
    icon: (
      <svg aria-hidden="true" className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.9} d="M3 10.5L12 3l9 7.5V20a1 1 0 01-1 1h-5v-6h-6v6H4a1 1 0 01-1-1v-9.5z" />
      </svg>
    ),
  },
  {
    label: "All Categories",
    href: "/categories",
    icon: (
      <svg aria-hidden="true" className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.9} d="M4 4h6v6H4V4zm10 0h6v6h-6V4zM4 14h6v6H4v-6zm10 0h6v6h-6v-6z" />
      </svg>
    ),
  },
  {
    label: "Top Brands",
    href: "/brands",
    icon: (
      <svg aria-hidden="true" className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.9} d="M7 7h.01M7 3h5l7 7-7 7-7-7V3z" />
      </svg>
    ),
  },
  {
    label: "Trending Offers",
    href: "/offers?filter=trending",
    icon: (
      <svg aria-hidden="true" className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.9} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
      </svg>
    ),
  },
  {
    label: "Recent Deals",
    href: "/offers?filter=recent",
    icon: (
      <svg aria-hidden="true" className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.9} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
    ),
  },
];

const PROTECTED_ITEMS: SidebarNavItem[] = [
  {
    label: "My Wishlist",
    href: "/dashboard/wishlist",
    protected: true,
    protectedTitle: "Sign in to view your Wishlist",
    protectedDescription:
      "Save favorite coupons across devices and get quick access from your verified account.",
    icon: (
      <svg aria-hidden="true" className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.9} d="M4.3 6.3a4.5 4.5 0 016.4 0L12 7.6l1.3-1.3a4.5 4.5 0 116.4 6.4L12 20.4l-7.7-7.7a4.5 4.5 0 010-6.4z" />
      </svg>
    ),
  },
  {
    label: "My Orders",
    href: "/dashboard/orders",
    protected: true,
    protectedTitle: "Sign in to inspect My Orders",
    protectedDescription:
      "Order history and reserved coupon inventory belong strictly to your authenticated CouponMart account.",
    icon: (
      <svg aria-hidden="true" className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.9} d="M6 7h12l1 13H5L6 7zm3 0V5a3 3 0 016 0v2" />
      </svg>
    ),
  },
  {
    label: "My Coupons",
    href: "/dashboard/coupons",
    protected: true,
    protectedTitle: "Sign in to access My Coupons",
    protectedDescription:
      "Coupon vault access and redemption statuses require authentication to protect private inventory.",
    icon: (
      <svg aria-hidden="true" className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.9} d="M4 7h16v3a2 2 0 100 4v3H4v-3a2 2 0 100-4V7zm6 0v10" />
      </svg>
    ),
  },
];

function SidebarContent({
  onNavigate,
  onProtectedClick,
  onStartSelling,
}: {
  onNavigate?: () => void;
  onProtectedClick: (item: SidebarNavItem) => void;
  onStartSelling: () => void;
}) {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const { isAuthenticated, user } = useAuth();
  const filterParam = searchParams.get("filter");

  const isActive = (item: SidebarNavItem) => {
    if (item.href === "/") return pathname === "/";
    if (item.href === "/offers?filter=trending") {
      return pathname === "/offers" && filterParam === "trending";
    }
    if (item.href === "/offers?filter=recent") {
      return pathname === "/offers" && filterParam === "recent";
    }
    return pathname === item.href || pathname.startsWith(`${item.href}/`);
  };

  const isSeller = Boolean(user?.roles?.includes("SELLER"));

  const renderItem = (item: SidebarNavItem) => {
    const active = isActive(item);
    const baseCls = `flex items-center justify-between gap-2.5 px-3 py-2.5 rounded-xl text-[13.5px] transition-colors ${
      active
        ? "bg-[#fff7ed] text-[#e77a00] font-bold border border-[#fed7aa]/80"
        : "text-[#32190f] hover:bg-[#fff7ed] hover:text-[#e77a00] font-medium"
    }`;

    if (item.protected && !isAuthenticated) {
      return (
        <button
          key={item.href}
          type="button"
          onClick={() => {
            onNavigate?.();
            onProtectedClick(item);
          }}
          className={`w-full text-left ${baseCls}`}
        >
          <span className="flex items-center gap-2.5 min-w-0">
            <span className={active ? "text-[#e77a00]" : "text-[#7c6c62]"}>{item.icon}</span>
            <span className="truncate">{item.label}</span>
          </span>
        </button>
      );
    }

    return (
      <Link
        key={item.href}
        href={item.href}
        aria-current={active ? "page" : undefined}
        onClick={onNavigate}
        className={baseCls}
      >
        <span className="flex items-center gap-2.5 min-w-0">
          <span className={active ? "text-[#e77a00]" : "text-[#7c6c62]"}>{item.icon}</span>
          <span className="truncate">{item.label}</span>
        </span>
        {item.href === "/categories" && (
          <svg aria-hidden="true" className="w-3.5 h-3.5 text-[#88796f] shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
          </svg>
        )}
      </Link>
    );
  };

  return (
    <div className="flex flex-col justify-between h-full gap-4">
      <nav aria-label="Marketplace navigation" className="space-y-1">
        {PUBLIC_ITEMS.map(renderItem)}
        <hr className="my-2.5 border-[#f1e5d8]" />
        {PROTECTED_ITEMS.map(renderItem)}
      </nav>

      {/* Become a Seller Promo Card matching reference bottom-left sidebar */}
      <div className="rounded-2xl bg-[#fff7ed] border border-[#fed7aa] p-4 space-y-2.5 shadow-2xs">
        <div className="flex items-center gap-1.5 text-[13.5px] font-extrabold text-[#32190f]">
          <span aria-hidden="true" className="text-[#e77a00]">
            ★
          </span>
          <span>{isSeller ? "Seller Workspace" : "Become a Seller"}</span>
        </div>
        <p className="text-[12px] text-[#7c6c62] leading-relaxed">
          {isSeller
            ? "Manage your active coupon listings and track reservations."
            : "List your coupons and reach thousands of buyers."}
        </p>
        <button
          type="button"
          onClick={() => {
            onNavigate?.();
            onStartSelling();
          }}
          className="w-full py-2.5 px-4 rounded-full bg-[#e77a00] hover:bg-[#ff8a00] text-white text-[13px] font-bold transition-colors shadow-xs"
        >
          {isSeller ? "Open Dashboard →" : "Start Selling →"}
        </button>
      </div>
    </div>
  );
}

export function MarketplaceSidebar({ mobileOpen, onCloseMobile }: MarketplaceSidebarProps) {
  const router = useRouter();
  const { isAuthenticated, user } = useAuth();
  const drawerRef = useRef<HTMLDialogElement>(null);
  const [authDialog, setAuthDialog] = useState<{
    open: boolean;
    title: string;
    description: string;
    nextPath: string;
  }>({
    open: false,
    title: "",
    description: "",
    nextPath: "/login",
  });

  useEffect(() => {
    const dialog = drawerRef.current;
    if (!dialog) return;
    if (mobileOpen && !dialog.open) {
      dialog.showModal();
    } else if (!mobileOpen && dialog.open) {
      dialog.close();
    }
  }, [mobileOpen]);

  const handleProtectedClick = (item: SidebarNavItem) => {
    setAuthDialog({
      open: true,
      title: item.protectedTitle || "Authentication Required",
      description:
        item.protectedDescription || "Sign in to access your personal CouponMart workspace.",
      nextPath: item.href,
    });
  };

  const handleStartSelling = () => {
    if (!isAuthenticated) {
      setAuthDialog({
        open: true,
        title: "Become a CouponMart Seller",
        description:
          "Sign in or register a verified account to activate seller capabilities from your Account Settings.",
        nextPath: "/dashboard?tab=become-seller",
      });
      return;
    }
    if (user?.roles?.includes("SELLER")) {
      router.push("/dashboard/seller");
      return;
    }
    router.push("/dashboard?tab=become-seller");
  };

  return (
    <>
      {/* Desktop Sticky Left Sidebar */}
      <aside className="hidden lg:block w-[224px] shrink-0">
        <div className="sticky top-[84px] bg-white rounded-2xl border border-[#f1e5d8] p-3.5 shadow-2xs">
          <SidebarContent
            onProtectedClick={handleProtectedClick}
            onStartSelling={handleStartSelling}
          />
        </div>
      </aside>

      {/* Mobile Native Modal <dialog> Drawer */}
      <dialog
        ref={drawerRef}
        aria-label="Marketplace navigation drawer"
        onCancel={(e) => {
          e.preventDefault();
          onCloseMobile();
        }}
        onClick={(e) => {
          if (e.target === drawerRef.current) onCloseMobile();
        }}
        className="cm-drawer-dialog lg:hidden"
      >
        <div className="h-[100svh] w-[min(20rem,84dvw)] bg-white border-r border-[#f1e5d8] p-4 shadow-2xl flex flex-col">
          <div className="flex items-center justify-between pb-3 mb-3 border-b border-[#f1e5d8]">
            <span className="text-sm font-extrabold text-[#32190f]">Menu</span>
            <button
              type="button"
              onClick={onCloseMobile}
              aria-label="Close navigation menu"
              className="w-8 h-8 rounded-full hover:bg-[#fff7ed] text-[#32190f] flex items-center justify-center"
            >
              <svg aria-hidden="true" className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
          <div className="flex-1 overflow-y-auto">
            <SidebarContent
              onNavigate={onCloseMobile}
              onProtectedClick={handleProtectedClick}
              onStartSelling={handleStartSelling}
            />
          </div>
        </div>
      </dialog>

      <AuthPromptDialog
        open={authDialog.open}
        title={authDialog.title}
        description={authDialog.description}
        nextPath={authDialog.nextPath}
        onClose={() => setAuthDialog((prev) => ({ ...prev, open: false }))}
      />
    </>
  );
}
