"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Button } from "@/components/ui/Button";
import { extractApiError } from "@/features/auth/authService";
import { useAuth } from "@/features/auth/AuthContext";
import {
  BuyerCouponEntry,
  cartService,
  PromoEntitlement,
} from "@/features/cart/cartService";
import { MarketplaceShell } from "@/features/marketplace/MarketplaceShell";
import { formatMoney } from "@/features/marketplace/marketplaceService";

function MyCouponsInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const orderIdParam = searchParams.get("order_id");
  const parsedOrderId = orderIdParam ? Number(orderIdParam) : NaN;
  const orderFilterId = Number.isInteger(parsedOrderId) && parsedOrderId > 0 ? parsedOrderId : undefined;
  const { isAuthenticated, isLoading: authLoading, isLoggingOut } = useAuth();
  const [coupons, setCoupons] = useState<BuyerCouponEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [redeemAmounts, setRedeemAmounts] = useState<Record<number, string>>({});
  const [redeemRefs, setRedeemRefs] = useState<Record<number, string>>({});
  const [redeemingId, setRedeemingId] = useState<number | null>(null);
  const [redeemErrorById, setRedeemErrorById] = useState<Record<number, string>>({});

  const handleRedeemEntitlement = async (ent: PromoEntitlement) => {
    if (redeemingId === ent.id) return;
    setRedeemErrorById((prev) => {
      const next = { ...prev };
      delete next[ent.id];
      return next;
    });

    const rawAmount = (redeemAmounts[ent.id] ?? "").trim();
    let parsedAmount: number | null = null;
    if (rawAmount !== "") {
      const n = Number(rawAmount);
      if (!Number.isFinite(n) || n < 0) {
        setRedeemErrorById((prev) => ({
          ...prev,
          [ent.id]: "Enter a valid non-negative qualifying order amount.",
        }));
        return;
      }
      parsedAmount = n;
    } else if (ent.min_purchase_amount && Number(ent.min_purchase_amount) > 0) {
      setRedeemErrorById((prev) => ({
        ...prev,
        [ent.id]: `Enter a qualifying order amount of at least ${formatMoney(ent.min_purchase_amount)}.`,
      }));
      return;
    }

    setRedeemingId(ent.id);
    try {
      const updated = await cartService.redeemEntitlement(ent.id, {
        purchase_amount: parsedAmount,
        reference: (redeemRefs[ent.id] ?? "").trim() || null,
      });
      setCoupons((prev) =>
        prev.map((entry) => ({
          ...entry,
          entitlements: entry.entitlements.map((item) => (item.id === ent.id ? updated : item)),
        }))
      );
    } catch (err) {
      const parsed = extractApiError(err, "Unable to redeem entitlement.");
      setRedeemErrorById((prev) => ({ ...prev, [ent.id]: parsed.message }));
    } finally {
      setRedeemingId(null);
    }
  };

  useEffect(() => {
    if (authLoading || isLoggingOut) return;
    if (!isAuthenticated) {
      const nextUrl = orderFilterId
        ? `/dashboard/coupons?order_id=${orderFilterId}`
        : "/dashboard/coupons";
      router.replace(`/login?next=${encodeURIComponent(nextUrl)}`);
      return;
    }
    let active = true;
    cartService
      .listMyCoupons(orderFilterId)
      .then((res) => {
        if (active) setCoupons(res);
      })
      .catch(() => {
        if (active) setCoupons([]);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [authLoading, isAuthenticated, isLoggingOut, orderFilterId, router]);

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
            <h1 className="text-2xl font-extrabold text-[#32190f]">My Coupons</h1>
            <p className="text-sm text-[#7c6c62] mt-1">
              Reserved and confirmed buyer coupons. Private codes remain sealed while payment is
              pending.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            {orderFilterId && (
              <Link
                href="/dashboard/coupons"
                className="text-xs font-bold text-[#32190f] bg-[#fff7ed] border border-[#fed7aa] px-3 py-1.5 rounded-full hover:bg-[#ffedd5]"
              >
                Show All Coupons
              </Link>
            )}
            <Link href="/dashboard/orders" className="text-xs font-bold text-[#e77a00] hover:underline">
              View Orders →
            </Link>
          </div>
        </div>

        {loading || authLoading ? (
          <div className="h-44 rounded-2xl bg-[#f6ebe0] animate-pulse" />
        ) : coupons.length === 0 ? (
          <div className="bg-white rounded-3xl border border-[#f1e5d8] p-10 text-center space-y-3">
            <h2 className="text-lg font-extrabold text-[#32190f]">No coupons purchased yet</h2>
            <p className="text-sm text-[#7c6c62]">
              Coupons unlocked after completed checkout appear here with your voucher credentials.
            </p>
            <Button href="/offers" variant="primary" size="md">
              Explore Offers
            </Button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {coupons.map((c, idx) => (
              <div
                key={`${c.order_id}-${idx}`}
                className="bg-white rounded-2xl border border-[#f1e5d8] p-5 shadow-2xs space-y-2.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="text-xs font-bold text-[#e77a00]">{c.brand_name}</span>
                    {c.fulfillment_method === "PROMO_ENTITLEMENT" && (
                      <span className="px-2 py-0.5 rounded-full bg-[#fff7ed] border border-[#fed7aa] text-[10px] font-bold text-[#b45309]">
                        CouponMart Entitlement
                      </span>
                    )}
                  </div>
                  <span
                    className={`px-2.5 py-0.5 rounded-full border text-[11px] font-bold ${
                      c.code_release_status === "AVAILABLE_FOR_REDEMPTION"
                        ? "bg-emerald-50 border-emerald-200 text-emerald-700"
                        : "bg-[#fff7ed] border-[#fed7aa] text-[#c26300]"
                    }`}
                  >
                    {c.code_release_status.replaceAll("_", " ")}
                  </span>
                </div>
                <h2 className="text-sm font-extrabold text-[#32190f]">{c.listing_title}</h2>
                <p className="text-xs text-[#7c6c62]">
                  Order {c.order_number} • Qty {c.quantity} • {formatMoney(c.unit_price)}
                </p>
                {c.code_release_status === "AVAILABLE_FOR_REDEMPTION" &&
                (c.entitlements?.length > 0 || c.revealed_codes.length > 0) ? (
                  <div className="pt-2 border-t border-[#f8efe5] space-y-2.5">
                    {c.entitlements && c.entitlements.length > 0 ? (
                      <div className="space-y-2.5">
                        <p className="text-[11px] font-bold text-emerald-700">
                          Promotional Entitlement Credentials
                        </p>
                        {c.entitlements.map((ent) => {
                          const hasMinSpend =
                            ent.min_purchase_amount && Number(ent.min_purchase_amount) > 0;
                          const entError = redeemErrorById[ent.id];
                          return (
                            <div
                              key={ent.id}
                              className="rounded-xl bg-[#fffcf8] border border-[#f1e5d8] p-3 space-y-2"
                            >
                              <div className="flex flex-wrap items-center justify-between gap-2">
                                <code className="px-2.5 py-1 rounded-lg bg-white border border-[#fed7aa] font-mono text-xs font-bold text-[#32190f] select-all">
                                  {ent.entitlement_code || ent.code_hint}
                                </code>
                                <span
                                  className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${
                                    ent.entitlement_status === "REDEEMED"
                                      ? "bg-emerald-50 border-emerald-200 text-emerald-700"
                                      : ent.entitlement_status === "ISSUED"
                                      ? "bg-[#fff7ed] border-[#fed7aa] text-[#b45309]"
                                      : "bg-neutral-100 border-neutral-200 text-neutral-600"
                                  }`}
                                >
                                  {ent.entitlement_status}
                                </span>
                              </div>

                              {ent.entitlement_status === "REDEEMED" ? (
                                <div className="rounded-lg bg-emerald-50 border border-emerald-200 px-3 py-2 text-[11px] text-emerald-800 space-y-0.5">
                                  <p className="font-bold">
                                    Redeemed on CouponMart ✓{" "}
                                    {ent.redemption_receipt_code && (
                                      <span className="font-mono">
                                        ({ent.redemption_receipt_code})
                                      </span>
                                    )}
                                  </p>
                                  {ent.redeemed_at && (
                                    <p>
                                      Redeemed on{" "}
                                      {new Date(ent.redeemed_at).toLocaleString("en-IN")}
                                      {ent.redemption_order_reference
                                        ? ` • Ref: ${ent.redemption_order_reference}`
                                        : ""}
                                    </p>
                                  )}
                                </div>
                              ) : ent.entitlement_status === "ISSUED" ? (
                                <div className="space-y-2 pt-1">
                                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                                    {hasMinSpend && (
                                      <input
                                        type="number"
                                        min="0"
                                        step="0.01"
                                        aria-label={`Qualifying order value for entitlement ${ent.id}`}
                                        placeholder={`Order value (min ₹${ent.min_purchase_amount})`}
                                        value={redeemAmounts[ent.id] ?? ""}
                                        onChange={(e) =>
                                          setRedeemAmounts((prev) => ({
                                            ...prev,
                                            [ent.id]: e.target.value,
                                          }))
                                        }
                                        className="px-2.5 py-1.5 rounded-lg border border-[#f1e5d8] bg-white text-xs text-[#32190f]"
                                      />
                                    )}
                                    <input
                                      type="text"
                                      maxLength={64}
                                      aria-label={`Redemption reference for entitlement ${ent.id}`}
                                      placeholder="Optional note / bill reference"
                                      value={redeemRefs[ent.id] ?? ""}
                                      onChange={(e) =>
                                        setRedeemRefs((prev) => ({
                                          ...prev,
                                          [ent.id]: e.target.value,
                                        }))
                                      }
                                      className={`px-2.5 py-1.5 rounded-lg border border-[#f1e5d8] bg-white text-xs text-[#32190f] ${
                                        hasMinSpend ? "" : "sm:col-span-2"
                                      }`}
                                    />
                                  </div>
                                  {entError && (
                                    <p role="alert" className="text-[11px] font-semibold text-[#cf1322]">
                                      {entError}
                                    </p>
                                  )}
                                  <Button
                                    type="button"
                                    variant="primary"
                                    size="sm"
                                    disabled={redeemingId === ent.id}
                                    onClick={() => handleRedeemEntitlement(ent)}
                                  >
                                    {redeemingId === ent.id
                                      ? "Redeeming..."
                                      : "Redeem Entitlement"}
                                  </Button>
                                </div>
                              ) : (
                                <p className="text-[11px] text-neutral-600">
                                  Entitlement is {ent.entitlement_status.toLowerCase()}.
                                </p>
                              )}
                            </div>
                          );
                        })}
                      </div>
                    ) : (
                      <>
                        <p className="text-[11px] font-bold text-emerald-700">
                          Unlocked Voucher Credentials
                        </p>
                        <div className="flex flex-wrap gap-2">
                          {c.revealed_codes.map((code, codeIdx) => (
                            <code
                              key={`${c.order_id}-${codeIdx}`}
                              className="px-3 py-1.5 rounded-lg bg-[#fffcf8] border border-[#fed7aa] font-mono text-xs font-bold text-[#32190f] select-all"
                            >
                              {code}
                            </code>
                          ))}
                        </div>
                      </>
                    )}
                    {(c.min_purchase_amount || c.expires_at) && (
                      <div className="flex flex-wrap gap-3 text-[11px] text-[#7c6c62]">
                        {c.min_purchase_amount && Number(c.min_purchase_amount) > 0 && (
                          <span>Min purchase: {formatMoney(c.min_purchase_amount)}</span>
                        )}
                        {c.expires_at && (
                          <span>
                            Valid until{" "}
                            {new Date(c.expires_at).toLocaleDateString("en-IN", {
                              day: "numeric",
                              month: "short",
                              year: "numeric",
                            })}
                          </span>
                        )}
                      </div>
                    )}
                    {c.redemption_instructions && (
                      <div className="rounded-xl bg-[#fffcf8] border border-[#f1e5d8] p-2.5 text-[11px] text-[#594b42] whitespace-pre-line">
                        <strong className="text-[#32190f]">How to redeem:</strong>{" "}
                        {c.redemption_instructions}
                      </div>
                    )}
                  </div>
                ) : (
                  <p className="text-[11px] text-[#88796f] pt-1">
                    Payment confirmation required before coupon credentials are released.
                  </p>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </MarketplaceShell>
  );
}

export default function MyCouponsPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#fffcf8] p-8 text-sm">Loading my coupons...</div>}>
      <MyCouponsInner />
    </Suspense>
  );
}
