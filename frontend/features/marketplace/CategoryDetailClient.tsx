"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useAuth } from "@/features/auth/AuthContext";
import { BrandCard } from "@/features/marketplace/BrandCard";
import { FilterValues, MarketplaceFilterBar } from "@/features/marketplace/MarketplaceFilterBar";
import { MarketplaceShell } from "@/features/marketplace/MarketplaceShell";
import {
  CategoryDetail,
  CategoryTree,
  ListingSearchParams,
  marketplaceService,
  primeMarketplaceCatalogCache,
} from "@/features/marketplace/marketplaceService";
import { OfferCard } from "@/features/marketplace/OfferCard";
import { PaginationControls } from "@/features/marketplace/PaginationControls";

interface CategoryDetailClientProps {
  initialSlug?: string;
  initialDetail?: CategoryDetail | null;
  initialCategories?: CategoryTree[] | null;
}

export function CategoryDetailClient({
  initialSlug = "",
  initialDetail = null,
  initialCategories = null,
}: CategoryDetailClientProps) {
  const params = useParams<{ slug: string }>();
  const slug = initialSlug || params?.slug || "";
  const { isAuthenticated } = useAuth();

  const [selectedBrand, setSelectedBrand] = useState("");
  const [couponType, setCouponType] = useState("");
  const [offerFormat, setOfferFormat] = useState("");
  const [minDiscount, setMinDiscount] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [sort, setSort] = useState<NonNullable<ListingSearchParams["sort"]>>("newest");
  const [pageSize, setPageSize] = useState(12);
  const [page, setPage] = useState(1);

  const defaultKey = `${slug}:::::newest:12:1`;
  const requestKey = `${slug}:${selectedBrand}:${couponType}:${offerFormat}:${minDiscount}:${maxPrice}:${sort}:${pageSize}:${page}`;

  const [fetchState, setFetchState] = useState<{
    key: string;
    detail: CategoryDetail | null;
    error: string | null;
  }>(() =>
    initialDetail && slug
      ? { key: defaultKey, detail: initialDetail, error: null }
      : { key: "", detail: null, error: null }
  );

  useEffect(() => {
    primeMarketplaceCatalogCache({ categories: initialCategories });
  }, [initialCategories]);

  useEffect(() => {
    if (!slug) return;
    const isInitialDefault = Boolean(initialDetail && requestKey === defaultKey);
    if (isInitialDefault && !isAuthenticated) {
      return;
    }

    let active = true;
    marketplaceService
      .getCategoryDetail(slug, {
        brand: selectedBrand || undefined,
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
            error: "Category not found or failed to load.",
          });
        }
      });
    return () => {
      active = false;
    };
  }, [
    slug,
    selectedBrand,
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
    <MarketplaceShell categories={initialCategories ?? undefined}>
      {isLoading ? (
        <div className="space-y-4 animate-pulse">
          <div className="h-28 rounded-2xl bg-[#f6ebe0]" />
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
            {Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="h-44 rounded-2xl bg-[#f6ebe0]" />
            ))}
          </div>
        </div>
      ) : error || !detail ? (
        <div className="bg-white rounded-2xl border border-[#f1e5d8] p-10 text-center space-y-3">
          <h1 className="text-xl font-extrabold text-[#32190f]">Category Unavailable</h1>
          <p className="text-sm text-[#7c6c62]">{error || "Could not load this category."}</p>
          <Link
            href="/categories"
            className="inline-block px-4 py-2 rounded-full bg-[#e77a00] text-white text-xs font-bold"
          >
            Back to All Categories
          </Link>
        </div>
      ) : (
        <div className="space-y-5">
          {/* Breadcrumbs + Category Title */}
          <div className="bg-white rounded-2xl border border-[#f1e5d8] p-6 shadow-2xs space-y-2">
            <nav aria-label="Breadcrumb" className="flex flex-wrap items-center gap-1.5 text-xs text-[#88796f]">
              <Link href="/" className="hover:text-[#e77a00]">
                Home
              </Link>
              <span>/</span>
              <Link href="/categories" className="hover:text-[#e77a00]">
                Categories
              </Link>
              {detail.breadcrumbs.map((crumb, idx) => (
                <React.Fragment key={crumb.id}>
                  <span>/</span>
                  {idx === detail.breadcrumbs.length - 1 ? (
                    <span className="font-semibold text-[#32190f]">{crumb.name}</span>
                  ) : (
                    <Link href={`/categories/${crumb.slug}`} className="hover:text-[#e77a00]">
                      {crumb.name}
                    </Link>
                  )}
                </React.Fragment>
              ))}
            </nav>

            <h1 className="text-2xl font-extrabold text-[#32190f]">{detail.category.name}</h1>
            {detail.category.description && (
              <p className="text-sm text-[#7c6c62]">{detail.category.description}</p>
            )}

            {detail.subcategories.length > 0 && (
              <div className="pt-2 flex flex-wrap gap-2">
                {detail.subcategories.map((sub) => (
                  <Link
                    key={sub.id}
                    href={`/categories/${sub.slug}`}
                    className="px-3.5 py-1.5 rounded-full bg-[#fff7ed] border border-[#fed7aa] text-xs font-bold text-[#32190f] hover:bg-[#e77a00] hover:text-white transition-colors"
                  >
                    {sub.name}
                  </Link>
                ))}
              </div>
            )}
          </div>

          {/* Relevant Brands */}
          {detail.brands.length > 0 && (
            <section className="space-y-2.5">
              <h2 className="text-sm font-bold uppercase tracking-wider text-[#88796f]">
                Brands in {detail.category.name}
              </h2>
              <div className="flex gap-3 overflow-x-auto no-scrollbar pb-1">
                {detail.brands.map((brand) => (
                  <BrandCard key={brand.id} brand={brand} />
                ))}
              </div>
            </section>
          )}

          {/* Filter & Sort Bar */}
          <MarketplaceFilterBar
            values={{
              brand: selectedBrand,
              coupon_type: couponType,
              offer_format: offerFormat,
              min_discount: minDiscount,
              max_price: maxPrice,
              sort,
              page_size: pageSize,
            }}
            brands={detail.brands}
            showCategoryFilter={false}
            showBrandFilter={detail.brands.length > 0}
            totalCount={detail.listings.total}
            resultLabel={`in ${detail.category.name}`}
            onChange={(updates: Partial<FilterValues>) => {
              if ("brand" in updates) setSelectedBrand(updates.brand || "");
              if ("coupon_type" in updates) setCouponType(updates.coupon_type || "");
              if ("offer_format" in updates) setOfferFormat(updates.offer_format || "");
              if ("min_discount" in updates) setMinDiscount(updates.min_discount || "");
              if ("max_price" in updates) setMaxPrice(updates.max_price || "");
              if ("sort" in updates && updates.sort) setSort(updates.sort);
              if ("page_size" in updates && updates.page_size) setPageSize(updates.page_size);
              setPage(1);
            }}
            onReset={() => {
              setSelectedBrand("");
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
                No coupon listings available in this category right now.
              </p>
              <Link href="/offers" className="text-xs font-bold text-[#e77a00] hover:underline">
                Browse all marketplace offers →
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
