"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { BrandCard } from "@/features/marketplace/BrandCard";
import { MarketplaceShell } from "@/features/marketplace/MarketplaceShell";
import {
  BrandSummary,
  CategoryTree,
  getCachedBrandsSync,
  marketplaceService,
  primeMarketplaceCatalogCache,
} from "@/features/marketplace/marketplaceService";

interface BrandsDirectoryClientProps {
  initialBrands?: BrandSummary[] | null;
  initialCategories?: CategoryTree[] | null;
}

export function BrandsDirectoryClient({
  initialBrands = null,
  initialCategories = null,
}: BrandsDirectoryClientProps) {
  const [brands, setBrands] = useState<BrandSummary[]>(
    () => initialBrands ?? getCachedBrandsSync() ?? []
  );
  const [isLoading, setIsLoading] = useState(
    () => !(initialBrands && initialBrands.length > 0)
  );

  useEffect(() => {
    primeMarketplaceCatalogCache({
      brands: initialBrands,
      categories: initialCategories,
    });
    if (initialBrands && initialBrands.length > 0) {
      return;
    }
    let active = true;
    marketplaceService
      .getBrands()
      .then((res) => {
        if (active) setBrands(res);
      })
      .catch(() => {
        if (active) setBrands([]);
      })
      .finally(() => {
        if (active) setIsLoading(false);
      });
    return () => {
      active = false;
    };
  }, [initialBrands, initialCategories]);

  return (
    <MarketplaceShell categories={initialCategories ?? undefined}>
      <div className="space-y-5">
        <div className="bg-white rounded-2xl border border-[#f1e5d8] p-6 shadow-2xs">
          <nav aria-label="Breadcrumb" className="text-xs text-[#88796f] mb-2">
            <Link href="/" className="hover:text-[#e77a00]">
              Home
            </Link>{" "}
            / <span className="text-[#32190f] font-semibold">Top Brands</span>
          </nav>
          <h1 className="text-2xl font-extrabold text-[#32190f]">Approved Marketplace Brands</h1>
          <p className="text-sm text-[#7c6c62] mt-1">
            Explore brand-specific gift cards, discount codes, and voucher listings.
          </p>
        </div>

        {isLoading ? (
          <div className="grid grid-cols-2 sm:grid-cols-4 xl:grid-cols-6 gap-4 animate-pulse">
            {Array.from({ length: 12 }).map((_, i) => (
              <div key={i} className="h-[92px] rounded-2xl bg-[#f6ebe0]" />
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-5 xl:grid-cols-7 gap-3">
            {brands.map((b) => (
              <BrandCard key={b.id} brand={b} />
            ))}
          </div>
        )}
      </div>
    </MarketplaceShell>
  );
}
