"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { Banner } from "./marketplaceService";

interface HeroBannerGridProps {
  heroBanners: Banner[];
  secondaryBanners: Banner[];
}

export function HeroBannerGrid({ heroBanners, secondaryBanners }: HeroBannerGridProps) {
  const trackRef = useRef<HTMLDivElement>(null);
  const [activeIndex, setActiveIndex] = useState(0);
  const [settledIndex, setSettledIndex] = useState(0);
  const [announcement, setAnnouncement] = useState("");
  const [isPaused, setIsPaused] = useState(false);

  const slideCount = heroBanners.length;
  const scrollTimerRef = useRef<number | null>(null);
  const hasInteractedRef = useRef(false);

  const scrollToSlide = useCallback(
    (index: number, fromUser = true) => {
      const track = trackRef.current;
      if (!track || slideCount === 0) return;
      const wrapped = ((index % slideCount) + slideCount) % slideCount;
      if (fromUser) {
        hasInteractedRef.current = true;
      }
      setActiveIndex(wrapped);
      const slideEl = track.children[wrapped] as HTMLElement | undefined;
      if (!slideEl) return;
      const targetLeft =
        slideEl.offsetLeft - (track.clientWidth - slideEl.clientWidth) / 2;
      const prefersReduced =
        typeof window !== "undefined" &&
        window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      track.scrollTo({
        left: targetLeft,
        behavior: prefersReduced ? "auto" : "smooth",
      });
    },
    [slideCount]
  );

  const computeNearestSlide = useCallback((): number => {
    const track = trackRef.current;
    if (!track || track.children.length === 0) return 0;
    const center = track.scrollLeft + track.clientWidth / 2;
    let bestIdx = 0;
    let bestDist = Infinity;
    Array.from(track.children).forEach((child, idx) => {
      const el = child as HTMLElement;
      const slideCenter = el.offsetLeft + el.clientWidth / 2;
      const dist = Math.abs(slideCenter - center);
      if (dist < bestDist) {
        bestDist = dist;
        bestIdx = idx;
      }
    });
    return bestIdx;
  }, []);

  useEffect(() => {
    const track = trackRef.current;
    if (!track || slideCount === 0) return;

    let rafId: number | null = null;

    const handleSettle = () => {
      const settled = computeNearestSlide();
      setActiveIndex(settled);
      setSettledIndex((prev) => {
        if (prev !== settled && hasInteractedRef.current) {
          setAnnouncement(`Slide ${settled + 1} of ${slideCount}`);
        }
        return settled;
      });
    };

    const handleScroll = () => {
      if (rafId === null) {
        rafId = window.requestAnimationFrame(() => {
          rafId = null;
          const nearest = computeNearestSlide();
          setActiveIndex((prev) => (prev === nearest ? prev : nearest));
        });
      }
      if (!("onscrollend" in document.documentElement)) {
        if (scrollTimerRef.current) globalThis.clearTimeout(scrollTimerRef.current);
        scrollTimerRef.current = globalThis.setTimeout(handleSettle, 150) as unknown as number;
      }
    };

    track.addEventListener("scroll", handleScroll, { passive: true });
    track.addEventListener("scrollend", handleSettle);
    return () => {
      track.removeEventListener("scroll", handleScroll);
      track.removeEventListener("scrollend", handleSettle);
      if (rafId !== null) window.cancelAnimationFrame(rafId);
      if (scrollTimerRef.current) window.clearTimeout(scrollTimerRef.current);
    };
  }, [computeNearestSlide, slideCount]);

  // Respect prefers-reduced-motion and pause on user hover/focus
  useEffect(() => {
    if (slideCount <= 1 || isPaused) return;
    if (
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      return;
    }
    const interval = window.setInterval(() => {
      scrollToSlide(settledIndex + 1, false);
    }, 6000);
    return () => window.clearInterval(interval);
  }, [slideCount, isPaused, settledIndex, scrollToSlide]);

  if (slideCount === 0 && secondaryBanners.length === 0) {
    return (
      <section className="rounded-3xl border border-[#f1e5d8] bg-white p-8 text-center shadow-2xs">
        <h2 className="text-lg font-bold text-[#32190f]">Promotional Campaigns Coming Soon</h2>
        <p className="text-sm text-[#7c6c62] mt-1">
          Browse verified categories, brands, and seller offers below.
        </p>
      </section>
    );
  }

  return (
    <div className="grid grid-cols-1 xl:grid-cols-12 gap-4 items-stretch">
      {/* Main Hero Carousel (~8 cols on desktop matching reference) */}
      <section
        aria-roledescription="carousel"
        aria-label="Featured marketplace promotions"
        onMouseEnter={() => setIsPaused(true)}
        onMouseLeave={() => setIsPaused(false)}
        onFocusCapture={() => setIsPaused(true)}
        onBlurCapture={() => setIsPaused(false)}
        className="xl:col-span-8 relative rounded-[20px] overflow-hidden border border-[#f1e5d8] bg-[#241006] shadow-sm min-h-[250px] sm:min-h-[290px]"
      >
        {/* Prev / Next Controls before track in DOM order */}
        {slideCount > 1 && (
          <div className="pointer-events-none absolute inset-x-2 sm:inset-x-3 top-1/2 -translate-y-1/2 z-20 flex items-center justify-between">
            <button
              type="button"
              onClick={() => scrollToSlide(activeIndex - 1)}
              aria-label="Previous slide"
              className="pointer-events-auto w-8 h-8 sm:w-9 sm:h-9 rounded-full bg-white/90 hover:bg-white text-[#32190f] shadow-md flex items-center justify-center transition-transform active:scale-95"
            >
              <svg aria-hidden="true" className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.4} d="M15 19l-7-7 7-7" />
              </svg>
            </button>
            <button
              type="button"
              onClick={() => scrollToSlide(activeIndex + 1)}
              aria-label="Next slide"
              className="pointer-events-auto w-8 h-8 sm:w-9 sm:h-9 rounded-full bg-white/90 hover:bg-white text-[#32190f] shadow-md flex items-center justify-center transition-transform active:scale-95"
            >
              <svg aria-hidden="true" className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.4} d="M9 5l7 7-7 7" />
              </svg>
            </button>
          </div>
        )}

        <div
          ref={trackRef}
          tabIndex={0}
          role="group"
          aria-label="Promotional slides"
          className="cm-carousel-track h-full"
        >
          {heroBanners.map((banner, idx) => {
            const isCream = banner.theme_variant === "cream";
            return (
              <div
                key={banner.id}
                role="group"
                aria-roledescription="slide"
                aria-label={`${idx + 1} of ${slideCount}`}
                className={`cm-carousel-slide relative min-h-[250px] sm:min-h-[290px] flex items-center ${
                  isCream ? "bg-[#fff6e9] text-[#32190f]" : "bg-[#241006] text-white"
                }`}
              >
                <Image
                  src={banner.image_url}
                  alt={banner.alt_text}
                  fill
                  priority={idx === 0}
                  fetchPriority={idx === 0 ? "high" : "low"}
                  loading={idx === 0 ? "eager" : "lazy"}
                  quality={idx === 0 ? 78 : 65}
                  sizes="(max-width: 1280px) 100vw, 66vw"
                  className="object-cover object-right opacity-80"
                />
                <div
                  aria-hidden="true"
                  className={`absolute inset-0 ${
                    isCream
                      ? "bg-gradient-to-r from-[#fff6e9] via-[#fff6e9]/92 to-[#fff6e9]/20"
                      : "bg-gradient-to-r from-[#1c0b04] via-[#241006]/88 to-transparent"
                  }`}
                />

                <div className="relative z-10 max-w-md px-13 sm:px-14 py-7 space-y-2.5 sm:space-y-3">
                  {banner.badge_text && (
                    <span
                      className={`inline-block px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wide ${
                        isCream
                          ? "bg-[#e77a00] text-white"
                          : "bg-[#fed7aa]/20 border border-[#fed7aa]/40 text-[#fec267]"
                      }`}
                    >
                      {banner.badge_text}
                    </span>
                  )}
                  <h2
                    className={`text-[19px] sm:text-[26px] lg:text-[28px] font-extrabold leading-[1.16] ${
                      isCream ? "text-[#32190f]" : "text-[#ffe3a3]"
                    }`}
                  >
                    {banner.title}
                  </h2>
                  {banner.subtitle && (
                    <p
                      className={`text-[13px] sm:text-[13.5px] leading-relaxed line-clamp-2 ${
                        isCream ? "text-[#7c6c62]" : "text-white/85"
                      }`}
                    >
                      {banner.subtitle}
                    </p>
                  )}
                  <div className="pt-1">
                    <Link
                      href={banner.target_url}
                      className={`inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-[13px] font-bold shadow-xs transition-colors ${
                        isCream
                          ? "bg-[#e77a00] hover:bg-[#ff8a00] text-white"
                          : "bg-white hover:bg-[#fff7ed] text-[#32190f]"
                      }`}
                    >
                      <span>{banner.cta_label || "Explore Deals"}</span>
                      <span aria-hidden="true">→</span>
                    </Link>
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        <p className="visually-hidden" role="status" aria-live="polite">
          {announcement}
        </p>

        {slideCount > 1 && (
          <nav
            aria-label="Choose a promotional slide"
            className="absolute bottom-3 left-1/2 -translate-x-1/2 z-20 flex items-center gap-1"
          >
            {heroBanners.map((b, idx) => {
              const active = activeIndex === idx;
              return (
                <button
                  key={b.id}
                  type="button"
                  aria-label={`Go to slide ${idx + 1}`}
                  aria-current={active ? "true" : undefined}
                  onClick={() => scrollToSlide(idx)}
                  className="p-1.5 flex items-center justify-center"
                >
                  <span
                    className={`block h-2 rounded-full transition-all border ${
                      active
                        ? "w-6 bg-[#e77a00] border-white"
                        : "w-2 bg-white/75 border-black/15 hover:bg-white"
                    }`}
                  />
                </button>
              );
            })}
          </nav>
        )}
      </section>

      {/* Two Secondary Promotional Banners beside Hero on Desktop */}
      <div className="xl:col-span-4 grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-1 gap-4">
        {secondaryBanners.slice(0, 2).map((sec, idx) => {
          const isBlue = sec.theme_variant === "blue" || idx === 0;
          return (
            <Link
              key={sec.id}
              href={sec.target_url}
              className={`group relative rounded-[20px] overflow-hidden border p-5 flex items-center justify-between gap-3 min-h-[136px] shadow-xs hover:shadow-md transition-all ${
                isBlue
                  ? "bg-gradient-to-br from-[#0b4bb3] to-[#1a73e8] border-[#1565c0] text-white"
                  : "bg-gradient-to-br from-[#fff0f6] to-[#ffe1ec] border-[#f8bbd0] text-[#32190f]"
              }`}
            >
              <div className="relative z-10 space-y-1.5 max-w-[62%]">
                {sec.badge_text && (
                  <span
                    className={`inline-block px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wide ${
                      isBlue
                        ? "bg-white/20 text-white"
                        : "bg-white text-[#c2185b] border border-[#f8bbd0]"
                    }`}
                  >
                    {sec.badge_text}
                  </span>
                )}
                <h3 className="text-[17px] font-extrabold leading-tight">{sec.title}</h3>
                {sec.subtitle && (
                  <p
                    className={`text-[12px] leading-snug line-clamp-2 ${
                      isBlue ? "text-white/85" : "text-[#7c6c62]"
                    }`}
                  >
                    {sec.subtitle}
                  </p>
                )}
              </div>

              <div className="relative shrink-0 flex flex-col items-end justify-between h-full gap-2">
                <div className="w-20 h-20 relative">
                  <Image
                    src={sec.image_url}
                    alt={sec.alt_text}
                    fill
                    quality={75}
                    sizes="80px"
                    className="object-contain group-hover:scale-105 transition-transform"
                  />
                </div>
                <span
                  aria-hidden="true"
                  className="w-7 h-7 rounded-full bg-white text-[#32190f] shadow-xs flex items-center justify-center font-bold group-hover:translate-x-0.5 transition-transform"
                >
                  →
                </span>
              </div>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
