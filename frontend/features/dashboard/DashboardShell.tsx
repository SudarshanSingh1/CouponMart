"use client";

import React, { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import Image from "next/image";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/Button";
import { navigateToLoggedOutLogin, useAuth } from "@/features/auth/AuthContext";
import {
  authService,
  DashboardPanel,
  DashboardPanelResponse,
  extractApiError,
} from "@/features/auth/authService";

const BecomeSellerPanel = dynamic(
  () => import("@/features/seller/BecomeSellerPanel").then((m) => m.BecomeSellerPanel),
  { ssr: false }
);
const SellerWorkspace = dynamic(
  () => import("@/features/seller/SellerWorkspace").then((m) => m.SellerWorkspace),
  {
    ssr: false,
    loading: () => (
      <div className="bg-white rounded-3xl border border-[#f1e5d8] p-8 text-sm text-[#7c6c62]">
        Loading Seller Workspace...
      </div>
    ),
  }
);

const PANEL_METADATA: Record<
  DashboardPanel,
  { title: string; subtitle: string; badge: string; path: string; permission: string }
> = {
  buyer: {
    title: "Buyer Account Workspace",
    subtitle: "Verified CouponMart account session and buyer access foundation.",
    badge: "BUYER",
    path: "/dashboard",
    permission: "buyer:access",
  },
  seller: {
    title: "Seller Workspace",
    subtitle: "Seller role authorization foundation (buyer capabilities retained).",
    badge: "SELLER",
    path: "/dashboard/seller",
    permission: "seller:access",
  },
  admin: {
    title: "Admin Workspace",
    subtitle: "Platform administrator authorization foundation.",
    badge: "ADMIN",
    path: "/dashboard/admin",
    permission: "admin:access",
  },
  "super-admin": {
    title: "Super Admin Workspace",
    subtitle: "Highest-privilege platform governance authorization foundation.",
    badge: "SUPER_ADMIN",
    path: "/dashboard/super-admin",
    permission: "super_admin:access",
  },
};

export function DashboardShell({ requiredPanel }: { requiredPanel: DashboardPanel }) {
  const router = useRouter();
  const {
    user,
    isAuthenticated,
    isLoading: authLoading,
    isLoggingOut,
    authErrorReason,
    logout,
    clearSession,
    updateUser,
  } = useAuth();

  const [panelState, setPanelState] = useState<{
    panel: DashboardPanel;
    data: DashboardPanelResponse | null;
    error: { status: number | null; message: string } | null;
  } | null>(null);

  const [editNameOverride, setEditNameOverride] = useState<string | null>(null);
  const [isSavingProfile, setIsSavingProfile] = useState(false);
  const [profileNotice, setProfileNotice] = useState<{
    type: "success" | "error";
    text: string;
  } | null>(null);

  const meta = PANEL_METADATA[requiredPanel];
  const panelData = panelState?.panel === requiredPanel ? panelState.data : null;
  const panelError = panelState?.panel === requiredPanel ? panelState.error : null;
  const optimisticAuthorizedUser =
    isAuthenticated && user && user.permissions?.includes(meta.permission) ? user : null;
  const activePanelUser = panelData?.user ?? optimisticAuthorizedUser;
  const isCheckingPanel = isAuthenticated && panelState?.panel !== requiredPanel;
  const editName = editNameOverride ?? activePanelUser?.full_name ?? "";

  useEffect(() => {
    if (isAuthenticated && !isLoggingOut) {
      router.prefetch("/login");
    }
  }, [isAuthenticated, isLoggingOut, router]);

  useEffect(() => {
    if (authLoading || isLoggingOut) return;

    if (!isAuthenticated) {
      const reasonQuery = authErrorReason ? `&reason=${encodeURIComponent(authErrorReason)}` : "";
      router.replace(`/login?next=${encodeURIComponent(meta.path)}${reasonQuery}`);
      return;
    }

    let active = true;

    authService
      .getDashboardPanel(requiredPanel)
      .then((res) => {
        if (!active) return;
        setPanelState({ panel: requiredPanel, data: res, error: null });
        updateUser(res.user);
      })
      .catch((err: unknown) => {
        if (!active) return;
        const parsed = extractApiError(err, "Unable to verify dashboard permissions.");
        if (parsed.status === 401) {
          clearSession();
          router.replace(`/login?next=${encodeURIComponent(meta.path)}&reason=session_expired`);
          return;
        }
        setPanelState({
          panel: requiredPanel,
          data: null,
          error: { status: parsed.status, message: parsed.message },
        });
      });

    return () => {
      active = false;
    };
  }, [
    authLoading,
    isLoggingOut,
    isAuthenticated,
    authErrorReason,
    requiredPanel,
    meta.path,
    router,
    clearSession,
    updateUser,
  ]);

  const handleLogout = async () => {
    if (isLoggingOut) return;
    setPanelState(null);
    await logout();
    navigateToLoggedOutLogin(router);
  };

  const handleProfileSave = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (isSavingProfile) return;
    setProfileNotice(null);

    const cleaned = editName.trim();
    if (cleaned.length < 2) {
      setProfileNotice({ type: "error", text: "Full name must be at least 2 characters." });
      return;
    }

    setIsSavingProfile(true);
    try {
      const updated = await authService.updateProfile(cleaned);
      updateUser(updated);
      setEditNameOverride(updated.full_name);
      setPanelState((prev) =>
        prev && prev.panel === requiredPanel ? { ...prev, data: prev.data ? { ...prev.data, user: updated } : null } : prev
      );
      setProfileNotice({ type: "success", text: "Profile name updated." });
    } catch (err: unknown) {
      const parsed = extractApiError(err, "Could not update profile.");
      setProfileNotice({ type: "error", text: parsed.message });
    } finally {
      setIsSavingProfile(false);
    }
  };

  if (isLoggingOut) {
    return (
      <div className="min-h-screen bg-[#FFFCF8] flex flex-col items-center justify-center p-6 text-[#32190f]">
        <div className="w-10 h-10 rounded-full border-4 border-[#fed7aa] border-t-[#e77a00] animate-spin mb-4" />
        <p className="text-sm font-medium text-[#7c6c62]">Signing out of CouponMart...</p>
      </div>
    );
  }

  if (authLoading || (!isAuthenticated && !panelError) || (isCheckingPanel && !activePanelUser && !panelError)) {
    return (
      <div className="min-h-screen bg-[#FFFCF8] flex flex-col items-center justify-center p-6 text-[#32190f]">
        <div className="w-10 h-10 rounded-full border-4 border-[#fed7aa] border-t-[#e77a00] animate-spin mb-4" />
        <p className="text-sm font-medium text-[#7c6c62]">Verifying your authenticated session...</p>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#FFFCF8] text-[#32190f] flex flex-col">
      <header className="border-b border-[#f1e5d8] bg-white/95 backdrop-blur-sm sticky top-0 z-30">
        <div className="max-w-[1200px] mx-auto px-4 sm:px-8 h-[76px] flex items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <Link href="/" className="shrink-0 flex items-center">
              <Image
                src="/couponmart-logo.png"
                alt="CouponMart"
                width={400}
                height={105}
                sizes="140px"
                className="w-[140px] h-auto object-contain"
                priority
              />
            </Link>
            <span className="hidden sm:inline-flex items-center px-3 py-1 rounded-full text-[11px] font-bold tracking-wider uppercase bg-[#fff7ed] border border-[#fed7aa] text-[#e77a00]">
              {meta.badge}
            </span>
          </div>

          <div className="flex items-center gap-3">
            <Link
              href="/"
              className="text-[13.5px] font-semibold text-[#7c6c62] hover:text-[#e77a00] px-3 py-1.5 rounded-full hover:bg-[#fff7ed] transition-colors"
            >
              Marketplace Home
            </Link>
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={isLoggingOut}
              onClick={handleLogout}
            >
              {isLoggingOut ? "Signing Out..." : "Sign Out"}
            </Button>
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-[1200px] w-full mx-auto px-4 sm:px-8 py-8 sm:py-10">
        {panelError ? (
          <div className="max-w-xl mx-auto bg-white rounded-3xl border border-[#ffccc7] p-8 shadow-sm text-center">
            <div className="w-12 h-12 mx-auto rounded-2xl bg-[#fff1f0] text-[#cf1322] flex items-center justify-center mb-4">
              <svg aria-hidden="true" className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M12 9v2m0 4h.01M5.07 19h13.86c1.54 0 2.5-1.67 1.73-3L13.73 4c-.77-1.33-2.69-1.33-3.46 0L3.34 16c-.77 1.33.19 3 1.73 3z"
                />
              </svg>
            </div>
            <h1 className="text-2xl font-extrabold text-[#32190f]">
              {panelError.status === 403 ? "Access Denied" : "Unable to Load Workspace"}
            </h1>
            <p className="text-sm text-[#7c6c62] mt-2 leading-relaxed">{panelError.message}</p>
            <div className="mt-6 flex justify-center gap-3">
              <Button href={user?.dashboard_route || "/dashboard"} variant="primary" size="md">
                Go to Your Dashboard
              </Button>
              <Button href="/" variant="secondary" size="md">
                Back to Home
              </Button>
            </div>
          </div>
        ) : activePanelUser ? (
          <div className="space-y-6">
            <div className="bg-white rounded-3xl border border-[#f1e5d8] p-6 sm:p-8 shadow-xs flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
              <div>
                <p className="text-[12px] font-bold uppercase tracking-wider text-[#e77a00]">
                  CouponMart · Authenticated Account Workspace
                </p>
                <h1 className="text-2xl sm:text-3xl font-extrabold text-[#32190f] mt-1">
                  {meta.title}
                </h1>
                <p className="text-sm text-[#7c6c62] mt-1">{meta.subtitle}</p>
              </div>
              <div className="flex flex-wrap gap-2">
                {activePanelUser.roles.map((role) => (
                  <span
                    key={role}
                    className="px-3 py-1 rounded-full text-xs font-bold bg-[#fff7ed] border border-[#fed7aa] text-[#32190f]"
                  >
                    {role}
                  </span>
                ))}
              </div>
            </div>

            {requiredPanel === "seller" ? (
              <SellerWorkspace />
            ) : (
              <>
                <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
                  {/* Verified Account Identity */}
                  <section className="lg:col-span-7 bg-white rounded-3xl border border-[#f1e5d8] p-6 shadow-xs space-y-4">
                    <h2 className="text-lg font-bold text-[#32190f]">Verified Account Details</h2>
                    <dl className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
                      <div className="p-3.5 rounded-2xl bg-[#fffcf8] border border-[#f1e5d8]">
                        <dt className="text-xs font-semibold text-[#88796f] uppercase">Full Name</dt>
                        <dd className="font-bold text-[#32190f] mt-1">{activePanelUser.full_name}</dd>
                      </div>
                      <div className="p-3.5 rounded-2xl bg-[#fffcf8] border border-[#f1e5d8]">
                        <dt className="text-xs font-semibold text-[#88796f] uppercase">Email Address</dt>
                        <dd className="font-bold text-[#32190f] mt-1 break-all">{activePanelUser.email}</dd>
                      </div>
                      <div className="p-3.5 rounded-2xl bg-[#fffcf8] border border-[#f1e5d8]">
                        <dt className="text-xs font-semibold text-[#88796f] uppercase">Email Verification</dt>
                        <dd className="font-bold text-[#389e0d] mt-1">
                          {activePanelUser.is_email_verified ? "Verified" : "Pending Verification"}
                        </dd>
                      </div>
                      <div className="p-3.5 rounded-2xl bg-[#fffcf8] border border-[#f1e5d8]">
                        <dt className="text-xs font-semibold text-[#88796f] uppercase">Account Status</dt>
                        <dd className="font-bold text-[#32190f] mt-1">{activePanelUser.account_status}</dd>
                      </div>
                    </dl>

                    {requiredPanel === "buyer" && (
                      <div className="pt-2 grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                        {[
                          { href: "/dashboard/wishlist", label: "My Wishlist" },
                          { href: "/dashboard/orders", label: "My Orders" },
                          { href: "/dashboard/coupons", label: "My Coupons" },
                          { href: "/dashboard/settings", label: "Settings" },
                        ].map((link) => (
                          <Link
                            key={link.href}
                            href={link.href}
                            className="text-center px-3 py-2.5 rounded-xl bg-[#fff7ed] border border-[#fed7aa] text-xs font-bold text-[#32190f] hover:bg-[#e77a00] hover:text-white transition-colors"
                          >
                            {link.label}
                          </Link>
                        ))}
                      </div>
                    )}

                    <div className="pt-2">
                      <h3 className="text-xs font-semibold text-[#88796f] uppercase mb-2">
                        Granted Permissions
                      </h3>
                      <div className="flex flex-wrap gap-1.5">
                        {activePanelUser.permissions.map((perm) => (
                          <span
                            key={perm}
                            className="px-2.5 py-1 rounded-lg bg-[#fffcf8] border border-[#f1e5d8] text-xs font-mono text-[#7c6c62]"
                          >
                            {perm}
                          </span>
                        ))}
                      </div>
                    </div>
                  </section>

                  {/* Profile Name Update + Navigation Check */}
                  <section className="lg:col-span-5 bg-white rounded-3xl border border-[#f1e5d8] p-6 shadow-xs space-y-5">
                    <div>
                      <h2 className="text-lg font-bold text-[#32190f]">Profile Settings</h2>
                      <p className="text-xs text-[#7c6c62] mt-1">
                        Update your display name. Role and status remain controlled by backend policy.
                      </p>
                    </div>

                    <form onSubmit={handleProfileSave} className="space-y-3">
                      <div>
                        <label
                          htmlFor="profile-full-name"
                          className="block text-xs font-semibold text-[#32190f] mb-1.5"
                        >
                          Display Name
                        </label>
                        <input
                          id="profile-full-name"
                          type="text"
                          value={editName}
                          onChange={(e) => setEditNameOverride(e.target.value)}
                          required
                          minLength={2}
                          maxLength={150}
                          className="w-full px-4 py-2.5 min-h-[44px] text-sm bg-white border border-[#f1e5d8] focus:border-[#e77a00] focus:ring-2 focus:ring-[#fed7aa] rounded-full outline-none"
                        />
                      </div>
                      {profileNotice && (
                        <p
                          role="status"
                          className={`text-xs font-medium ${
                            profileNotice.type === "success" ? "text-[#389e0d]" : "text-red-600"
                          }`}
                        >
                          {profileNotice.text}
                        </p>
                      )}
                      <Button type="submit" variant="primary" size="md" disabled={isSavingProfile}>
                        {isSavingProfile ? "Saving..." : "Save Name"}
                      </Button>
                    </form>

                    <div className="pt-4 border-t border-[#f1e5d8]">
                      <h3 className="text-xs font-semibold text-[#88796f] uppercase mb-2">
                        Panel Navigation (Backend Enforced)
                      </h3>
                      <div className="flex flex-wrap gap-2">
                        {(["buyer", "seller", "admin", "super-admin"] as DashboardPanel[]).map((panel) => (
                          <Link
                            key={panel}
                            href={PANEL_METADATA[panel].path}
                            className={`px-3 py-1.5 rounded-full text-xs font-semibold border transition-colors ${
                              requiredPanel === panel
                                ? "bg-[#e77a00] text-white border-[#e77a00]"
                                : "bg-[#fffcf8] text-[#32190f] border-[#f1e5d8] hover:border-[#fed7aa]"
                            }`}
                          >
                            {PANEL_METADATA[panel].badge}
                          </Link>
                        ))}
                      </div>
                    </div>
                  </section>
                </div>

                {requiredPanel === "buyer" && <BecomeSellerPanel />}
              </>
            )}

            <div className="bg-[#fff7ed] border border-[#fed7aa] rounded-2xl p-4 text-xs sm:text-[13px] text-[#7c6c62]">
              <strong className="text-[#32190f]">Workspace Scope:</strong> Buyer marketplace,
              guest/account cart, Razorpay checkout, Become a Seller, and Seller Listing
              management are active. Admin moderation and Seller KYC remain scheduled for upcoming
              phases.
            </div>
          </div>
        ) : null}
      </main>
    </div>
  );
}
