"use client";

import React, { FormEvent, Suspense, useEffect, useRef, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Button } from "@/components/ui/Button";
import { useAuth } from "@/features/auth/AuthContext";
import { extractApiError } from "@/features/auth/authService";
import { useCart } from "@/features/cart/CartContext";
import { cartService, OrderResponse, PaymentConfig } from "@/features/cart/cartService";
import { isVerifiedCompletedOrder } from "@/features/cart/PaymentSuccessCelebration";
import { MarketplaceShell } from "@/features/marketplace/MarketplaceShell";
import { formatMoney } from "@/features/marketplace/marketplaceService";

const PaymentSuccessCelebration = dynamic(
  () => import("@/features/cart/PaymentSuccessCelebration").then((m) => m.PaymentSuccessCelebration),
  { ssr: false }
);

const RAZORPAY_CHECKOUT_SCRIPT_URL = "https://checkout.razorpay.com/v1/checkout.js";

interface RazorpaySuccessResponse {
  razorpay_payment_id: string;
  razorpay_order_id: string;
  razorpay_signature: string;
}

interface RazorpayFailedEvent {
  error?: {
    code?: string;
    description?: string;
    reason?: string;
    metadata?: {
      order_id?: string;
      payment_id?: string;
    };
  };
}

interface RazorpayInstance {
  open: () => void;
  on: (event: "payment.failed", callback: (response: RazorpayFailedEvent) => void) => void;
}

interface RazorpayOptions {
  key: string;
  amount: number;
  currency: string;
  name: string;
  description: string;
  order_id: string;
  prefill?: {
    name?: string;
    email?: string;
  };
  theme?: {
    color?: string;
  };
  modal?: {
    ondismiss?: () => void;
  };
  handler: (response: RazorpaySuccessResponse) => void;
}

type RazorpayConstructor = new (options: RazorpayOptions) => RazorpayInstance;

declare global {
  interface Window {
    Razorpay?: RazorpayConstructor;
  }
}

function generateIdempotencyKey(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return `cm-${crypto.randomUUID()}`;
  }
  return `cm-${Date.now()}-${Math.random().toString(36).slice(2, 12)}`;
}

function loadRazorpayScript(): Promise<RazorpayConstructor> {
  return new Promise((resolve, reject) => {
    if (typeof window === "undefined") {
      reject(new Error("Razorpay Checkout requires a browser environment."));
      return;
    }
    if (window.Razorpay) {
      resolve(window.Razorpay);
      return;
    }

    const existing = document.querySelector<HTMLScriptElement>(
      `script[src="${RAZORPAY_CHECKOUT_SCRIPT_URL}"]`,
    );
    if (existing) {
      existing.addEventListener("load", () => {
        if (window.Razorpay) resolve(window.Razorpay);
        else reject(new Error("Razorpay script loaded without initializing Checkout."));
      });
      existing.addEventListener("error", () => {
        reject(new Error("Failed to load Razorpay Checkout script."));
      });
      return;
    }

    const script = document.createElement("script");
    script.src = RAZORPAY_CHECKOUT_SCRIPT_URL;
    script.async = true;
    script.onload = () => {
      if (window.Razorpay) resolve(window.Razorpay);
      else reject(new Error("Razorpay script loaded without initializing Checkout."));
    };
    script.onerror = () => {
      reject(new Error("Could not load Razorpay Checkout. Please check your network and retry."));
    };
    document.body.appendChild(script);
  });
}

function CheckoutInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const orderIdParam = searchParams.get("order_id");
  const { isAuthenticated, isLoading: authLoading, isLoggingOut } = useAuth();
  const { cart, isLoading: cartLoading, mergeWarnings, refreshCart } = useCart();

  const idempotencyKeyRef = useRef<string>(generateIdempotencyKey());
  const inFlightRef = useRef(false);
  const verifyingRef = useRef(false);

  const [paymentConfig, setPaymentConfig] = useState<PaymentConfig | null>(null);
  const [configLoading, setConfigLoading] = useState(true);
  const [activeOrder, setActiveOrder] = useState<OrderResponse | null>(null);
  const [orderLoading, setOrderLoading] = useState(Boolean(orderIdParam));
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [verifying, setVerifying] = useState(false);
  const [cancelling, setCancelling] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusNotice, setStatusNotice] = useState<string | null>(null);

  useEffect(() => {
    if (!authLoading && !isLoggingOut && !isAuthenticated) {
      const nextUrl = orderIdParam
        ? `/checkout?order_id=${encodeURIComponent(orderIdParam)}`
        : "/checkout";
      router.replace(`/login?next=${encodeURIComponent(nextUrl)}&reason=checkout_auth`);
    }
  }, [authLoading, isLoggingOut, isAuthenticated, orderIdParam, router]);

  useEffect(() => {
    if (authLoading || !isAuthenticated) return;
    let cancelled = false;

    async function fetchCheckoutState() {
      try {
        const cfg = await cartService.getPaymentConfig();
        if (cancelled) return;
        setPaymentConfig(cfg);
        if (orderIdParam) {
          const numericId = Number(orderIdParam);
          if (Number.isInteger(numericId) && numericId > 0) {
            const matched = await cartService.getOrder(numericId);
            if (cancelled) return;
            setActiveOrder(matched);
          } else {
            setError("Invalid order reference in URL.");
          }
        }
      } catch (err: unknown) {
        if (cancelled) return;
        const parsed = extractApiError(err, "Unable to load payment configuration.");
        setError(parsed.message);
      } finally {
        if (!cancelled) {
          setConfigLoading(false);
          setOrderLoading(false);
        }
      }
    }

    void fetchCheckoutState();
    return () => {
      cancelled = true;
    };
  }, [authLoading, isAuthenticated, orderIdParam]);

  useEffect(() => {
    if (authLoading || !isAuthenticated || !activeOrder) return;
    const latestStatus = activeOrder.payment_records[0]?.payment_status;
    const shouldPollCapture =
      activeOrder.order_status === "PENDING_PAYMENT" &&
      (latestStatus === "AUTHORIZED" || latestStatus === "PENDING");
    if (!shouldPollCapture) return;

    let cancelled = false;
    let attempts = 0;
    const timer = window.setInterval(() => {
      attempts += 1;
      if (attempts > 10) {
        window.clearInterval(timer);
        return;
      }
      void cartService
        .getOrder(activeOrder.id)
        .then((latest) => {
          if (cancelled) return;
          setActiveOrder(latest);
          if (isVerifiedCompletedOrder(latest)) {
            window.clearInterval(timer);
            void refreshCart().finally(() => {
              if (!cancelled) {
                router.replace(`/checkout/success?order_id=${latest.id}`);
              }
            });
          }
        })
        .catch(() => {
          // Keep current state cleanly
        });
    }, 3000);

    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, [authLoading, isAuthenticated, activeOrder, refreshCart, router]);

  const handleCancelReservation = async () => {
    if (!activeOrder || cancelling) return;
    setCancelling(true);
    setError(null);
    try {
      const cancelled = await cartService.cancelOrder(activeOrder.id);
      setActiveOrder(cancelled);
      setStatusNotice("Order cancelled and reserved coupon stock released.");
      idempotencyKeyRef.current = generateIdempotencyKey();
      await refreshCart();
    } catch (err: unknown) {
      const parsed = extractApiError(err, "Could not cancel order.");
      setError(parsed.message);
    } finally {
      setCancelling(false);
    }
  };

  const handlePay = async (event?: FormEvent<HTMLFormElement>) => {
    if (event) event.preventDefault();
    if (inFlightRef.current || submitting || verifying) return;
    if (!paymentConfig?.configured) {
      setError("Online payments are not active right now because Razorpay credentials are missing.");
      return;
    }
    if (!activeOrder && (!cart || cart.items.length === 0)) {
      setError("Your cart is empty. Add coupons before checking out.");
      return;
    }

    inFlightRef.current = true;
    setSubmitting(true);
    setError(null);
    setStatusNotice(null);

    try {
      const checkoutOrder = await cartService.createRazorpayOrder({
        idempotency_key: idempotencyKeyRef.current,
        order_id: activeOrder?.id,
        notes: activeOrder ? null : notes.trim() || null,
      });
      setActiveOrder(checkoutOrder.order);
      idempotencyKeyRef.current = generateIdempotencyKey();
      await refreshCart();

      const RazorpayCheckout = await loadRazorpayScript();

      const rzp = new RazorpayCheckout({
        key: checkoutOrder.razorpay_key_id,
        amount: checkoutOrder.amount_subunits,
        currency: checkoutOrder.currency,
        name: "CouponMart",
        description: checkoutOrder.description,
        order_id: checkoutOrder.razorpay_order_id,
        prefill: {
          name: checkoutOrder.prefill_name,
          email: checkoutOrder.prefill_email,
        },
        theme: {
          color: "#e77a00",
        },
        modal: {
          ondismiss: () => {
            if (verifyingRef.current) return;
            void (async () => {
              try {
                const updated = await cartService.recordRazorpayFailure({
                  order_id: checkoutOrder.order.id,
                  razorpay_order_id: checkoutOrder.razorpay_order_id,
                  error_code: "CHECKOUT_DISMISSED",
                  error_description: "Payment window closed before completion.",
                  cancelled_by_user: true,
                });
                setActiveOrder(updated);
              } catch {
                // Keep UI responsive if failure recording hits a concurrent webhook
              } finally {
                inFlightRef.current = false;
                setSubmitting(false);
                setError(
                  "Payment window was closed before confirmation. You can retry payment or cancel your reservation.",
                );
              }
            })();
          },
        },
        handler: (response: RazorpaySuccessResponse) => {
          verifyingRef.current = true;
          setSubmitting(false);
          setVerifying(true);
          setError(null);
          void (async () => {
            try {
              const verifiedOrder = await cartService.verifyRazorpayPayment({
                order_id: checkoutOrder.order.id,
                razorpay_order_id: response.razorpay_order_id,
                razorpay_payment_id: response.razorpay_payment_id,
                razorpay_signature: response.razorpay_signature,
              });
              setActiveOrder(verifiedOrder);
              if (isVerifiedCompletedOrder(verifiedOrder)) {
                await refreshCart();
                router.replace(`/checkout/success?order_id=${verifiedOrder.id}`);
              } else {
                setStatusNotice(
                  "Payment authorization recorded. Coupon codes unlock once final capture confirmation arrives.",
                );
              }
            } catch (verifyErr: unknown) {
              const parsed = extractApiError(verifyErr, "Payment verification failed.");
              setError(parsed.message);
              try {
                const latest = await cartService.getOrder(checkoutOrder.order.id);
                setActiveOrder(latest);
                if (isVerifiedCompletedOrder(latest)) {
                  await refreshCart();
                  router.replace(`/checkout/success?order_id=${latest.id}`);
                }
              } catch {
                // Keep previous order view
              }
            } finally {
              verifyingRef.current = false;
              inFlightRef.current = false;
              setVerifying(false);
            }
          })();
        },
      });

      rzp.on("payment.failed", (failedEvent: RazorpayFailedEvent) => {
        if (verifyingRef.current) return;
        const errPayload = failedEvent?.error;
        void (async () => {
          try {
            const updated = await cartService.recordRazorpayFailure({
              order_id: checkoutOrder.order.id,
              razorpay_order_id:
                errPayload?.metadata?.order_id || checkoutOrder.razorpay_order_id,
              razorpay_payment_id: errPayload?.metadata?.payment_id || null,
              error_code: errPayload?.code || "PAYMENT_FAILED",
              error_description:
                errPayload?.description || "Payment declined by your payment method.",
              cancelled_by_user: false,
            });
            setActiveOrder(updated);
          } catch {
            // Preserve user-visible failure notice
          } finally {
            inFlightRef.current = false;
            setSubmitting(false);
            setError(
              errPayload?.description ||
                "Payment was not completed. Your inventory stays reserved briefly so you can retry.",
            );
          }
        })();
      });

      rzp.open();
    } catch (err: unknown) {
      inFlightRef.current = false;
      setSubmitting(false);
      const parsed = extractApiError(
        err,
        err instanceof Error ? err.message : "Could not initiate Razorpay checkout.",
      );
      setError(parsed.message);
    }
  };

  if (authLoading || isLoggingOut || !isAuthenticated) {
    return (
      <MarketplaceShell hideSidebar>
        <div className="bg-white rounded-3xl border border-[#f1e5d8] p-10 text-center text-sm text-[#7c6c62]">
          {isLoggingOut ? "Signing out securely..." : "Verifying authentication for checkout..."}
        </div>
      </MarketplaceShell>
    );
  }

  const isCompletedOrder = activeOrder ? isVerifiedCompletedOrder(activeOrder) : false;
  const isRetryableOrder =
    activeOrder &&
    (activeOrder.order_status === "PENDING_PAYMENT" ||
      activeOrder.order_status === "PAYMENT_FAILED");
  const isCancelledOrder = activeOrder && activeOrder.order_status === "CANCELLED";

  const activeAmountDisplay = activeOrder
    ? formatMoney(activeOrder.total_amount, activeOrder.currency)
    : cart
      ? formatMoney(cart.subtotal_amount, cart.currency)
      : "₹0";

  return (
    <MarketplaceShell hideSidebar>
      <div className="max-w-4xl mx-auto space-y-5">
        <div className="bg-white rounded-2xl border border-[#f1e5d8] p-6 shadow-2xs flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold text-[#32190f]">Secure Checkout</h1>
            <p className="text-sm text-[#7c6c62] mt-1">
              Validates inventory atomically and completes payment via Razorpay Checkout.
            </p>
          </div>
          <Link href="/cart" className="text-xs font-bold text-[#e77a00] hover:underline">
            Back to Cart
          </Link>
        </div>

        {statusNotice && (
          <p
            role="status"
            aria-live="polite"
            className="rounded-2xl bg-emerald-50 border border-emerald-200 p-4 text-xs sm:text-sm font-semibold text-emerald-800"
          >
            {statusNotice}
          </p>
        )}

        {error && (
          <div
            role="alert"
            aria-live="assertive"
            className="rounded-2xl bg-[#fff1f0] border border-[#ffccc7] p-4 text-xs sm:text-sm font-semibold text-[#cf1322]"
          >
            {error}
          </div>
        )}

        {verifying && (
          <div
            role="status"
            aria-live="polite"
            className="bg-white rounded-2xl border border-[#fed7aa] p-6 text-center space-y-2"
          >
            <p className="text-base font-extrabold text-[#32190f]">
              Verifying payment with Razorpay...
            </p>
            <p className="text-xs text-[#7c6c62]">
              Please keep this tab open while signature verification and coupon unlock complete.
            </p>
          </div>
        )}

        {isCompletedOrder && activeOrder ? (
          <PaymentSuccessCelebration order={activeOrder} onOrderUpdated={setActiveOrder} />
        ) : isCancelledOrder && activeOrder ? (
          <div className="bg-white rounded-3xl border border-[#f1e5d8] p-8 text-center space-y-3">
            <h2 className="text-lg font-extrabold text-[#32190f]">
              Order {activeOrder.order_number} Cancelled
            </h2>
            <p className="text-sm text-[#7c6c62]">
              This reservation was cancelled and its coupon inventory has been released.
            </p>
            <div className="flex justify-center gap-3 pt-2">
              <Button href="/offers" variant="primary" size="md">
                Explore Offers
              </Button>
              <Button href="/dashboard/orders" variant="secondary" size="md">
                My Orders
              </Button>
            </div>
          </div>
        ) : configLoading || orderLoading || (!activeOrder && cartLoading) ? (
          <div className="h-48 rounded-2xl bg-[#f6ebe0] animate-pulse" />
        ) : !activeOrder && (!cart || cart.items.length === 0) ? (
          <div className="bg-white rounded-3xl border border-[#f1e5d8] p-10 text-center space-y-3">
            <h2 className="text-lg font-extrabold text-[#32190f]">Your cart has no items</h2>
            <p className="text-sm text-[#7c6c62]">
              Add coupon listings to your cart before starting checkout.
            </p>
            <Button href="/offers" variant="primary" size="md">
              Explore Offers
            </Button>
          </div>
        ) : (
          <form
            onSubmit={handlePay}
            method="POST"
            aria-label="Razorpay Checkout Form"
            className="grid grid-cols-1 md:grid-cols-12 gap-5 items-start"
          >
            <div className="md:col-span-7 bg-white rounded-2xl border border-[#f1e5d8] p-5 sm:p-6 space-y-4">
              <div className="flex items-center justify-between gap-2">
                <h2 className="text-base font-extrabold text-[#32190f]">
                  {activeOrder ? `Order ${activeOrder.order_number}` : "Order Items"}
                </h2>
                {isRetryableOrder && activeOrder && (
                  <span className="px-2.5 py-0.5 rounded-full bg-[#fff7ed] border border-[#fed7aa] text-[11px] font-bold text-[#c26300]">
                    {activeOrder.order_status}
                  </span>
                )}
              </div>

              {mergeWarnings.length > 0 && !activeOrder && (
                <div className="rounded-xl bg-[#fff7ed] border border-[#fed7aa] p-3 text-xs text-[#7c6c62] space-y-1">
                  <p className="font-bold text-[#32190f]">Cart Merge Notice</p>
                  {mergeWarnings.map((w, idx) => (
                    <p key={idx}>• {w}</p>
                  ))}
                </div>
              )}

              <ul className="divide-y divide-[#f8efe5] text-sm">
                {activeOrder
                  ? activeOrder.items.map((item) => (
                      <li key={item.id} className="py-3 flex justify-between gap-3">
                        <div>
                          <p className="font-bold text-[#32190f]">
                            {item.brand_name_snapshot} — {item.listing_title_snapshot}
                          </p>
                          <p className="text-xs text-[#7c6c62]">
                            Qty {item.quantity} × {formatMoney(item.unit_price, activeOrder.currency)}
                          </p>
                        </div>
                        <span className="font-extrabold text-[#32190f]">
                          {formatMoney(item.line_total, activeOrder.currency)}
                        </span>
                      </li>
                    ))
                  : cart?.items.map((item) => (
                      <li key={item.id} className="py-3 flex justify-between gap-3">
                        <div>
                          <p className="font-bold text-[#32190f]">
                            {item.brand.name} — {item.title}
                          </p>
                          <p className="text-xs text-[#7c6c62]">
                            Qty {item.quantity} × {formatMoney(item.unit_price, item.currency)}
                          </p>
                        </div>
                        <span className="font-extrabold text-[#32190f]">
                          {formatMoney(item.line_total, item.currency)}
                        </span>
                      </li>
                    ))}
              </ul>

              {!activeOrder && (
                <div>
                  <label
                    htmlFor="checkout-notes"
                    className="block text-xs font-bold text-[#32190f] mb-1.5"
                  >
                    Order Notes (Optional)
                  </label>
                  <textarea
                    id="checkout-notes"
                    name="notes"
                    rows={2}
                    maxLength={500}
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="Optional note for your order..."
                    className="w-full rounded-xl border border-[#f1e5d8] bg-[#fffcf8] px-3 py-2 text-sm outline-none focus:border-[#e77a00] focus-visible:outline-2 focus-visible:outline-[#e77a00]"
                  />
                </div>
              )}
            </div>

            <div className="md:col-span-5 bg-white rounded-2xl border border-[#f1e5d8] p-5 sm:p-6 space-y-4">
              <h2 className="text-base font-extrabold text-[#32190f]">Payment Summary</h2>

              {!paymentConfig?.configured ? (
                <div className="rounded-2xl bg-[#fff7ed] border border-[#fed7aa] p-3.5 text-xs text-[#7c6c62] leading-relaxed">
                  <strong className="text-[#32190f]">Razorpay Unavailable:</strong> Online checkout
                  cannot start until valid Razorpay API credentials are configured on the server.
                </div>
              ) : (
                <div className="rounded-2xl bg-[#fffcf8] border border-[#f1e5d8] p-3.5 text-xs text-[#7c6c62] leading-relaxed">
                  <strong className="text-[#32190f]">Powered by Razorpay:</strong> Pay via UPI,
                  cards, netbanking, or wallets. Your coupon codes remain encrypted until payment
                  signature verification succeeds.
                </div>
              )}

              {activeOrder?.reservation_expires_at && isRetryableOrder && (
                <p className="text-[11.5px] text-[#7c6c62]">
                  Inventory hold active until{" "}
                  <strong className="text-[#32190f]">
                    {new Date(activeOrder.reservation_expires_at).toLocaleTimeString("en-IN", {
                      hour: "2-digit",
                      minute: "2-digit",
                    })}
                  </strong>
                  .
                </p>
              )}

              <div className="flex justify-between text-base font-extrabold pt-2 border-t border-[#f1e5d8]">
                <span>Payable Total</span>
                <span className="text-[#e77a00]">{activeAmountDisplay}</span>
              </div>

              <Button
                type="submit"
                variant="primary"
                size="lg"
                fullWidth
                disabled={submitting || verifying || !paymentConfig?.configured}
              >
                {submitting
                  ? "Opening Razorpay..."
                  : verifying
                    ? "Verifying Payment..."
                    : isRetryableOrder
                      ? `Retry Payment • ${activeAmountDisplay}`
                      : `Pay ${activeAmountDisplay} with Razorpay`}
              </Button>

              {isRetryableOrder && (
                <button
                  type="button"
                  disabled={cancelling || submitting || verifying}
                  onClick={handleCancelReservation}
                  className="w-full py-2.5 rounded-full border border-red-200 text-xs font-bold text-red-600 hover:bg-red-50 disabled:opacity-50"
                >
                  {cancelling ? "Cancelling..." : "Cancel Reservation & Release Stock"}
                </button>
              )}
            </div>
          </form>
        )}
      </div>
    </MarketplaceShell>
  );
}

export default function CheckoutPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#fffcf8] p-8 text-sm">Loading checkout...</div>}>
      <CheckoutInner />
    </Suspense>
  );
}
