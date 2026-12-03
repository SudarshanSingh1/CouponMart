"use client";

import React, { useEffect, useState, useSyncExternalStore } from "react";
import { Button } from "@/components/ui/Button";
import { formatMoney } from "@/features/marketplace/marketplaceService";
import { cartService, OrderResponse } from "./cartService";

interface ConfettiSpec {
  id: string;
  kind: "rect" | "pill" | "ribbon" | "dot";
  color: string;
  left: string;
  top: string;
  tx: string;
  ty: string;
  rot: string;
  dur: string;
  delay: string;
  sizeClass: string;
}

interface SparkleSpec {
  id: string;
  left: string;
  top: string;
  color: string;
  dur: string;
  delay: string;
  size: number;
}

const CONFETTI_PARTICLES: ConfettiSpec[] = [
  { id: "c1", kind: "rect", color: "#e77a00", left: "46%", top: "42%", tx: "-148px", ty: "-96px", rot: "-160deg", dur: "2350ms", delay: "40ms", sizeClass: "w-3 h-2" },
  { id: "c2", kind: "pill", color: "#10b981", left: "48%", top: "40%", tx: "-108px", ty: "-122px", rot: "210deg", dur: "2500ms", delay: "70ms", sizeClass: "w-3.5 h-1.5" },
  { id: "c3", kind: "ribbon", color: "#ff8a00", left: "49%", top: "41%", tx: "-64px", ty: "-135px", rot: "-240deg", dur: "2600ms", delay: "90ms", sizeClass: "w-4 h-3" },
  { id: "c4", kind: "dot", color: "#fbbf24", left: "50%", top: "39%", tx: "-18px", ty: "-142px", rot: "145deg", dur: "2250ms", delay: "50ms", sizeClass: "w-2.5 h-2.5" },
  { id: "c5", kind: "rect", color: "#38bdf8", left: "51%", top: "40%", tx: "32px", ty: "-138px", rot: "260deg", dur: "2450ms", delay: "60ms", sizeClass: "w-3 h-2" },
  { id: "c6", kind: "ribbon", color: "#f43f5e", left: "52%", top: "41%", tx: "86px", ty: "-126px", rot: "-190deg", dur: "2650ms", delay: "100ms", sizeClass: "w-4 h-3" },
  { id: "c7", kind: "pill", color: "#e77a00", left: "53%", top: "42%", tx: "136px", ty: "-102px", rot: "225deg", dur: "2400ms", delay: "80ms", sizeClass: "w-3.5 h-1.5" },
  { id: "c8", kind: "dot", color: "#10b981", left: "54%", top: "43%", tx: "176px", ty: "-72px", rot: "180deg", dur: "2300ms", delay: "110ms", sizeClass: "w-2.5 h-2.5" },
  { id: "c9", kind: "rect", color: "#fbbf24", left: "47%", top: "44%", tx: "-182px", ty: "-44px", rot: "290deg", dur: "2550ms", delay: "120ms", sizeClass: "w-2.5 h-2" },
  { id: "c10", kind: "ribbon", color: "#10b981", left: "48%", top: "42%", tx: "-126px", ty: "-68px", rot: "-140deg", dur: "2700ms", delay: "140ms", sizeClass: "w-4 h-3" },
  { id: "c11", kind: "pill", color: "#f43f5e", left: "50%", top: "41%", tx: "-44px", ty: "-98px", rot: "195deg", dur: "2350ms", delay: "130ms", sizeClass: "w-3 h-1.5" },
  { id: "c12", kind: "dot", color: "#ff8a00", left: "51%", top: "41%", tx: "12px", ty: "-106px", rot: "-125deg", dur: "2200ms", delay: "100ms", sizeClass: "w-2 h-2" },
  { id: "c13", kind: "rect", color: "#8b5cf6", left: "52%", top: "42%", tx: "68px", ty: "-88px", rot: "240deg", dur: "2500ms", delay: "130ms", sizeClass: "w-3 h-2" },
  { id: "c14", kind: "ribbon", color: "#fbbf24", left: "53%", top: "43%", tx: "118px", ty: "-64px", rot: "170deg", dur: "2680ms", delay: "150ms", sizeClass: "w-4 h-3" },
  { id: "c15", kind: "pill", color: "#38bdf8", left: "54%", top: "44%", tx: "162px", ty: "-28px", rot: "-220deg", dur: "2450ms", delay: "160ms", sizeClass: "w-3.5 h-1.5" },
  { id: "c16", kind: "dot", color: "#e77a00", left: "46%", top: "45%", tx: "-158px", ty: "-12px", rot: "160deg", dur: "2250ms", delay: "150ms", sizeClass: "w-2.5 h-2.5" },
  { id: "c17", kind: "rect", color: "#fbbf24", left: "49%", top: "43%", tx: "-78px", ty: "-48px", rot: "-260deg", dur: "2420ms", delay: "180ms", sizeClass: "w-2.5 h-2" },
  { id: "c18", kind: "pill", color: "#10b981", left: "52%", top: "43%", tx: "74px", ty: "-44px", rot: "205deg", dur: "2380ms", delay: "170ms", sizeClass: "w-3 h-1.5" },
  { id: "c19", kind: "rect", color: "#ff8a00", left: "50%", top: "39%", tx: "-10px", ty: "-114px", rot: "310deg", dur: "2600ms", delay: "200ms", sizeClass: "w-2.5 h-2" },
  { id: "c20", kind: "ribbon", color: "#38bdf8", left: "51%", top: "40%", tx: "48px", ty: "-116px", rot: "-275deg", dur: "2720ms", delay: "190ms", sizeClass: "w-4 h-3" },
  { id: "c21", kind: "dot", color: "#f43f5e", left: "47%", top: "41%", tx: "-96px", ty: "-108px", rot: "120deg", dur: "2350ms", delay: "220ms", sizeClass: "w-2 h-2" },
  { id: "c22", kind: "rect", color: "#10b981", left: "53%", top: "42%", tx: "110px", ty: "-110px", rot: "-185deg", dur: "2500ms", delay: "210ms", sizeClass: "w-3 h-2" },
];

