"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/features/auth/AuthContext";
import { BottomPromoPanels } from "./BottomPromoPanels";
import { BrandCard } from "./BrandCard";
import { CategoryCard } from "./CategoryCard";
import { HeroBannerGrid } from "./HeroBannerGrid";
import { MarketplaceShell } from "./MarketplaceShell";
import {
  HomepageData,
  ListingCard,
  marketplaceService,
  primeMarketplaceCatalogCache,
} from "./marketplaceService";
import { OfferCard } from "./OfferCard";

function OfferSection({
  headingId,
  title,
  icon,
  viewAllHref,
  offers = [],
  defer = false,
}: {
  headingId: string;
  title: string;
  icon?: string;
  viewAllHref: string;
  offers?: ListingCard[];
  defer?: boolean;
}) {
  const safeOffers = offers ?? [];
  if (safeOffers.length === 0) return null;
  return (
    <section
      aria-labelledby={headingId}
      className={defer ? "space-y-3.5 cm-defer-section" : "space-y-3.5"}
    >
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          {icon && (
            <span aria-hidden="true" className="text-lg">
              {icon}
            </span>
          )}
          <h2 id={headingId} className="text-[19px] sm:text-[21px] font-extrabold text-[#32190f]">
            {title}
          </h2>
        </div>
        <Link href={viewAllHref} className="text-[13px] font-bold text-[#e77a00] hover:underline shrink-0">
          View All →
        </Link>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {safeOffers.map((offer) => (
          <OfferCard key={offer.id} offer={offer} />
        ))}
      </div>
    </section>
  );
}

interface MarketplaceHomeProps {
  initialData?: HomepageData | null;
}

