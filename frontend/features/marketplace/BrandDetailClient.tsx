"use client";

import React, { useEffect, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useAuth } from "@/features/auth/AuthContext";
import { FilterValues, MarketplaceFilterBar } from "@/features/marketplace/MarketplaceFilterBar";
import { MarketplaceShell } from "@/features/marketplace/MarketplaceShell";
import {
  BrandDetail,
  CategoryTree,
  ListingSearchParams,
  getCachedCategoriesSync,
  marketplaceService,
  primeMarketplaceCatalogCache,
} from "@/features/marketplace/marketplaceService";
import { OfferCard } from "@/features/marketplace/OfferCard";
import { PaginationControls } from "@/features/marketplace/PaginationControls";

interface BrandDetailClientProps {
  initialSlug?: string;
  initialDetail?: BrandDetail | null;
  initialCategories?: CategoryTree[] | null;
}

export function BrandDetailClient({
  initialSlug = "",
  initialDetail = null,
  initialCategories = null,
}: BrandDetailClientProps) {
  const params = useParams<{ slug: string }>();
  const slug = initialSlug || params?.slug || "";
  const { isAuthenticated } = useAuth();

  const [categories, setCategories] = useState<CategoryTree[]>(
    () => initialCategories ?? getCachedCategoriesSync() ?? []
  );
  const [selectedCategory, setSelectedCategory] = useState("");
  const [couponType, setCouponType] = useState("");
  const [offerFormat, setOfferFormat] = useState("");
  const [minDiscount, setMinDiscount] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [sort, setSort] = useState<NonNullable<ListingSearchParams["sort"]>>("newest");
  const [pageSize, setPageSize] = useState(12);
  const [page, setPage] = useState(1);

  const defaultKey = `${slug}:::::newest:12:1`;
  const requestKey = `${slug}:${selectedCategory}:${couponType}:${offerFormat}:${minDiscount}:${maxPrice}:${sort}:${pageSize}:${page}`;

  const [fetchState, setFetchState] = useState<{
    key: string;
    detail: BrandDetail | null;
    error: string | null;
  }>(() =>
    initialDetail && slug
      ? { key: defaultKey, detail: initialDetail, error: null }
      : { key: "", detail: null, error: null }
  );

  useEffect(() => {
    primeMarketplaceCatalogCache({ categories: initialCategories });
    if (categories.length > 0) return;
    let active = true;
    marketplaceService
      .getCategories()
      .then((cats) => {
        if (active) setCategories(cats);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [initialCategories, categories.length]);

  useEffect(() => {
    if (!slug) return;
    const isInitialDefault = Boolean(initialDetail && requestKey === defaultKey);
    if (isInitialDefault && !isAuthenticated) {
      return;
    }

    let active = true;
    marketplaceService
      .getBrandDetail(slug, {
        category: selectedCategory || undefined,
        coupon_type: couponType || undefined,
        offer_format: offerFormat || undefined,
        min_discount: minDiscount ? Number(minDiscount) : undefined,
        max_price: maxPrice ? Number(maxPrice) : undefined,
        sort,
        page,
        page_size: pageSize,
      })
      .then((res) => {
        if (active) setFetchState({ key: requestKey, detail: res, error: null });
      })
      .catch(() => {
        if (active && !isInitialDefault) {
          setFetchState({
            key: requestKey,
            detail: null,
            error: "Brand not found or failed to load.",
          });
        }
      });
    return () => {
      active = false;
    };
  }, [
    slug,
    selectedCategory,
    couponType,
    offerFormat,
    minDiscount,
    maxPrice,
    sort,
    pageSize,
    page,
    requestKey,
    defaultKey,
    initialDetail,
    isAuthenticated,
  ]);

  const isLoading = Boolean(slug) && fetchState.key !== requestKey;
  const detail = fetchState.key === requestKey ? fetchState.detail : null;
  const error = fetchState.key === requestKey ? fetchState.error : null;

  return (
    <MarketplaceShell categories={categories}>
      {isLoading ? (
        <div className="space-y-4 animate-pulse">
          <div className="h-32 rounded-2xl bg-[#f6ebe0]" />
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
            {Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="h-44 rounded-2xl bg-[#f6ebe0]" />
            ))}
          </div>
        </div>
      ) : error || !detail ? (
        <div className="bg-white rounded-2xl border border-[#f1e5d8] p-10 text-center space-y-3">
          <h1 className="text-xl font-extrabold text-[#32190f]">Brand Unavailable</h1>
          <p className="text-sm text-[#7c6c62]">{error || "Could not load brand details."}</p>
          <Link
            href="/brands"
            className="inline-block px-4 py-2 rounded-full bg-[#e77a00] text-white text-xs font-bold"
          >
            View All Brands
          </Link>
        </div>
      ) : (
        <div className="space-y-5">
          <div className="bg-white rounded-2xl border border-[#f1e5d8] p-6 shadow-2xs flex flex-col sm:flex-row sm:items-center gap-4">
            <div className="w-16 h-14 rounded-2xl border border-[#f1e5d8] bg-[#fffcf8] flex items-center justify-center p-2 shrink-0">
              <Image
                src={detail.brand.logo_url || "/couponmart-favicon.png"}
                alt={`${detail.brand.name} logo`}
                width={64}
                height={44}
                className="max-h-10 w-auto object-contain"
              />
            </div>
            <div className="flex-1">
              <nav aria-label="Breadcrumb" className="text-xs text-[#88796f] mb-1">
                <Link href="/" className="hover:text-[#e77a00]">
                  Home
                </Link>{" "}
                /{" "}
                <Link href="/brands" className="hover:text-[#e77a00]">
                  Brands
                </Link>{" "}
                / <span className="font-semibold text-[#32190f]">{detail.brand.name}</span>
              </nav>
              <h1 className="text-2xl font-extrabold text-[#32190f]">{detail.brand.name}</h1>
              {detail.brand.description && (
                <p className="text-sm text-[#7c6c62] mt-1">{detail.brand.description}</p>
              )}
              {detail.products.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-2">
                  {detail.products.map((prod) => (
                    <span
                      key={prod.id}
                      className="px-3 py-1 rounded-full bg-[#fff7ed] border border-[#fed7aa] text-xs font-semibold text-[#32190f]"
                    >
                      {prod.name}
                    </span>
                  ))}
                </div>
              )}
            </div>
          </div>

          <MarketplaceFilterBar
            values={{
              category: selectedCategory,
              coupon_type: couponType,
              offer_format: offerFormat,
              min_discount: minDiscount,
              max_price: maxPrice,
              sort,
              page_size: pageSize,
            }}
            categories={categories}
            showCategoryFilter={categories.length > 0}
            showBrandFilter={false}
            totalCount={detail.listings.total}
            resultLabel={`for ${detail.brand.name}`}
            onChange={(updates: Partial<FilterValues>) => {
              if ("category" in updates) setSelectedCategory(updates.category || "");
              if ("coupon_type" in updates) setCouponType(updates.coupon_type || "");
              if ("offer_format" in updates) setOfferFormat(updates.offer_format || "");
              if ("min_discount" in updates) setMinDiscount(updates.min_discount || "");
              if ("max_price" in updates) setMaxPrice(updates.max_price || "");
              if ("sort" in updates && updates.sort) setSort(updates.sort);
              if ("page_size" in updates && updates.page_size) setPageSize(updates.page_size);
              setPage(1);
            }}
            onReset={() => {
              setSelectedCategory("");
              setCouponType("");
              setOfferFormat("");
              setMinDiscount("");
              setMaxPrice("");
              setSort("newest");
              setPageSize(12);
              setPage(1);
            }}
          />

          {detail.listings.items.length === 0 ? (
            <div className="bg-white rounded-2xl border border-[#f1e5d8] p-10 text-center space-y-2">
              <p className="text-sm font-bold text-[#32190f]">
                No active listings for {detail.brand.name} match your filters.
              </p>
              <Link href="/offers" className="text-xs font-bold text-[#e77a00] hover:underline">
                Explore other active offers →
              </Link>
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
              {detail.listings.items.map((offer) => (
                <OfferCard key={offer.id} offer={offer} />
              ))}
            </div>
          )}

          <PaginationControls
            page={detail.listings.page}
            totalPages={detail.listings.total_pages}
            totalItems={detail.listings.total}
            onPageChange={(nextPage) => setPage(nextPage)}
          />
        </div>
      )}
    </MarketplaceShell>
  );
}
