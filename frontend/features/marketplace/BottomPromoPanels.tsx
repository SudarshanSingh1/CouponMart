"use client";

import React, { useEffect, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { Banner } from "./marketplaceService";

interface BottomPromoPanelsProps {
  newArrivals: Banner | null;
  dealOfDay: Banner | null;
  recentTrends: Banner | null;
}

function getCountdownParts(targetIso: string | null | undefined, nowMs: number) {
  if (!targetIso || nowMs <= 0) return null;
  const endMs = Date.parse(targetIso);
  if (!Number.isFinite(endMs)) return null;
  const diffSec = Math.max(0, Math.floor((endMs - nowMs) / 1000));
  if (diffSec <= 0) return null;
  const days = Math.floor(diffSec / 86400);
  const hours = Math.floor((diffSec % 86400) / 3600);
  const minutes = Math.floor((diffSec % 3600) / 60);
  const seconds = diffSec % 60;
  return { days, hours, minutes, seconds };
}

function DealCountdownOrCta({
  endsAt,
  href,
  cta,
  isCountdown,
}: {
  endsAt: string | null | undefined;
  href: string;
  cta: string;
  isCountdown: boolean;
}) {
  const [nowMs, setNowMs] = useState(0);

  useEffect(() => {
    if (!isCountdown || !endsAt) return;
    const endMs = Date.parse(endsAt);
    if (!Number.isFinite(endMs) || endMs <= Date.now()) return;

    const initTimer = window.setTimeout(() => {
      setNowMs(Date.now());
    }, 0);
    const timer = window.setInterval(() => {
      const current = Date.now();
      setNowMs(current);
      if (current >= endMs) {
        window.clearInterval(timer);
      }
    }, 1000);
    return () => {
      window.clearTimeout(initTimer);
      window.clearInterval(timer);
    };
  }, [endsAt, isCountdown]);

  const countdown = isCountdown ? getCountdownParts(endsAt, nowMs) : null;

  if (countdown) {
    return (
      <Link href={href} className="mt-1 flex items-center gap-1.5">
        {[
          { val: countdown.days, unit: "Days" },
          { val: countdown.hours, unit: "Hrs" },
          { val: countdown.minutes, unit: "Min" },
          { val: countdown.seconds, unit: "Sec" },
        ].map((slot) => (
          <div
            key={slot.unit}
            className="min-w-[42px] px-2 py-1 rounded-lg bg-[#064e3b]/80 border border-white/15 text-center"
          >
            <div className="text-[13px] font-extrabold leading-none">
              {String(slot.val).padStart(2, "0")}
            </div>
            <div className="text-[9px] text-white/75 mt-0.5 uppercase">{slot.unit}</div>
          </div>
        ))}
      </Link>
    );
  }

  return (
    <Link
      href={href}
      className="mt-1 inline-flex items-center gap-1.5 px-4 py-1.5 rounded-full bg-white hover:bg-[#fff7ed] text-[#32190f] text-[12.5px] font-bold shadow-2xs transition-colors"
    >
      <span>{cta}</span>
      <span aria-hidden="true">→</span>
    </Link>
  );
}

export function BottomPromoPanels({
  newArrivals,
  dealOfDay,
  recentTrends,
}: BottomPromoPanelsProps) {
  const panels = [
    {
      banner: newArrivals,
      fallbackHref: "/offers?filter=new_arrivals",
      fallbackTitle: "New Arrivals",
      fallbackSubtitle: "Latest Vouchers & Fresh Deals Just Added",
      fallbackCta: "Explore Now",
      fallbackImg: "/couponmart-beauty.png",
      bg: "bg-gradient-to-br from-[#6d28d9] to-[#7c3aed]",
      isCountdown: false,
    },
    {
      banner: dealOfDay,
      fallbackHref: "/offers?filter=deal_of_the_day",
      fallbackTitle: "Deal of the Day",
      fallbackSubtitle: "Limited-Time Highlighted Savings",
      fallbackCta: "View Deals",
      fallbackImg: "/couponmart-home-living.png",
      bg: "bg-gradient-to-br from-[#047857] to-[#059669]",
      isCountdown: true,
    },
    {
      banner: recentTrends,
      fallbackHref: "/offers?filter=recent",
      fallbackTitle: "Recent Trends",
      fallbackSubtitle: "Most Explored Offers Across CouponMart",
      fallbackCta: "Explore Trends",
      fallbackImg: "/couponmart-travel.png",
      bg: "bg-gradient-to-br from-[#1d4ed8] to-[#2563eb]",
      isCountdown: false,
    },
  ];

  return (
    <section aria-label="Featured marketplace highlights" className="grid grid-cols-1 md:grid-cols-3 gap-4">
      {panels.map((p) => {
        const b = p.banner;
        const href = b?.target_url || p.fallbackHref;
        const title = b?.title || p.fallbackTitle;
        const subtitle = b?.subtitle || p.fallbackSubtitle;
        const cta = b?.cta_label || p.fallbackCta;
        const img = b?.image_url || p.fallbackImg;

        return (
          <div
            key={p.fallbackTitle}
            className={`relative rounded-[20px] overflow-hidden ${p.bg} text-white p-5 sm:p-6 flex items-center justify-between gap-3 min-h-[156px] shadow-sm`}
          >
            <div className="relative z-10 flex flex-col items-start gap-2 max-w-[66%]">
              {b?.badge_text && (
                <span className="px-2 py-0.5 rounded-full bg-white/20 text-[10px] font-bold uppercase tracking-wide">
                  {b.badge_text}
                </span>
              )}
              <h3 className="text-[20px] font-extrabold leading-tight">{title}</h3>
              <p className="text-[12.5px] text-white/90 leading-snug line-clamp-2">{subtitle}</p>

              <DealCountdownOrCta
                endsAt={b?.ends_at}
                href={href}
                cta={cta}
                isCountdown={p.isCountdown}
              />
            </div>

            <div className="relative w-24 h-24 shrink-0">
              <Image
                src={img}
                alt={b?.alt_text || title}
                fill
                quality={75}
                sizes="96px"
                className="object-contain"
              />
            </div>
          </div>
        );
      })}
    </section>
  );
}