export function MarketplaceHome({ initialData = null }: MarketplaceHomeProps) {
  const { isAuthenticated } = useAuth();
  const [data, setData] = useState<HomepageData | null>(initialData);
  const [error, setError] = useState<string | null>(null);
  const [reloadNonce, setReloadNonce] = useState(0);

  useEffect(() => {
    if (initialData) {
      primeMarketplaceCatalogCache({
        categories: initialData.departments,
      });
    }
    const needsFetch = !initialData || reloadNonce > 0 || isAuthenticated;
    if (!needsFetch) return;

    let active = true;
    marketplaceService
      .getHomepage()
      .then((res) => {
        if (!active) return;
        setData(res);
        setError(null);
      })
      .catch(() => {
        if (!active) return;
        if (!initialData || reloadNonce > 0) {
          setError("Unable to load CouponMart marketplace data right now.");
        }
      });
    return () => {
      active = false;
    };
  }, [initialData, reloadNonce, isAuthenticated]);

  const isLoading = !data && !error;

  const handleRetry = () => {
    setData(null);
    setError(null);
    setReloadNonce((n) => n + 1);
  };

  return (
    <MarketplaceShell categories={data?.departments}>
      {isLoading ? (
        <div className="space-y-6 animate-pulse" aria-busy="true" aria-label="Loading marketplace">
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
            <div className="xl:col-span-8 h-[270px] rounded-[20px] bg-[#f6ebe0]" />
            <div className="xl:col-span-4 grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-1 gap-4">
              <div className="h-[127px] rounded-[20px] bg-[#f6ebe0]" />
              <div className="h-[127px] rounded-[20px] bg-[#f6ebe0]" />
            </div>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-5 xl:grid-cols-10 gap-3">
            {Array.from({ length: 10 }).map((_, idx) => (
              <div key={idx} className="h-[92px] rounded-2xl bg-[#f6ebe0]" />
            ))}
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
            {Array.from({ length: 4 }).map((_, idx) => (
              <div key={idx} className="h-[164px] rounded-2xl bg-[#f6ebe0]" />
            ))}
          </div>
        </div>
      ) : error ? (
        <div className="bg-white rounded-3xl border border-[#f1e5d8] p-10 text-center space-y-3 shadow-2xs">
          <h1 className="text-xl font-extrabold text-[#32190f]">Marketplace Temporarily Unavailable</h1>
          <p className="text-sm text-[#7c6c62]">{error}</p>
          <button
            type="button"
            onClick={handleRetry}
            className="px-5 py-2.5 rounded-full bg-[#e77a00] hover:bg-[#ff8a00] text-white text-sm font-bold"
          >
            Retry
          </button>
        </div>
      ) : data ? (
        <div className="space-y-7">
          <h1 className="visually-hidden">CouponMart Public Coupon and Voucher Marketplace</h1>

          {/* Row 1: Hero Carousel + 2 Secondary Promo Banners */}
          <HeroBannerGrid
            heroBanners={data.hero_banners}
            secondaryBanners={data.secondary_banners}
          />

          {/* Row 2: Dedicated Horizontal Category Strip */}
          <section aria-labelledby="homepage-categories-heading">
            <h2 id="homepage-categories-heading" className="visually-hidden">
              Shop by Category
            </h2>
            <div className="flex xl:grid xl:grid-cols-10 gap-3 overflow-x-auto no-scrollbar pb-1">
              {data.departments.slice(0, 9).map((dept) => (
                <CategoryCard key={dept.id} category={dept} />
              ))}
              <CategoryCard isViewAllTile />
            </div>
          </section>

          {/* Row 3: Trending Offers */}
          {(data.trending_offers ?? []).length === 0 ? (
            <section aria-labelledby="trending-offers-heading" className="space-y-3.5">
              <div className="flex items-center justify-between gap-4">
                <div className="flex items-center gap-2">
                  <span aria-hidden="true" className="text-lg">
                    🔥
                  </span>
                  <h2
                    id="trending-offers-heading"
                    className="text-[19px] sm:text-[21px] font-extrabold text-[#32190f]"
                  >
                    Trending Offers
                  </h2>
                </div>
                <Link
                  href="/offers?filter=trending"
                  className="text-[13px] font-bold text-[#e77a00] hover:underline shrink-0"
                >
                  View All →
                </Link>
              </div>
              <div className="bg-white rounded-2xl border border-[#f1e5d8] p-8 text-center">
                <p className="text-sm font-semibold text-[#32190f]">
                  No live coupon listings available right now.
                </p>
                <p className="text-xs text-[#7c6c62] mt-1">
                  Explore categories for upcoming deals or list unused vouchers from your seller workspace.
                </p>
                <div className="mt-4 flex flex-wrap items-center justify-center gap-2.5">
                  <Link
                    href="/offers"
                    className="px-4 py-2 rounded-full bg-[#e77a00] hover:bg-[#c26300] text-white text-xs font-bold transition-colors"
                  >
                    Explore Categories
                  </Link>
                  <Link
                    href="/dashboard?tab=become-seller"
                    className="px-4 py-2 rounded-full border border-[#f1e5d8] hover:border-[#e77a00] text-xs font-bold text-[#32190f] transition-colors"
                  >
                    Sell Coupons
                  </Link>
                </div>
              </div>
            </section>
          ) : (
            <OfferSection
              headingId="trending-offers-heading"
              title="Trending Offers"
              icon="🔥"
              viewAllHref="/offers?filter=trending"
              offers={data.trending_offers}
            />
          )}

          {/* Row 4: Browse by Brand */}
          <section aria-labelledby="browse-brands-heading" className="space-y-3.5">
            <div className="flex items-center justify-between gap-4">
              <h2
                id="browse-brands-heading"
                className="text-[19px] sm:text-[21px] font-extrabold text-[#32190f]"
              >
                Browse by Brand
              </h2>
              <Link
                href="/brands"
                className="text-[13px] font-bold text-[#e77a00] hover:underline shrink-0"
              >
                View All Brands →
              </Link>
            </div>

            <div className="flex xl:grid xl:grid-cols-10 gap-3 overflow-x-auto no-scrollbar pb-1">
              {data.featured_brands.slice(0, 9).map((brand) => (
                <BrandCard key={brand.id} brand={brand} />
              ))}
              <BrandCard isMoreTile />
            </div>
          </section>

          {/* Row 5: Bottom Three Promotional Panels */}
          <BottomPromoPanels
            newArrivals={data.new_arrivals_banner}
            dealOfDay={data.deal_of_the_day_banner}
            recentTrends={data.recent_trends_banner}
          />

          {/* Row 6: Deal of the Day */}
          <OfferSection
            headingId="deal-of-day-heading"
            title="Deal of the Day"
            viewAllHref="/offers?filter=deal_of_the_day"
            offers={data.deal_of_the_day}
            defer
          />

          {/* Row 7: New Arrivals */}
          <OfferSection
            headingId="new-arrivals-heading"
            title="New Arrivals"
            viewAllHref="/offers?filter=new_arrivals"
            offers={data.new_arrivals}
            defer
          />

          {/* Row 8: Recent Deals */}
          <OfferSection
            headingId="recent-deals-heading"
            title="Recent Deals"
            viewAllHref="/offers?filter=recent"
            offers={data.recent_deals}
            defer
          />
        </div>
      ) : null}
    </MarketplaceShell>
  );
}