const SPARKLE_SPECS: SparkleSpec[] = [
  { id: "s1", left: "34%", top: "20%", color: "#ff8a00", dur: "1650ms", delay: "90ms", size: 16 },
  { id: "s2", left: "64%", top: "18%", color: "#10b981", dur: "1750ms", delay: "140ms", size: 18 },
  { id: "s3", left: "26%", top: "44%", color: "#fbbf24", dur: "1900ms", delay: "220ms", size: 14 },
  { id: "s4", left: "73%", top: "42%", color: "#e77a00", dur: "1850ms", delay: "180ms", size: 15 },
  { id: "s5", left: "50%", top: "10%", color: "#fbbf24", dur: "2000ms", delay: "260ms", size: 17 },
];

// Coalesces React Strict Mode double-effect for the current arrival only;
// Neon PostgreSQL remains the sole authoritative record for refresh/revisit playback.
const inTabCelebrationAcked = new Set<number>();

function subscribeReducedMotion(callback: () => void): () => void {
  if (typeof window === "undefined" || typeof window.matchMedia !== "function") {
    return () => {};
  }
  const mql = window.matchMedia("(prefers-reduced-motion: reduce)");
  mql.addEventListener("change", callback);
  return () => mql.removeEventListener("change", callback);
}

function getReducedMotionSnapshot(): boolean {
  if (typeof window === "undefined" || typeof window.matchMedia !== "function") {
    return false;
  }
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

export function isVerifiedCompletedOrder(order: OrderResponse): boolean {
  if (order.order_status !== "COMPLETED") {
    return false;
  }
  return order.payment_records.some(
    (rec) => rec.payment_status === "CAPTURED" && Boolean(rec.verified_at),
  );
}

function PartyPopper3DIcon() {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 96 96"
      className="w-16 h-16 sm:w-20 sm:h-20 drop-shadow-md"
      fill="none"
    >
      <defs>
        <linearGradient id="cmPopperCone" x1="16" y1="80" x2="68" y2="28" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#c2410c" />
          <stop offset="48%" stopColor="#e77a00" />
          <stop offset="85%" stopColor="#ff9b21" />
          <stop offset="100%" stopColor="#fed7aa" />
        </linearGradient>
        <linearGradient id="cmPopperStripe" x1="24" y1="68" x2="62" y2="30" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#fbbf24" />
          <stop offset="100%" stopColor="#fff7ed" />
        </linearGradient>
        <linearGradient id="cmPopperRim" x1="34" y1="24" x2="72" y2="62" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#fde68a" />
          <stop offset="50%" stopColor="#f59e0b" />
          <stop offset="100%" stopColor="#b45309" />
        </linearGradient>
      </defs>

      {/* Main 3D Cone Body */}
      <path
        d="M16 79C14.8 80.2 13 78.6 13.8 76.9L37.4 26.8L69.2 58.6L19.1 82.2C17.8 82.8 16.7 80.5 16 79Z"
        fill="url(#cmPopperCone)"
      />
      {/* Diagonal celebratory ribbons */}
      <path d="M29 45L51 67L43 71L25 53Z" fill="url(#cmPopperStripe)" opacity="0.92" />
      <path d="M21 62L36 77L28 80L18 70Z" fill="url(#cmPopperStripe)" opacity="0.85" />
      {/* Specular glossy edge highlight */}
      <path d="M38 29L20 71L25 69L42 33Z" fill="#ffffff" opacity="0.32" />

      {/* 3D Collar Opening */}
      <ellipse
        cx="53.3"
        cy="42.7"
        rx="7.5"
        ry="22.5"
        transform="rotate(-45 53.3 42.7)"
        fill="#7c2d12"
        stroke="url(#cmPopperRim)"
        strokeWidth="3.2"
      />

      {/* Bursting Streamers & Sparks */}
      <path
        d="M57 31C62 22 69 19 77 18"
        stroke="#ff8a00"
        strokeWidth="3.2"
        strokeLinecap="round"
      />
      <path
        d="M62 39C70 35 77 35 84 39"
        stroke="#10b981"
        strokeWidth="3.2"
        strokeLinecap="round"
      />
      <path
        d="M51 24C52 16 55 11 60 7"
        stroke="#fbbf24"
        strokeWidth="3"
        strokeLinecap="round"
      />
      <circle cx="81" cy="24" r="3" fill="#f43f5e" />
      <circle cx="69" cy="12" r="2.6" fill="#38bdf8" />
      <circle cx="84" cy="48" r="2.6" fill="#fbbf24" />
    </svg>
  );
}

