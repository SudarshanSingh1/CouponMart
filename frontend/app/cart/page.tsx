"use client";

import React, { Suspense, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/Button";
import { useAuth } from "@/features/auth/AuthContext";
import { extractApiError } from "@/features/auth/authService";
import { useCart } from "@/features/cart/CartContext";
import { MarketplaceShell } from "@/features/marketplace/MarketplaceShell";
import { formatMoney } from "@/features/marketplace/marketplaceService";

function CartPageInner() {
  const router = useRouter();
  const { isAuthenticated } = useAuth();
  const { cart, isLoading, mergeWarnings, clearMergeWarnings, updateQuantity, removeItem } =
    useCart();

  const [busyItemId, setBusyItemId] = useState<number | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const handleQtyChange = async (itemId: number, nextQty: number) => {
    if (nextQty < 1 || busyItemId !== null) return;
    setBusyItemId(itemId);
    setActionError(null);
    try {
      await updateQuantity(itemId, nextQty);
    } catch (err: unknown) {
      const parsed = extractApiError(err, "Unable to update cart quantity.");
      setActionError(parsed.message);
    } finally {
      setBusyItemId(null);
    }
  };

  const handleRemove = async (itemId: number) => {
    if (busyItemId !== null) return;
    setBusyItemId(itemId);
    setActionError(null);
    try {
      await removeItem(itemId);
    } catch (err: unknown) {
      const parsed = extractApiError(err, "Unable to remove item.");
      setActionError(parsed.message);
    } finally {
      setBusyItemId(null);
    }
  };

  const handleProceedToCheckout = () => {
    if (!isAuthenticated) {
      router.push("/login?next=/checkout&reason=checkout_auth");
      return;
    }
    router.push("/checkout");
  };

  const hasAvailableItems = Boolean(
    cart?.items.some((i) => i.availability_status !== "UNAVAILABLE" && i.available_quantity >= i.quantity)
  );

  return (
    <MarketplaceShell>
      <div className="space-y-5">
        <div className="bg-white rounded-2xl border border-[#f1e5d8] p-6 shadow-2xs flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold text-[#32190f]">Shopping Cart</h1>
            <p className="text-sm text-[#7c6c62] mt-1">
              {isAuthenticated
                ? "Synced with your CouponMart account."
                : "Guest cart active — persists securely across refreshes without signing in."}
            </p>
          </div>
          <Link href="/offers" className="text-xs font-bold text-[#e77a00] hover:underline">
            Continue Browsing →
          </Link>
        </div>

        {(mergeWarnings.length > 0 || (cart?.notices && cart.notices.length > 0)) && (
          <div className="bg-[#fff7ed] border border-[#fed7aa] rounded-2xl p-4 space-y-1.5 text-xs text-[#32190f]">
            <div className="flex items-center justify-between">
              <strong className="font-bold">Cart Notices</strong>
              {mergeWarnings.length > 0 && (
                <button
                  type="button"
                  onClick={clearMergeWarnings}
                  className="text-[#e77a00] font-semibold hover:underline"
                >
                  Dismiss
                </button>
              )}
            </div>
            {[...mergeWarnings, ...(cart?.notices || [])].map((msg, idx) => (
              <p key={idx} className="text-[#7c6c62]">
                • {msg}
              </p>
            ))}
          </div>
        )}

        {actionError && (
          <div role="alert" className="bg-[#fff1f0] border border-[#ffccc7] rounded-2xl p-4 text-xs font-semibold text-[#cf1322]">
            {actionError}
          </div>
        )}

        {isLoading ? (
          <div className="h-48 rounded-2xl bg-[#f6ebe0] animate-pulse" />
        ) : !cart || cart.items.length === 0 ? (
          <div className="bg-white rounded-3xl border border-[#f1e5d8] p-12 text-center space-y-3 shadow-2xs">
            <h2 className="text-lg font-extrabold text-[#32190f]">Your cart is empty</h2>
            <p className="text-sm text-[#7c6c62] max-w-md mx-auto">
              Explore trending brand offers, categories, or search for coupons to add them to your
              guest cart.
            </p>
            <Button href="/offers" variant="primary" size="md">
              Explore Marketplace Offers
            </Button>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
            <div className="lg:col-span-8 space-y-3">
              {cart.items.map((item) => (
                <div
                  key={item.id}
                  className="bg-white rounded-2xl border border-[#f1e5d8] p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-2xs"
                >
                  <div className="flex items-start gap-3.5 min-w-0">
                    <div className="w-12 h-12 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] flex items-center justify-center p-1.5 shrink-0">
                      <Image
                        src={item.brand.logo_url || "/couponmart-favicon.png"}
                        alt={`${item.brand.name} logo`}
                        width={48}
                        height={36}
                        className="max-h-8 w-auto object-contain"
                      />
                    </div>
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-xs font-bold text-[#7c6c62]">{item.brand.name}</span>
                        {item.availability_status !== "AVAILABLE" && (
                          <span className="px-2 py-0.5 rounded-full bg-[#fff1f0] border border-[#ffccc7] text-[10px] font-bold text-[#cf1322]">
                            {item.availability_status.replaceAll("_", " ")}
                          </span>
                        )}
                      </div>
                      <Link
                        href={`/coupons/${item.listing_slug}`}
                        className="text-sm font-extrabold text-[#32190f] hover:text-[#e77a00] line-clamp-1"
                      >
                        {item.title}
                      </Link>
                      <p className="text-xs text-[#7c6c62] mt-0.5">
                        Seller: {item.seller_display_name} • {item.available_quantity} available
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center justify-between sm:justify-end gap-4 shrink-0">
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        aria-label={`Decrease quantity for ${item.title}`}
                        disabled={item.quantity <= 1 || busyItemId === item.id}
                        onClick={() => handleQtyChange(item.id, item.quantity - 1)}
                        className="w-7 h-7 rounded-full border border-[#f1e5d8] bg-[#fffcf8] font-bold text-xs disabled:opacity-40"
                      >
                        -
                      </button>
                      <span className="w-6 text-center text-xs font-extrabold">{item.quantity}</span>
                      <button
                        type="button"
                        aria-label={`Increase quantity for ${item.title}`}
                        disabled={
                          item.quantity >= Math.min(item.available_quantity, 10) ||
                          busyItemId === item.id
                        }
                        onClick={() => handleQtyChange(item.id, item.quantity + 1)}
                        className="w-7 h-7 rounded-full border border-[#f1e5d8] bg-[#fffcf8] font-bold text-xs disabled:opacity-40"
                      >
                        +
                      </button>
                    </div>

                    <div className="text-right min-w-[78px]">
                      <p className="text-sm font-extrabold text-[#32190f]">
                        {formatMoney(item.line_total, item.currency)}
                      </p>
                      <p className="text-[11px] text-[#88796f]">
                        {formatMoney(item.unit_price, item.currency)} each
                      </p>
                    </div>

                    <button
                      type="button"
                      disabled={busyItemId === item.id}
                      onClick={() => handleRemove(item.id)}
                      className="text-xs font-semibold text-red-600 hover:underline"
                    >
                      Remove
                    </button>
                  </div>
                </div>
              ))}
            </div>

            <aside className="lg:col-span-4 bg-white rounded-2xl border border-[#f1e5d8] p-5 sm:p-6 shadow-2xs space-y-4">
              <h2 className="text-base font-extrabold text-[#32190f]">Order Summary</h2>
              <dl className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <dt className="text-[#7c6c62]">Total Units</dt>
                  <dd className="font-bold text-[#32190f]">{cart.total_quantity}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[#7c6c62]">Subtotal</dt>
                  <dd className="font-bold text-[#32190f]">
                    {formatMoney(cart.subtotal_amount, cart.currency)}
                  </dd>
                </div>
                <div className="flex justify-between pt-2 border-t border-[#f1e5d8] text-base">
                  <dt className="font-extrabold text-[#32190f]">Estimated Total</dt>
                  <dd className="font-extrabold text-[#e77a00]">
                    {formatMoney(cart.subtotal_amount, cart.currency)}
                  </dd>
                </div>
              </dl>

              <Button
                type="button"
                variant="primary"
                size="lg"
                fullWidth
                disabled={!hasAvailableItems}
                onClick={handleProceedToCheckout}
              >
                {isAuthenticated ? "Proceed to Checkout →" : "Sign In to Checkout →"}
              </Button>

              {!isAuthenticated && (
                <p className="text-[11.5px] text-[#7c6c62] text-center leading-relaxed">
                  Your guest cart will automatically restore and merge into your account after you
                  sign in.
                </p>
              )}
            </aside>
          </div>
        )}
      </div>
    </MarketplaceShell>
  );
}

export default function CartPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#fffcf8] p-8 text-sm">Loading cart...</div>}>
      <CartPageInner />
    </Suspense>
  );
}
