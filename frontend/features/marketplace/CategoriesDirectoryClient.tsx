"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { CategoryIcon, getCategoryTint } from "@/features/marketplace/CategoryIcon";
import { MarketplaceShell } from "@/features/marketplace/MarketplaceShell";
import {
  CategoryTree,
  getCachedCategoriesSync,
  marketplaceService,
  primeMarketplaceCatalogCache,
} from "@/features/marketplace/marketplaceService";

interface CategoriesDirectoryClientProps {
  initialCategories?: CategoryTree[] | null;
}

export function CategoriesDirectoryClient({
  initialCategories = null,
}: CategoriesDirectoryClientProps) {
  const [categories, setCategories] = useState<CategoryTree[]>(
    () => initialCategories ?? getCachedCategoriesSync() ?? []
  );
  const [isLoading, setIsLoading] = useState(
    () => !(initialCategories && initialCategories.length > 0)
  );
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (initialCategories && initialCategories.length > 0) {
      primeMarketplaceCatalogCache({ categories: initialCategories });
      return;
    }
    let active = true;
    marketplaceService
      .getCategories()
      .then((res) => {
        if (active) setCategories(res);
      })
      .catch(() => {
        if (active) setError("Unable to load categories right now.");
      })
      .finally(() => {
        if (active) setIsLoading(false);
      });
    return () => {
      active = false;
    };
  }, [initialCategories]);

  return (
    <MarketplaceShell categories={categories}>
      <div className="space-y-5">
        <div className="bg-white rounded-2xl border border-[#f1e5d8] p-6 shadow-2xs">
          <nav aria-label="Breadcrumb" className="text-xs text-[#88796f] mb-2">
            <Link href="/" className="hover:text-[#e77a00]">
              Home
            </Link>{" "}
            / <span className="text-[#32190f] font-semibold">All Categories</span>
          </nav>
          <h1 className="text-2xl font-extrabold text-[#32190f]">All Categories &amp; Departments</h1>
          <p className="text-sm text-[#7c6c62] mt-1">
            Browse every catalog department and subcategory on CouponMart.
          </p>
        </div>

        {isLoading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4 animate-pulse">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="h-40 rounded-2xl bg-[#f6ebe0]" />
            ))}
          </div>
        ) : error ? (
          <div className="bg-white rounded-2xl border border-[#f1e5d8] p-8 text-center text-sm text-[#7c6c62]">
            {error}
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {categories.map((dept) => {
              const tint = getCategoryTint(dept.icon_key);
              return (
                <div
                  key={dept.id}
                  className="bg-white rounded-2xl border border-[#f1e5d8] p-5 shadow-2xs flex flex-col justify-between gap-4"
                >
                  <div>
                    <Link
                      href={`/categories/${dept.slug}`}
                      className="flex items-center gap-3 group"
                    >
                      <div
                        className={`w-12 h-12 rounded-xl ${tint.bg} ${tint.color} flex items-center justify-center shrink-0`}
                      >
                        <CategoryIcon iconKey={dept.icon_key} className="w-6 h-6" />
                      </div>
                      <div>
                        <h2 className="text-base font-extrabold text-[#32190f] group-hover:text-[#e77a00]">
                          {dept.name}
                        </h2>
                        {dept.description && (
                          <p className="text-xs text-[#7c6c62] line-clamp-2 mt-0.5">
                            {dept.description}
                          </p>
                        )}
                      </div>
                    </Link>

                    {dept.children.length > 0 && (
                      <div className="mt-4 flex flex-wrap gap-1.5">
                        {dept.children.map((sub) => (
                          <Link
                            key={sub.id}
                            href={`/categories/${sub.slug}`}
                            className="px-3 py-1 rounded-full bg-[#fffcf8] border border-[#f1e5d8] hover:border-[#fed7aa] hover:bg-[#fff7ed] text-xs font-semibold text-[#32190f]"
                          >
                            {sub.name}
                          </Link>
                        ))}
                      </div>
                    )}
                  </div>

                  <Link
                    href={`/categories/${dept.slug}`}
                    className="text-xs font-bold text-[#e77a00] hover:underline"
                  >
                    Explore {dept.name} →
                  </Link>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </MarketplaceShell>
  );
}
