"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Button } from "@/components/ui/Button";
import { useAuth } from "@/features/auth/AuthContext";
import { extractApiError } from "@/features/auth/authService";
import { cartService, OrderResponse } from "@/features/cart/cartService";
import {
  isVerifiedCompletedOrder,
  PaymentSuccessCelebration,
} from "@/features/cart/PaymentSuccessCelebration";
import { MarketplaceShell } from "@/features/marketplace/MarketplaceShell";

function CheckoutSuccessInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const orderIdParam = searchParams.get("order_id");
  const parsedOrderId = orderIdParam ? Number(orderIdParam) : NaN;
  const isValidOrderId = Number.isInteger(parsedOrderId) && parsedOrderId > 0;

  const { isAuthenticated, isLoading: authLoading, isLoggingOut } = useAuth();

  const [order, setOrder] = useState<OrderResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [errorState, setErrorState] = useState<{
    status: number | null;
    message: string;
  } | null>(null);

  useEffect(() => {
    if (!authLoading && !isLoggingOut && !isAuthenticated) {
      const nextUrl = isValidOrderId
        ? `/checkout/success?order_id=${parsedOrderId}`
        : "/checkout/success";
      router.replace(`/login?next=${encodeURIComponent(nextUrl)}&reason=checkout_auth`);
    }
  }, [authLoading, isLoggingOut, isAuthenticated, isValidOrderId, parsedOrderId, router]);

  const handleRetry = useCallback(() => {
    if (!isValidOrderId) return;
    setLoading(true);
    setErrorState(null);
    void cartService
      .getOrder(parsedOrderId)
      .then((fetched) => {
        setOrder(fetched);
      })
      .catch((err: unknown) => {
        const parsed = extractApiError(err, "Unable to verify order details.");
        setOrder(null);
        setErrorState({ status: parsed.status, message: parsed.message });
      })
      .finally(() => {
        setLoading(false);
      });
  }, [isValidOrderId, parsedOrderId]);

  useEffect(() => {
    if (authLoading || isLoggingOut || !isAuthenticated || !isValidOrderId) return;
    let cancelled = false;
    cartService
      .getOrder(parsedOrderId)
      .then((fetched) => {
        if (cancelled) return;
        setOrder(fetched);
        setErrorState(null);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        const parsed = extractApiError(err, "Unable to verify order details.");
        setOrder(null);
        setErrorState({ status: parsed.status, message: parsed.message });
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [authLoading, isLoggingOut, isAuthenticated, isValidOrderId, parsedOrderId]);

  if (authLoading || isLoggingOut || !isAuthenticated) {
    return (
      <MarketplaceShell hideSidebar>
        <div className="bg-white rounded-3xl border border-[#f1e5d8] p-10 text-center text-sm text-[#7c6c62]">
          {isLoggingOut ? "Signing out securely..." : "Verifying your session..."}
        </div>
      </MarketplaceShell>
    );
  }

  if (!isValidOrderId) {
    return (
      <MarketplaceShell hideSidebar>
        <div className="max-w-xl mx-auto bg-white rounded-3xl border border-[#ffccc7] p-8 text-center space-y-4">
          <h1 className="text-xl font-extrabold text-[#32190f]">Order Not Found</h1>
          <p className="text-sm text-[#7c6c62]">Missing or invalid order reference in URL.</p>
          <div className="flex flex-wrap justify-center gap-3 pt-1">
            <Button href="/dashboard/orders" variant="secondary" size="md">
              View My Orders
            </Button>
            <Button href="/offers" variant="outline" size="md">
              Browse Offers
            </Button>
          </div>
        </div>
      </MarketplaceShell>
    );
  }

  if (loading) {
    return (
      <MarketplaceShell hideSidebar>
        <div className="max-w-4xl mx-auto space-y-4">
          <div className="h-72 rounded-[28px] bg-[#f6ebe0] animate-pulse" />
        </div>
      </MarketplaceShell>
    );
  }

  if (errorState || !order) {
    const isDenied = errorState?.status === 403;
    const isMissing = errorState?.status === 404 || errorState?.status === 400;
    return (
      <MarketplaceShell hideSidebar>
        <div className="max-w-xl mx-auto bg-white rounded-3xl border border-[#ffccc7] p-8 text-center space-y-4">
          <h1 className="text-xl font-extrabold text-[#32190f]">
            {isDenied
              ? "Order Access Denied"
              : isMissing
                ? "Order Not Found"
                : "Unable to Verify Payment Status"}
          </h1>
          <p className="text-sm text-[#7c6c62]">
            {errorState?.message || "We could not load this order."}
          </p>
          <div className="flex flex-wrap justify-center gap-3 pt-1">
            {!isDenied && !isMissing && (
              <Button type="button" onClick={handleRetry} variant="primary" size="md">
                Retry Verification Check
              </Button>
            )}
            <Button href="/dashboard/orders" variant="secondary" size="md">
              View My Orders
            </Button>
            <Button href="/offers" variant="outline" size="md">
              Browse Offers
            </Button>
          </div>
        </div>
      </MarketplaceShell>
    );
  }

  if (isVerifiedCompletedOrder(order)) {
    return (
      <MarketplaceShell hideSidebar>
        <div className="max-w-4xl mx-auto">
          <PaymentSuccessCelebration order={order} onOrderUpdated={setOrder} />
        </div>
      </MarketplaceShell>
    );
  }

  const latestPayment = order.payment_records[0];
  const isPending =
    order.order_status === "PENDING_PAYMENT" ||
    order.order_status === "PROCESSING" ||
    latestPayment?.payment_status === "AUTHORIZED" ||
    latestPayment?.payment_status === "PENDING";

  return (
    <MarketplaceShell hideSidebar>
      <div className="max-w-xl mx-auto bg-white rounded-3xl border border-[#fed7aa] p-8 text-center space-y-4">
        <span className="inline-block px-3 py-1 rounded-full bg-[#fff7ed] border border-[#fed7aa] text-xs font-bold text-[#c26300]">
          {order.order_status} • Payment: {latestPayment?.payment_status || "PENDING"}
        </span>
        <h1 className="text-xl font-extrabold text-[#32190f]">
          {isPending
            ? `Payment Pending for Order ${order.order_number}`
            : `Payment Not Completed for Order ${order.order_number}`}
        </h1>
        <p className="text-sm text-[#7c6c62]">
          {isPending
            ? "Your payment has not been captured yet. Coupon codes remain sealed until Razorpay confirms capture on the server."
            : latestPayment?.failure_description ||
              "This order does not have a verified captured payment, so coupon codes remain locked."}
        </p>
        <div className="flex flex-wrap justify-center gap-3 pt-2">
          {(order.order_status === "PENDING_PAYMENT" || order.order_status === "PAYMENT_FAILED") && (
            <Button href={`/checkout?order_id=${order.id}`} variant="primary" size="md">
              Return to Checkout
            </Button>
          )}
          <Button type="button" onClick={handleRetry} variant="outline" size="md">
            Refresh Status
          </Button>
          <Button href="/dashboard/orders" variant="secondary" size="md">
            View My Orders
          </Button>
        </div>
      </div>
    </MarketplaceShell>
  );
}

export default function CheckoutSuccessPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-[#fffcf8] p-8 text-sm text-[#7c6c62]">
          Loading payment confirmation...
        </div>
      }
    >
      <CheckoutSuccessInner />
    </Suspense>
  );
}
