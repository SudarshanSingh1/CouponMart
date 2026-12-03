"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/Button";
import { useAuth } from "@/features/auth/AuthContext";
import { MarketplaceShell } from "@/features/marketplace/MarketplaceShell";
import { marketplaceService, WishlistEntry } from "@/features/marketplace/marketplaceService";
import { OfferCard } from "@/features/marketplace/OfferCard";

function WishlistInner() {
  const router = useRouter();
  const { isAuthenticated, isLoading: authLoading, isLoggingOut } = useAuth();
  const [items, setItems] = useState<WishlistEntry[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (authLoading || isLoggingOut) return;
    if (!isAuthenticated) {
      router.replace("/login?next=/dashboard/wishlist");
      return;
    }
    let active = true;
    marketplaceService
      .getWishlist()
      .then((res) => {
        if (active) setItems(res);
      })
      .catch(() => {
        if (active) setItems([]);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [authLoading, isAuthenticated, isLoggingOut, router]);

  const handleRemove = async (listingId: number) => {
    try {
      await marketplaceService.removeFromWishlist(listingId);
      setItems((prev) => prev.filter((item) => item.listing.id !== listingId));
    } catch {
      // ignore
    }
  };

  if (isLoggingOut || (!authLoading && !isAuthenticated)) {
    return (
      <MarketplaceShell>
        <div className="bg-white rounded-3xl border border-[#f1e5d8] p-10 text-center text-sm text-[#7c6c62]">
          {isLoggingOut ? "Signing out securely..." : "Redirecting to sign in..."}
        </div>
      </MarketplaceShell>
    );
  }

  return (
    <MarketplaceShell>
      <div className="space-y-5">
        <div className="bg-white rounded-2xl border border-[#f1e5d8] p-6 shadow-2xs flex items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold text-[#32190f]">My Wishlist</h1>
            <p className="text-sm text-[#7c6c62] mt-1">
              Saved coupon listings linked to your authenticated CouponMart account.
            </p>
          </div>
          <Link href="/dashboard" className="text-xs font-bold text-[#e77a00] hover:underline">
            Account Workspace →
          </Link>
        </div>

        {loading || authLoading ? (
          <div className="h-44 rounded-2xl bg-[#f6ebe0] animate-pulse" />
        ) : items.length === 0 ? (
          <div className="bg-white rounded-3xl border border-[#f1e5d8] p-10 text-center space-y-3">
            <h2 className="text-lg font-extrabold text-[#32190f]">No saved coupons yet</h2>
            <p className="text-sm text-[#7c6c62]">
              Click &ldquo;Save to Wishlist&rdquo; on any coupon detail page to keep track of it.
            </p>
            <Button href="/offers" variant="primary" size="md">
              Browse Offers
            </Button>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
            {items.map((entry) => (
              <div key={entry.id} className="space-y-2">
                <OfferCard offer={entry.listing} />
                <button
                  type="button"
                  onClick={() => handleRemove(entry.listing.id)}
                  className="w-full py-1.5 rounded-xl border border-[#f1e5d8] bg-white text-xs font-semibold text-red-600 hover:bg-red-50"
                >
                  Remove from Wishlist
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </MarketplaceShell>
  );
}

export default function WishlistPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#fffcf8] p-8 text-sm">Loading wishlist...</div>}>
      <WishlistInner />
    </Suspense>
  );
}