interface PaymentSuccessCelebrationProps {
  order: OrderResponse;
  onOrderUpdated?: (nextOrder: OrderResponse) => void;
}

export function PaymentSuccessCelebration({
  order,
  onOrderUpdated,
}: PaymentSuccessCelebrationProps) {
  const prefersReducedMotion = useSyncExternalStore(
    subscribeReducedMotion,
    getReducedMotionSnapshot,
    () => false,
  );
  const [endedOrderId, setEndedOrderId] = useState<number | null>(null);

  const isVerifiedPaid = isVerifiedCompletedOrder(order);
  const shouldPlayCelebration =
    isVerifiedPaid &&
    order.celebration_eligible &&
    endedOrderId !== order.id &&
    !prefersReducedMotion;

  useEffect(() => {
    if (!isVerifiedPaid || !order.celebration_eligible) {
      return;
    }

    let cancelled = false;
    if (!inTabCelebrationAcked.has(order.id)) {
      inTabCelebrationAcked.add(order.id);
      void cartService.acknowledgeCelebration(order.id, "started").catch(() => {
        // Keep UI responsive; server eligibility remains protected
      });
    }

    const durationMs = prefersReducedMotion ? 50 : 3200;
    const finishTimer = window.setTimeout(() => {
      if (cancelled) return;
      setEndedOrderId(order.id);
      void cartService
        .acknowledgeCelebration(order.id, "completed")
        .then((updated) => {
          if (!cancelled) {
            onOrderUpdated?.(updated);
          }
        })
        .catch(() => {
          // Non-fatal; seen timestamp was already recorded
        });
    }, durationMs);

    return () => {
      cancelled = true;
      window.clearTimeout(finishTimer);
    };
  }, [isVerifiedPaid, order.celebration_eligible, order.id, onOrderUpdated, prefersReducedMotion]);

  if (!isVerifiedPaid) {
    return null;
  }

  const capturedPayment =
    order.payment_records.find(
      (rec) => rec.payment_status === "CAPTURED" && Boolean(rec.verified_at),
    ) || order.payment_records[0];

  const totalUnits = order.items.reduce((sum, item) => sum + item.quantity, 0);

  return (
    <section
      aria-label="Payment confirmation and unlocked coupons"
      data-celebration-active={shouldPlayCelebration ? "true" : "false"}
      className="relative overflow-hidden rounded-[28px] border border-[#fed7aa] bg-gradient-to-b from-[#fff7ed] via-[#fffcf8] to-white p-5 sm:p-8 lg:p-10 shadow-sm"
    >
      {/* Decorative celebration particle layer — zero layout shift, GPU-only */}
      {shouldPlayCelebration && (
        <div
          aria-hidden="true"
          data-testid="celebration-confetti-layer"
          className="pointer-events-none absolute inset-0 overflow-hidden select-none z-10"
        >
          {CONFETTI_PARTICLES.map((p) => {
            const style = {
              left: p.left,
              top: p.top,
              "--tx": p.tx,
              "--ty": p.ty,
              "--rot": p.rot,
              "--dur": p.dur,
              "--delay": p.delay,
            } as React.CSSProperties;

            if (p.kind === "ribbon") {
              return (
                <svg
                  key={p.id}
                  viewBox="0 0 18 14"
                  style={style}
                  className={`cm-confetti-piece absolute ${p.sizeClass}`}
                  fill="none"
                >
                  <path
                    d="M2 11C5 4 11 10 16 2"
                    stroke={p.color}
                    strokeWidth="2.8"
                    strokeLinecap="round"
                  />
                </svg>
              );
            }

            return (
              <span
                key={p.id}
                style={{ ...style, backgroundColor: p.color }}
                className={`cm-confetti-piece absolute ${p.sizeClass} ${
                  p.kind === "dot" || p.kind === "pill" ? "rounded-full" : "rounded-[2px]"
                }`}
              />
            );
          })}

          {SPARKLE_SPECS.map((s) => {
            const style = {
              left: s.left,
              top: s.top,
              "--dur": s.dur,
              "--delay": s.delay,
            } as React.CSSProperties;
            return (
              <svg
                key={s.id}
                viewBox="0 0 24 24"
                width={s.size}
                height={s.size}
                style={style}
                className="cm-sparkle-piece absolute"
                fill={s.color}
              >
                <path d="M12 1L14.6 9.4L23 12L14.6 14.6L12 23L9.4 14.6L1 12L9.4 9.4L12 1Z" />
              </svg>
            );
          })}
        </div>
      )}

      {/* Hero celebration header */}
      <div className="relative z-20 flex flex-col items-center text-center max-w-2xl mx-auto">
        <div className="relative flex items-center justify-center gap-3 sm:gap-4 mb-4">
          <div
            aria-hidden="true"
            className={`absolute -inset-6 rounded-full bg-radial from-[#ffedd5] via-[#fff7ed]/60 to-transparent blur-md ${
              shouldPlayCelebration ? "cm-celebration-glow" : "opacity-60"
            }`}
          />

          <div
            className={`relative z-10 shrink-0 ${
              shouldPlayCelebration ? "cm-popper-entrance" : ""
            }`}
          >
            <PartyPopper3DIcon />
          </div>

          <div
            className={`relative z-10 w-14 h-14 sm:w-16 sm:h-16 rounded-full bg-gradient-to-br from-[#10b981] to-[#059669] shadow-lg shadow-emerald-600/25 ring-4 ring-white flex items-center justify-center ${
              shouldPlayCelebration ? "cm-check-badge" : ""
            }`}
          >
            <svg
              aria-hidden="true"
              viewBox="0 0 36 36"
              className="w-8 h-8 sm:w-9 sm:h-9 text-white"
              fill="none"
            >
              <path
                d="M9 18.5L15.2 24.7L27.5 11.8"
                stroke="currentColor"
                strokeWidth="3.6"
                strokeLinecap="round"
                strokeLinejoin="round"
                className={shouldPlayCelebration ? "cm-check-stroke" : ""}
              />
            </svg>
          </div>
        </div>

        <span className="inline-flex items-center gap-1.5 px-3.5 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-[11px] sm:text-xs font-extrabold tracking-wide uppercase text-emerald-700 mb-3">
          <span className="w-2 h-2 rounded-full bg-emerald-500" aria-hidden="true" />
          Verified Captured Payment • Coupons Unlocked
        </span>

        <h1 className="text-2xl sm:text-4xl font-extrabold text-[#32190f] tracking-tight">
          Payment Successful!
        </h1>

        <p className="text-sm sm:text-base text-[#7c6c62] mt-2 leading-relaxed max-w-xl">
          Your payment has been verified and captured on the server. All purchased coupon codes for{" "}
          <span className="font-bold text-[#32190f]">Order {order.order_number}</span> are now
          unlocked and ready in your account.
        </p>

        {/* Primary Action Buttons — immediately interactive regardless of animation state */}
        <div className="mt-6 flex flex-col sm:flex-row items-stretch sm:items-center justify-center gap-3 w-full sm:w-auto">
          <Button
            href={`/dashboard/coupons?order_id=${order.id}`}
            variant="primary"
            size="lg"
            className="min-w-[220px]"
          >
            View Unlocked Coupons
          </Button>
          <Button
            href="/dashboard/orders"
            variant="secondary"
            size="lg"
            className="min-w-[180px]"
          >
            View My Orders
          </Button>
        </div>
      </div>

      {/* Authoritative Order & Payment Breakdown */}
      <div className="relative z-20 mt-8 max-w-3xl mx-auto rounded-2xl border border-[#f1e5d8] bg-white p-5 sm:p-6 shadow-2xs space-y-5">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pb-4 border-b border-[#f8efe5] text-xs">
          <div className="rounded-xl bg-[#fffcf8] border border-[#f1e5d8] p-3">
            <p className="text-[11px] font-bold uppercase tracking-wider text-[#88796f]">
              Order Number
            </p>
            <p className="mt-1 font-mono text-xs sm:text-sm font-extrabold text-[#32190f] break-all select-all">
              {order.order_number}
            </p>
          </div>
          <div className="rounded-xl bg-[#fffcf8] border border-[#f1e5d8] p-3">
            <p className="text-[11px] font-bold uppercase tracking-wider text-[#88796f]">
              Total Paid ({order.currency})
            </p>
            <p className="mt-1 text-sm sm:text-base font-extrabold text-[#e77a00]">
              {formatMoney(order.total_amount, order.currency)}
            </p>
          </div>
          <div className="rounded-xl bg-[#fffcf8] border border-[#f1e5d8] p-3">
            <p className="text-[11px] font-bold uppercase tracking-wider text-[#88796f]">
              Order Status
            </p>
            <p className="mt-1 text-xs sm:text-sm font-extrabold text-emerald-700">
              {order.order_status} • {capturedPayment?.payment_status || "CAPTURED"}
            </p>
          </div>
          <div className="rounded-xl bg-[#fffcf8] border border-[#f1e5d8] p-3">
            <p className="text-[11px] font-bold uppercase tracking-wider text-[#88796f]">
              Coupons Unlocked
            </p>
            <p className="mt-1 text-xs sm:text-sm font-extrabold text-[#32190f]">
              {totalUnits} Voucher{totalUnits === 1 ? "" : "s"} Ready
            </p>
          </div>
        </div>

        <div>
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <h2 className="text-sm font-extrabold text-[#32190f]">Purchased Items</h2>
            {capturedPayment?.provider_payment_id && (
              <span className="text-[11px] text-[#7c6c62] font-mono">
                Payment Ref: {capturedPayment.provider_payment_id}
              </span>
            )}
          </div>

          <ul className="divide-y divide-[#f8efe5] text-sm">
            {order.items.map((item) => (
              <li key={item.id} className="py-3 flex items-center justify-between gap-4">
                <div className="min-w-0">
                  <p className="font-bold text-[#32190f] truncate">
                    {item.brand_name_snapshot} — {item.listing_title_snapshot}
                  </p>
                  <p className="text-xs text-[#7c6c62]">
                    Qty {item.quantity} × {formatMoney(item.unit_price, order.currency)}
                  </p>
                </div>
                <span className="font-extrabold text-[#32190f] shrink-0">
                  {formatMoney(item.line_total, order.currency)}
                </span>
              </li>
            ))}
          </ul>

          <div className="mt-3 pt-3 border-t border-[#f1e5d8] flex items-center justify-between text-sm sm:text-base font-extrabold text-[#32190f]">
            <span>Total Paid ({order.currency})</span>
            <span className="text-[#e77a00]">
              {formatMoney(order.total_amount, order.currency)}
            </span>
          </div>
        </div>
      </div>
    </section>
  );
}
