"use client";

import React, { useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useAuth } from "@/features/auth/AuthContext";
import {
  BrandSummary,
  CategoryTree,
  ListingSearchParams,
  ListingSearchResponse,
  getCachedBrandsSync,
  getCachedCategoriesSync,
  marketplaceService,
  primeMarketplaceCatalogCache,
} from "./marketplaceService";
import { FilterValues, MarketplaceFilterBar } from "./MarketplaceFilterBar";
import { OfferCard } from "./OfferCard";
import { PaginationControls } from "./PaginationControls";

interface ListingCollectionViewProps {
  mode: "offers" | "search";
  initialResults?: ListingSearchResponse | null;
  initialCategories?: CategoryTree[];
  initialBrands?: BrandSummary[];
  initialRequestKey?: string;
}

const FILTER_TITLES: Record<string, { title: string; subtitle: string }> = {
  trending: {
    title: "Trending Offers",
    subtitle: "High-interest verified brand and seller coupon offers.",
  },
  recent: {
    title: "Recent Deals",
    subtitle: "Latest coupon listings published on CouponMart.",
  },
  new_arrivals: {
    title: "New Arrivals",
    subtitle: "Freshly added vouchers and gift cards across categories.",
  },
  deal_of_the_day: {
    title: "Deal of the Day",
    subtitle: "Highlighted limited-window catalog offers.",
  },
};

