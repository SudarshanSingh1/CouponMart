"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/Button";
import { useAuth } from "@/features/auth/AuthContext";
import { extractApiError } from "@/features/auth/authService";
import { cartService, OrderResponse } from "@/features/cart/cartService";
import { MarketplaceShell } from "@/features/marketplace/MarketplaceShell";
import { formatMoney } from "@/features/marketplace/marketplaceService";

function OrdersInner() {
  const router = useRouter();
  const { isAuthenticated, isLoading: authLoading, isLoggingOut } = useAuth();
  const [orders, setOrders] = useState<OrderResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    if (authLoading || isLoggingOut) return;
    if (!isAuthenticated) {
      router.replace("/login?next=/dashboard/orders");
      return;
    }
    let active = true;
    cartService
      .listOrders()
      .then((res) => {
        if (active) setOrders(res);
      })
      .catch(() => {
        if (active) setOrders([]);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [authLoading, isAuthenticated, isLoggingOut, router]);

  const handleCancel = async (orderId: number) => {
    setNotice(null);
    try {
      const updated = await cartService.cancelOrder(orderId);
      setOrders((prev) => prev.map((o) => (o.id === orderId ? updated : o)));
      setNotice(`Order ${updated.order_number} cancelled and inventory released.`);
    } catch (err: unknown) {
      const parsed = extractApiError(err, "Unable to cancel order.");
      setNotice(parsed.message);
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
            <h1 className="text-2xl font-extrabold text-[#32190f]">My Orders</h1>
            <p className="text-sm text-[#7c6c62] mt-1">
              Track your order status, reserved inventory, and Razorpay payment status.
            </p>
          </div>
          <Link href="/dashboard" className="text-xs font-bold text-[#e77a00] hover:underline">
            Account Workspace →
          </Link>
        </div>

        {notice && (
          <p role="status" className="rounded-2xl bg-[#fff7ed] border border-[#fed7aa] p-4 text-xs font-semibold text-[#32190f]">
            {notice}
          </p>
        )}

        {loading || authLoading ? (
          <div className="h-44 rounded-2xl bg-[#f6ebe0] animate-pulse" />
        ) : orders.length === 0 ? (
          <div className="bg-white rounded-3xl border border-[#f1e5d8] p-10 text-center space-y-3">
            <h2 className="text-lg font-extrabold text-[#32190f]">No orders yet</h2>
            <p className="text-sm text-[#7c6c62]">
              Add coupon offers to your cart and complete checkout to track your orders.
            </p>
            <Button href="/offers" variant="primary" size="md">
              Browse Marketplace
            </Button>
          </div>
        ) : (
          <div className="space-y-4">
            {orders.map((order) => (
              <div
                key={order.id}
                className="bg-white rounded-2xl border border-[#f1e5d8] p-5 shadow-2xs space-y-3"
              >
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#f8efe5] pb-3">
                  <div>
                    <p className="text-sm font-extrabold text-[#32190f]">{order.order_number}</p>
                    <p className="text-xs text-[#7c6c62]">
                      {new Date(order.created_at).toLocaleString("en-IN")}
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="px-2.5 py-1 rounded-full bg-[#fff7ed] border border-[#fed7aa] text-xs font-bold text-[#c26300]">
                      Order: {order.order_status}
                    </span>
                    <span className="px-2.5 py-1 rounded-full bg-[#fffcf8] border border-[#f1e5d8] text-xs font-bold text-[#7c6c62]">
                      Payment: {order.payment_records[0]?.payment_status || "NONE"}
                    </span>
                  </div>
                </div>

                <ul className="space-y-1.5 text-sm">
                  {order.items.map((item) => (
                    <li key={item.id} className="flex justify-between gap-2">
                      <span className="font-semibold text-[#32190f]">
                        {item.quantity} × {item.brand_name_snapshot} — {item.listing_title_snapshot}
                      </span>
                      <span className="font-bold">
                        {formatMoney(item.line_total, order.currency)}
                      </span>
                    </li>
                  ))}
                </ul>

                {order.payment_records[0]?.failure_description && (
                  <p className="text-xs text-red-600 bg-red-50 border border-red-200 rounded-xl px-3 py-2">
                    {order.payment_records[0].failure_description}
                  </p>
                )}

                <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-[#f8efe5]">
                  <span className="text-sm font-extrabold text-[#e77a00]">
                    Total: {formatMoney(order.total_amount, order.currency)}
                  </span>
                  <div className="flex flex-wrap items-center gap-2">
                    {(order.order_status === "PENDING_PAYMENT" ||
                      order.order_status === "PAYMENT_FAILED") && (
                      <>
                        <Link
                          href={`/checkout?order_id=${order.id}`}
                          className="px-4 py-1.5 rounded-full bg-[#e77a00] hover:bg-[#c26300] text-white text-xs font-bold transition-colors"
                        >
                          {order.order_status === "PAYMENT_FAILED"
                            ? "Retry Payment"
                            : "Complete Payment"}
                        </Link>
                        <button
                          type="button"
                          onClick={() => handleCancel(order.id)}
                          className="px-3.5 py-1.5 rounded-full border border-red-200 text-xs font-bold text-red-600 hover:bg-red-50"
                        >
                          Cancel Reservation
                        </button>
                      </>
                    )}
                    {order.order_status === "COMPLETED" && (
                      <>
                        <Link
                          href={`/dashboard/coupons?order_id=${order.id}`}
                          className="px-4 py-1.5 rounded-full bg-emerald-50 border border-emerald-200 text-xs font-bold text-emerald-700 hover:bg-emerald-100 transition-colors"
                        >
                          View My Coupons →
                        </Link>
                        <Link
                          href={`/checkout/success?order_id=${order.id}`}
                          className="px-3.5 py-1.5 rounded-full border border-[#f1e5d8] text-xs font-bold text-[#32190f] hover:bg-[#fff7ed] transition-colors"
                        >
                          Receipt
                        </Link>
                      </>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </MarketplaceShell>
  );
}

export default function OrdersPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#fffcf8] p-8 text-sm">Loading orders...</div>}>
      <OrdersInner />
    </Suspense>
  );
}
