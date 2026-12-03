"use client";

import React, { useEffect, useId, useRef, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { navigateToLoggedOutLogin, useAuth } from "@/features/auth/AuthContext";
import { useCart } from "@/features/cart/CartContext";
import { AuthPromptDialog } from "./AuthPromptDialog";
import {
  CategoryTree,
  marketplaceService,
  SearchSuggestion,
  UserNotification,
} from "./marketplaceService";

interface MarketplaceHeaderProps {
  categories: CategoryTree[];
  initialQuery?: string;
  onOpenMobileDrawer?: () => void;
}

function getInitials(fullName: string | undefined): string {
  if (!fullName) return "CM";
  const parts = fullName.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "CM";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export function MarketplaceHeader({
  categories,
  initialQuery = "",
  onOpenMobileDrawer,
}: MarketplaceHeaderProps) {
  const router = useRouter();
  const { user, isAuthenticated, isLoading: authLoading, isLoggingOut, logout } = useAuth();
  const { cart } = useCart();

  const [searchEdit, setSearchEdit] = useState<{ base: string; text: string } | null>(null);
  const searchQuery = searchEdit && searchEdit.base === initialQuery ? searchEdit.text : initialQuery;

  const [suggestions, setSuggestions] = useState<SearchSuggestion[]>([]);
  const [suggestionsOpen, setSuggestionsOpen] = useState(false);

  const [catMenuOpen, setCatMenuOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [accountOpen, setAccountOpen] = useState(false);
  const [notifState, setNotifState] = useState<{
    loaded: boolean;
    items: UserNotification[];
    unreadCount: number;
  }>({ loaded: false, items: [], unreadCount: 0 });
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

  const catContainerRef = useRef<HTMLDivElement>(null);
  const searchContainerRef = useRef<HTMLDivElement>(null);
  const notifContainerRef = useRef<HTMLDivElement>(null);
  const accountContainerRef = useRef<HTMLDivElement>(null);

  const catMenuId = useId();
  const notifMenuId = useId();
  const accountMenuId = useId();

  useEffect(() => {
    const trimmed = searchQuery.trim();
    if (trimmed.length < 2) {
      return;
    }
    let active = true;
    const timer = window.setTimeout(() => {
      marketplaceService
        .getSuggestions(trimmed)
        .then((items) => {
          if (active) setSuggestions(items);
        })
        .catch(() => {
          if (active) setSuggestions([]);
        });
    }, 220);
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [searchQuery]);

  useEffect(() => {
    if (isAuthenticated && !isLoggingOut) {
      router.prefetch("/login");
    }
  }, [isAuthenticated, isLoggingOut, router]);

  useEffect(() => {
    if (!isAuthenticated) {
      return;
    }
    let active = true;
    marketplaceService
      .getNotifications()
      .then((res) => {
        if (active) {
          setNotifState({ loaded: true, items: res.items, unreadCount: res.unread_count });
        }
      })
      .catch(() => {
        if (active) {
          setNotifState({ loaded: true, items: [], unreadCount: 0 });
        }
      });
    return () => {
      active = false;
    };
  }, [isAuthenticated]);

  const visibleSuggestions = searchQuery.trim().length >= 2 ? suggestions : [];
  const notifications = isAuthenticated ? notifState.items : [];
  const unreadCount = isAuthenticated ? notifState.unreadCount : 0;
  const notifLoading = isAuthenticated && !notifState.loaded;

  useEffect(() => {
    const handlePointerDown = (e: MouseEvent) => {
      const target = e.target as Node;
      if (catContainerRef.current && !catContainerRef.current.contains(target)) {
        setCatMenuOpen(false);
      }
      if (searchContainerRef.current && !searchContainerRef.current.contains(target)) {
        setSuggestionsOpen(false);
      }
      if (notifContainerRef.current && !notifContainerRef.current.contains(target)) {
        setNotifOpen(false);
      }
      if (accountContainerRef.current && !accountContainerRef.current.contains(target)) {
        setAccountOpen(false);
      }
    };
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setCatMenuOpen(false);
        setSuggestionsOpen(false);
        setNotifOpen(false);
        setAccountOpen(false);
      }
    };
    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, []);

  const isSeller = Boolean(user?.roles?.includes("SELLER"));

  const sellDestination = !isAuthenticated
    ? null
    : isSeller
    ? "/dashboard/seller"
    : "/dashboard?tab=become-seller";

  const handleSellClick = () => {
    if (!isAuthenticated) {
      setAuthDialog({
        open: true,
        title: "Sign in to sell on CouponMart",
        description:
          "Sign in or create a verified CouponMart account to unlock the Seller Workspace and list your unused coupons.",
        nextPath: "/dashboard?tab=become-seller",
      });
      return;
    }
    router.push(sellDestination || "/dashboard?tab=become-seller");
  };

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setSuggestionsOpen(false);
    const cleaned = searchQuery.trim();
    if (!cleaned) {
      router.push("/search");
      return;
    }
    router.push(`/search?q=${encodeURIComponent(cleaned)}`);
  };

  const handleMarkNotificationsRead = async () => {
    if (!isAuthenticated || unreadCount === 0) return;
    try {
      const updated = await marketplaceService.markNotificationsRead();
      setNotifState({ loaded: true, items: updated.items, unreadCount: updated.unread_count });
    } catch {
      // Keep UI unchanged on failure
    }
  };

  const handleLogout = async () => {
    if (isLoggingOut) return;
    setAccountOpen(false);
    setNotifOpen(false);
    await logout();
    navigateToLoggedOutLogin(router);
  };

  const totalCartItems = cart?.total_quantity ?? 0;

  return (
    <>
      <header className="sticky top-0 z-40 w-full bg-white/95 backdrop-blur-xs border-b border-[#f1e5d8] shadow-2xs">
        <div className="max-w-[1440px] mx-auto px-3 sm:px-6 py-2.5 flex flex-wrap lg:flex-nowrap items-center gap-2.5 sm:gap-3">
          {/* Left: Mobile Drawer Trigger + Logo + All Categories Dropdown */}
          <div className="flex items-center gap-2 sm:gap-3 shrink-0">
            {onOpenMobileDrawer && (
              <button
                type="button"
                onClick={onOpenMobileDrawer}
                aria-label="Open marketplace navigation menu"
                className="lg:hidden p-2 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] text-[#32190f] hover:border-[#fed7aa] hover:bg-[#fff7ed] transition-colors"
              >
                <svg aria-hidden="true" className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
                </svg>
              </button>
            )}

            <Link href="/" className="shrink-0 flex items-center" aria-label="CouponMart Homepage">
              <Image
                src="/couponmart-logo.png"
                alt="CouponMart"
                width={400}
                height={105}
                sizes="(max-width: 640px) 126px, 142px"
                className="w-[126px] sm:w-[142px] h-auto object-contain"
                priority
              />
            </Link>

            <div ref={catContainerRef} className="relative hidden md:block">
              <button
                type="button"
                aria-expanded={catMenuOpen}
                aria-controls={catMenuId}
                onClick={() => setCatMenuOpen((v) => !v)}
                className="inline-flex items-center gap-2 px-3 py-2 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] hover:border-[#fed7aa] hover:bg-[#fff7ed] text-[13px] font-semibold text-[#32190f] transition-colors"
              >
                <svg aria-hidden="true" className="w-4 h-4 text-[#7c6c62]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.9} d="M4 4h6v6H4V4zm10 0h6v6h-6V4zM4 14h6v6H4v-6zm10 0h6v6h-6v-6z" />
                </svg>
                <span>All Categories</span>
                <svg aria-hidden="true" className="w-3.5 h-3.5 text-[#7c6c62]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
              </button>

              {catMenuOpen && (
                <div
                  id={catMenuId}
                  className="absolute left-0 mt-2 w-[300px] sm:w-[340px] max-h-[70vh] overflow-y-auto bg-white rounded-2xl border border-[#f1e5d8] shadow-xl p-3 z-50"
                >
                  <div className="flex items-center justify-between px-2 pb-2 mb-2 border-b border-[#f8efe5]">
                    <span className="text-xs font-bold uppercase tracking-wider text-[#88796f]">
                      Departments
                    </span>
                    <Link
                      href="/categories"
                      onClick={() => setCatMenuOpen(false)}
                      className="text-xs font-semibold text-[#e77a00] hover:underline"
                    >
                      View All
                    </Link>
                  </div>
                  <ul className="space-y-1">
                    {categories.map((dept) => (
                      <li key={dept.id}>
                        <Link
                          href={`/categories/${dept.slug}`}
                          onClick={() => setCatMenuOpen(false)}
                          className="flex items-center justify-between px-2.5 py-2 rounded-xl hover:bg-[#fff7ed] text-[13px] font-semibold text-[#32190f] hover:text-[#e77a00] transition-colors"
                        >
                          <span>{dept.name}</span>
                          <span className="text-[11px] text-[#88796f]">
                            {dept.children.length > 0 ? `${dept.children.length} sub` : "Browse"}
                          </span>
                        </Link>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </div>

          {/* Center: Full Search Bar (drops to row 2 cleanly on phones so it stays wide and usable) */}
          <div
            ref={searchContainerRef}
            className="relative order-3 lg:order-2 w-full lg:w-auto lg:flex-1 max-w-2xl"
          >
            <form
              onSubmit={handleSearchSubmit}
              role="search"
              className="flex items-center w-full h-10 bg-white border border-[#e9dccf] focus-within:border-[#e77a00] focus-within:ring-2 focus-within:ring-[#fed7aa] rounded-xl overflow-hidden shadow-2xs"
            >
              <span className="pl-3 pr-2 text-[#88796f] shrink-0" aria-hidden="true">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                </svg>
              </span>
              <input
                type="search"
                value={searchQuery}
                onFocus={() => setSuggestionsOpen(true)}
                onChange={(e) => {
                  setSearchEdit({ base: initialQuery, text: e.target.value });
                  setSuggestionsOpen(true);
                }}
                aria-label="Search for brands, products, categories or offers"
                placeholder="Search for brands, products, categories or offers..."
                className="w-full text-[13.5px] text-[#32190f] placeholder:text-[#88796f]/75 bg-transparent outline-none pr-2"
              />
              <button
                type="submit"
                aria-label="Search marketplace"
                className="h-full px-4 bg-[#e77a00] hover:bg-[#ff8a00] text-white transition-colors shrink-0 flex items-center justify-center"
              >
                <svg aria-hidden="true" className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                </svg>
              </button>
            </form>

            {suggestionsOpen && visibleSuggestions.length > 0 && (
              <div className="absolute left-0 right-0 mt-1.5 bg-white rounded-2xl border border-[#f1e5d8] shadow-xl py-1.5 z-50">
                {visibleSuggestions.map((item, idx) => (
                  <Link
                    key={`${item.kind}-${item.href}-${idx}`}
                    href={item.href}
                    onClick={() => setSuggestionsOpen(false)}
                    className="flex items-center justify-between px-4 py-2 hover:bg-[#fff7ed] text-sm transition-colors"
                  >
                    <span className="font-semibold text-[#32190f] truncate">{item.label}</span>
                    <span className="text-[11px] font-semibold uppercase tracking-wide text-[#88796f] ml-3 shrink-0">
                      {item.subtitle || item.kind}
                    </span>
                  </Link>
                ))}
              </div>
            )}
          </div>

          {/* Right: Offers, Sell on CouponMart, Help, Cart, Notifications, Account */}
          <div className="order-2 lg:order-3 ml-auto flex items-center gap-1.5 sm:gap-2.5 shrink-0">
            <Link
              href="/offers"
              className="hidden xl:inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl text-[13px] font-semibold text-[#32190f] hover:text-[#e77a00] hover:bg-[#fff7ed] transition-colors"
            >
              <svg aria-hidden="true" className="w-4 h-4 text-[#7c6c62]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M7 7h.01M7 3h5l7 7-7 7-7-7V3z" />
              </svg>
              <span>Offers</span>
            </Link>

            <button
              type="button"
              onClick={handleSellClick}
              className="hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl text-[13px] font-semibold text-[#32190f] hover:text-[#e77a00] hover:bg-[#fff7ed] transition-colors"
            >
              <svg aria-hidden="true" className="w-4 h-4 text-[#7c6c62]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M3 9l1.5-4.5h15L21 9m-18 0v10a1 1 0 001 1h16a1 1 0 001-1V9M9 20v-6h6v6" />
              </svg>
              <span className="hidden md:inline">Sell on CouponMart</span>
              <span className="md:hidden">Sell</span>
            </button>

            <Link
              href="/help"
              className="hidden xl:inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl text-[13px] font-semibold text-[#32190f] hover:text-[#e77a00] hover:bg-[#fff7ed] transition-colors"
            >
              <svg aria-hidden="true" className="w-4 h-4 text-[#7c6c62]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M8.228 9a3.5 3.5 0 016.772 1c0 2-3 2.5-3 4m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <span>Help</span>
            </Link>

            {/* Cart Button */}
            <Link
              href="/cart"
              aria-label={`Shopping cart with ${totalCartItems} items`}
              className="relative inline-flex items-center gap-1.5 px-2.5 py-2 rounded-xl hover:bg-[#fff7ed] text-[#32190f] hover:text-[#e77a00] transition-colors"
            >
              <svg aria-hidden="true" className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.9} d="M3 3h2l.4 2M7 13h10l4-8H5.4M7 13L5.4 5M7 13l-1.5 6h12.5M10 21a1 1 0 100-2 1 1 0 000 2zm8 0a1 1 0 100-2 1 1 0 000 2z" />
              </svg>
              {totalCartItems > 0 && (
                <span className="px-1.5 min-w-[18px] h-[18px] rounded-full bg-[#e77a00] text-white text-[10.5px] font-extrabold inline-flex items-center justify-center">
                  {totalCartItems}
                </span>
              )}
            </Link>

            {/* Real Notifications Bell */}
            <div ref={notifContainerRef} className="relative">
              <button
                type="button"
                aria-label="Notifications"
                aria-expanded={notifOpen}
                aria-controls={notifMenuId}
                onClick={() => setNotifOpen((v) => !v)}
                className="relative p-2 rounded-xl hover:bg-[#fff7ed] text-[#32190f] hover:text-[#e77a00] transition-colors"
              >
                <svg aria-hidden="true" className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.9} d="M15 17h5l-1.4-1.4A2 2 0 0118 14.2V11a6 6 0 10-12 0v3.2c0 .5-.2 1-.6 1.4L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9" />
                </svg>
                {unreadCount > 0 && (
                  <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-[#e77a00]" />
                )}
              </button>

              {notifOpen && (
                <div
                  id={notifMenuId}
                  className="absolute right-0 mt-2 w-[300px] sm:w-[320px] bg-white rounded-2xl border border-[#f1e5d8] shadow-xl p-3 z-50"
                >
                  <div className="flex items-center justify-between pb-2 mb-2 border-b border-[#f8efe5]">
                    <span className="text-xs font-bold uppercase tracking-wider text-[#88796f]">
                      Notifications
                    </span>
                    {isAuthenticated && unreadCount > 0 && (
                      <button
                        type="button"
                        onClick={handleMarkNotificationsRead}
                        className="text-xs font-semibold text-[#e77a00] hover:underline"
                      >
                        Mark all read
                      </button>
                    )}
                  </div>

                  {!isAuthenticated ? (
                    <div className="py-4 px-2 text-center space-y-2.5">
                      <p className="text-xs text-[#7c6c62]">
                        Sign in to view account, order, and seller updates.
                      </p>
                      <Link
                        href="/login"
                        onClick={() => setNotifOpen(false)}
                        className="inline-block px-3.5 py-1.5 rounded-full bg-[#e77a00] text-white text-xs font-semibold"
                      >
                        Sign In
                      </Link>
                    </div>
                  ) : notifLoading ? (
                    <p className="py-4 text-center text-xs text-[#7c6c62]">Loading notifications...</p>
                  ) : notifications.length === 0 ? (
                    <p className="py-4 text-center text-xs text-[#7c6c62]">
                      No notifications yet.
                    </p>
                  ) : (
                    <ul className="space-y-1.5 max-h-64 overflow-y-auto">
                      {notifications.map((n) => (
                        <li key={n.id}>
                          <Link
                            href={n.link_url || "/dashboard"}
                            onClick={() => setNotifOpen(false)}
                            className={`block p-2.5 rounded-xl border text-xs transition-colors ${
                              n.is_read
                                ? "bg-[#fffcf8] border-[#f1e5d8]"
                                : "bg-[#fff7ed] border-[#fed7aa]"
                            }`}
                          >
                            <p className="font-bold text-[#32190f]">{n.title}</p>
                            <p className="text-[#7c6c62] mt-0.5 leading-snug">{n.body}</p>
                          </Link>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
            </div>

            {/* Account Pill / Guest Menu */}
            <div ref={accountContainerRef} className="relative">
              {authLoading ? (
                <div className="w-10 h-9 rounded-full bg-[#fff7ed] animate-pulse border border-[#f1e5d8]" />
              ) : isAuthenticated && user ? (
                <>
                  <button
                    type="button"
                    aria-label="Account menu"
                    aria-expanded={accountOpen}
                    aria-controls={accountMenuId}
                    onClick={() => setAccountOpen((v) => !v)}
                    className="inline-flex items-center gap-1.5 pl-1 pr-2 py-1 rounded-full hover:bg-[#fff7ed] border border-transparent hover:border-[#fed7aa] transition-colors"
                  >
                    <span className="w-8 h-8 rounded-full bg-[#32190f] text-white text-xs font-extrabold flex items-center justify-center">
                      {getInitials(user.full_name)}
                    </span>
                    <svg aria-hidden="true" className="w-3.5 h-3.5 text-[#7c6c62]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                    </svg>
                  </button>

                  {accountOpen && (
                    <div
                      id={accountMenuId}
                      className="absolute right-0 mt-2 w-60 bg-white rounded-2xl border border-[#f1e5d8] shadow-xl py-2 z-50"
                    >
                      <div className="px-4 py-2 border-b border-[#f8efe5]">
                        <p className="text-xs font-extrabold text-[#32190f] truncate">
                          {user.full_name}
                        </p>
                        <p className="text-[11px] text-[#88796f] truncate">{user.email}</p>
                      </div>
                      <nav aria-label="Account menu">
                        <ul className="py-1 text-[13px] font-medium text-[#32190f]">
                          <li>
                            <Link
                              href="/dashboard"
                              onClick={() => setAccountOpen(false)}
                              className="block px-4 py-2 hover:bg-[#fff7ed] hover:text-[#e77a00]"
                            >
                              My Account
                            </Link>
                          </li>
                          <li>
                            <Link
                              href="/dashboard/wishlist"
                              onClick={() => setAccountOpen(false)}
                              className="block px-4 py-2 hover:bg-[#fff7ed] hover:text-[#e77a00]"
                            >
                              My Wishlist
                            </Link>
                          </li>
                          <li>
                            <Link
                              href="/dashboard/orders"
                              onClick={() => setAccountOpen(false)}
                              className="block px-4 py-2 hover:bg-[#fff7ed] hover:text-[#e77a00]"
                            >
                              My Orders
                            </Link>
                          </li>
                          <li>
                            <Link
                              href="/dashboard/coupons"
                              onClick={() => setAccountOpen(false)}
                              className="block px-4 py-2 hover:bg-[#fff7ed] hover:text-[#e77a00]"
                            >
                              My Coupons
                            </Link>
                          </li>
                          {isSeller ? (
                            <li>
                              <Link
                                href="/dashboard/seller"
                                onClick={() => setAccountOpen(false)}
                                className="block px-4 py-2 hover:bg-[#fff7ed] text-[#e77a00] font-semibold"
                              >
                                Seller Dashboard
                              </Link>
                            </li>
                          ) : (
                            <li>
                              <Link
                                href="/dashboard?tab=become-seller"
                                onClick={() => setAccountOpen(false)}
                                className="block px-4 py-2 hover:bg-[#fff7ed] text-[#e77a00] font-semibold"
                              >
                                Become a Seller
                              </Link>
                            </li>
                          )}
                          <li>
                            <Link
                              href="/dashboard/settings"
                              onClick={() => setAccountOpen(false)}
                              className="block px-4 py-2 hover:bg-[#fff7ed] hover:text-[#e77a00]"
                            >
                              Settings
                            </Link>
                          </li>
                        </ul>
                        <div className="pt-1 mt-1 border-t border-[#f8efe5]">
                          <button
                            type="button"
                            disabled={isLoggingOut}
                            onClick={handleLogout}
                            className="w-full text-left px-4 py-2 text-[13px] font-semibold text-red-600 hover:bg-red-50 disabled:opacity-50 transition-colors"
                          >
                            {isLoggingOut ? "Signing Out..." : "Logout"}
                          </button>
                        </div>
                      </nav>
                    </div>
                  )}
                </>
              ) : (
                <div className="flex items-center gap-1.5">
                  <Link
                    href="/login"
                    className="px-3 py-1.5 rounded-full text-[13px] font-semibold text-[#32190f] hover:text-[#e77a00] hover:bg-[#fff7ed] transition-colors"
                  >
                    Sign In
                  </Link>
                  <Link
                    href="/register"
                    className="px-3.5 py-1.5 rounded-full text-[13px] font-semibold bg-[#e77a00] hover:bg-[#ff8a00] text-white transition-colors"
                  >
                    Register
                  </Link>
                </div>
              )}
            </div>
          </div>
        </div>
      </header>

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