export function ListingCollectionView({
  mode,
  initialResults = null,
  initialCategories,
  initialBrands,
  initialRequestKey,
}: ListingCollectionViewProps) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { isAuthenticated } = useAuth();

  const q = searchParams.get("q") || "";
  const category = searchParams.get("category") || "";
  const brand = searchParams.get("brand") || "";
  const filterParam = (searchParams.get("filter") || "") as NonNullable<
    ListingSearchParams["filter"]
  > | "";
  const couponType = searchParams.get("coupon_type") || "";
  const offerFormat = searchParams.get("offer_format") || "";
  const minDiscount = searchParams.get("min_discount") || "";
  const maxPrice = searchParams.get("max_price") || "";
  const sort = (searchParams.get("sort") || "newest") as NonNullable<ListingSearchParams["sort"]>;
  const page = Math.max(1, Number(searchParams.get("page") || "1") || 1);
  const pageSize = Math.min(48, Math.max(12, Number(searchParams.get("page_size") || "12") || 12));

  const [categories, setCategories] = useState<CategoryTree[]>(
    () => initialCategories ?? getCachedCategoriesSync() ?? []
  );
  const [brands, setBrands] = useState<BrandSummary[]>(
    () => initialBrands ?? getCachedBrandsSync() ?? []
  );
  const [retryNonce, setRetryNonce] = useState(0);
  const requestKey = JSON.stringify({
    q,
    category,
    brand,
    filterParam,
    couponType,
    offerFormat,
    minDiscount,
    maxPrice,
    sort,
    page,
    pageSize,
    retryNonce,
  });
  const [fetchState, setFetchState] = useState<{
    key: string;
    results: ListingSearchResponse | null;
    error: string | null;
  }>(() =>
    initialResults && initialRequestKey
      ? { key: initialRequestKey, results: initialResults, error: null }
      : { key: "", results: null, error: null }
  );

  useEffect(() => {
    primeMarketplaceCatalogCache({
      categories: initialCategories,
      brands: initialBrands,
    });
    if (categories.length > 0 && brands.length > 0) {
      return;
    }
    let active = true;
    Promise.all([
      categories.length > 0 ? Promise.resolve(categories) : marketplaceService.getCategories(),
      brands.length > 0 ? Promise.resolve(brands) : marketplaceService.getBrands(),
    ])
      .then(([cats, brs]) => {
        if (!active) return;
        setCategories(cats);
        setBrands(brs);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [categories, brands, initialCategories, initialBrands]);

  useEffect(() => {
    const matchesInitial = Boolean(
      initialResults && initialRequestKey && requestKey === initialRequestKey
    );
    if (matchesInitial && !isAuthenticated) {
      return;
    }

    let active = true;
    marketplaceService
      .searchListings({
        q: q || undefined,
        category: category || undefined,
        brand: brand || undefined,
        filter: filterParam || undefined,
        coupon_type: couponType || undefined,
        offer_format: offerFormat || undefined,
        min_discount: minDiscount ? Number(minDiscount) : undefined,
        max_price: maxPrice ? Number(maxPrice) : undefined,
        sort,
        page,
        page_size: pageSize,
      })
      .then((res) => {
        if (active) setFetchState({ key: requestKey, results: res, error: null });
      })
      .catch(() => {
        if (active && !matchesInitial) {
          setFetchState({
            key: requestKey,
            results: null,
            error: "Could not load matching coupon listings.",
          });
        }
      });
    return () => {
      active = false;
    };
  }, [
    q,
    category,
    brand,
    filterParam,
    couponType,
    offerFormat,
    minDiscount,
    maxPrice,
    sort,
    page,
    pageSize,
    requestKey,
    initialResults,
    initialRequestKey,
    isAuthenticated,
  ]);

  const isLoading = fetchState.key !== requestKey;
  const results = fetchState.key === requestKey ? fetchState.results : null;
  const error = fetchState.key === requestKey ? fetchState.error : null;

  const handleRetry = () => {
    setRetryNonce((n) => n + 1);
  };

  const updateParam = (updates: Record<string, string | null>) => {
    const next = new URLSearchParams(searchParams.toString());
    Object.entries(updates).forEach(([k, v]) => {
      if (!v) next.delete(k);
      else next.set(k, v);
    });
    if (!("page" in updates)) {
      next.delete("page");
    }
    const base = mode === "search" ? "/search" : "/offers";
    const qs = next.toString();
    router.push(qs ? `${base}?${qs}` : base);
  };

  const clearAll = () => {
    router.push(mode === "search" ? "/search" : "/offers");
  };

  const headerCopy =
    mode === "search"
      ? {
          title: q ? `Search results for "${q}"` : "Search CouponMart",
          subtitle: "Search across verified brands, departments, products, and coupon listings.",
        }
      : FILTER_TITLES[filterParam] || {
          title: "All Marketplace Offers",
          subtitle: "Browse active coupon listings from verified marketplace sellers.",
        };

  return (
    <div className="space-y-5">
      <div className="bg-white rounded-2xl border border-[#f1e5d8] p-5 sm:p-6 shadow-2xs flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-[#32190f]">{headerCopy.title}</h1>
          <p className="text-sm text-[#7c6c62] mt-1">{headerCopy.subtitle}</p>
        </div>
        {results && !isLoading && (
          <span className="text-xs font-bold uppercase tracking-wider px-3 py-1.5 rounded-full bg-[#fff7ed] border border-[#fed7aa] text-[#e77a00] self-start md:self-auto">
            {results.total} {results.total === 1 ? "Offer" : "Offers"}
          </span>
        )}
      </div>

      {/* Collection Tabs + Shared Filter & Sort Controls */}
      {mode === "offers" && (
        <div className="bg-white rounded-2xl border border-[#f1e5d8] px-4 py-3 shadow-2xs flex flex-wrap gap-1.5">
          {[
            { key: "", label: "All Offers" },
            { key: "trending", label: "Trending" },
            { key: "recent", label: "Recent" },
            { key: "new_arrivals", label: "New Arrivals" },
            { key: "deal_of_the_day", label: "Deal of the Day" },
          ].map((tab) => {
            const active = filterParam === tab.key;
            return (
              <button
                key={tab.key || "all"}
                type="button"
                aria-pressed={active}
                onClick={() => updateParam({ filter: tab.key || null })}
                className={`px-3.5 py-1.5 rounded-full text-xs font-bold border transition-colors ${
                  active
                    ? "bg-[#e77a00] border-[#e77a00] text-white"
                    : "bg-[#fffcf8] border-[#f1e5d8] text-[#32190f] hover:border-[#fed7aa]"
                }`}
              >
                {tab.label}
              </button>
            );
          })}
        </div>
      )}

      <MarketplaceFilterBar
        values={{
          category,
          brand,
          coupon_type: couponType,
          offer_format: offerFormat,
          min_discount: minDiscount,
          max_price: maxPrice,
          sort,
          page_size: pageSize,
        }}
        categories={categories}
        brands={brands}
        hasExtraActiveFilter={Boolean(q || filterParam)}
        totalCount={results && !isLoading ? results.total : undefined}
        resultLabel="available"
        onChange={(updates: Partial<FilterValues>) => {
          const mapped: Record<string, string | null> = {};
          if ("category" in updates) mapped.category = updates.category || null;
          if ("brand" in updates) mapped.brand = updates.brand || null;
          if ("coupon_type" in updates) mapped.coupon_type = updates.coupon_type || null;
          if ("offer_format" in updates) mapped.offer_format = updates.offer_format || null;
          if ("min_discount" in updates) mapped.min_discount = updates.min_discount || null;
          if ("max_price" in updates) mapped.max_price = updates.max_price || null;
          if ("sort" in updates && updates.sort) mapped.sort = updates.sort;
          if ("page_size" in updates) {
            mapped.page_size =
              updates.page_size && updates.page_size !== 12 ? String(updates.page_size) : null;
          }
          updateParam(mapped);
        }}
        onReset={clearAll}
      />

      {/* Results */}
      {isLoading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 animate-pulse">
          {Array.from({ length: 8 }).map((_, idx) => (
            <div key={idx} className="h-[172px] rounded-2xl bg-[#f6ebe0]" />
          ))}
        </div>
      ) : error ? (
        <div className="bg-white rounded-2xl border border-[#f1e5d8] p-10 text-center space-y-3">
          <p className="text-sm font-semibold text-[#32190f]">{error}</p>
          <button
            type="button"
            onClick={handleRetry}
            className="px-4 py-2 rounded-full bg-[#e77a00] text-white text-xs font-bold"
          >
            Try Again
          </button>
        </div>
      ) : results && results.items.length === 0 ? (
        <div className="bg-white rounded-2xl border border-[#f1e5d8] p-12 text-center space-y-3">
          <h2 className="text-lg font-extrabold text-[#32190f]">No matching coupons found</h2>
          <p className="text-sm text-[#7c6c62]">
            Try adjusting your search keywords or clearing active filters.
          </p>
          <button
            type="button"
            onClick={clearAll}
            className="px-4 py-2 rounded-full bg-[#fff7ed] border border-[#fed7aa] text-[#e77a00] text-xs font-bold"
          >
            Reset All Filters
          </button>
        </div>
      ) : results ? (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
            {results.items.map((offer) => (
              <OfferCard key={offer.id} offer={offer} />
            ))}
          </div>

          <PaginationControls
            page={results.page}
            totalPages={results.total_pages}
            totalItems={results.total}
            onPageChange={(nextPage) => updateParam({ page: String(nextPage) })}
          />
        </>
      ) : null}
    </div>
  );
}
