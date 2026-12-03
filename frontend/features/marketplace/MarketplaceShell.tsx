"use client";

import React, { Suspense, useEffect, useState } from "react";
import { Footer } from "@/components/layout/Footer";
import { MarketplaceHeader } from "./MarketplaceHeader";
import { MarketplaceSidebar } from "./MarketplaceSidebar";
import {
  CategoryTree,
  getCachedCategoriesSync,
  marketplaceService,
  primeMarketplaceCatalogCache,
} from "./marketplaceService";

interface MarketplaceShellProps {
  children: React.ReactNode;
  categories?: CategoryTree[];
  initialSearchQuery?: string;
  hideSidebar?: boolean;
}

export function MarketplaceShell({
  children,
  categories: providedCategories,
  initialSearchQuery = "",
  hideSidebar = false,
}: MarketplaceShellProps) {
  const [fetchedCategories, setFetchedCategories] = useState<CategoryTree[]>(
    () => getCachedCategoriesSync() ?? []
  );
  const [mobileOpen, setMobileOpen] = useState(false);

  const hasProvidedCategories = Boolean(providedCategories && providedCategories.length > 0);
  const categories = hasProvidedCategories ? providedCategories! : fetchedCategories;

  useEffect(() => {
    if (providedCategories && providedCategories.length > 0) {
      primeMarketplaceCatalogCache({ categories: providedCategories });
      return;
    }
    let active = true;
    marketplaceService
      .getCategories()
      .then((res) => {
        if (active) setFetchedCategories(res);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [providedCategories]);

  return (
    <div className="min-h-screen flex flex-col bg-[#fffcf8] text-[#32190f] overflow-x-hidden">
      <MarketplaceHeader
        categories={categories}
        initialQuery={initialSearchQuery}
        onOpenMobileDrawer={hideSidebar ? undefined : () => setMobileOpen(true)}
      />

      <div className="flex-1 w-full max-w-[1440px] mx-auto px-3 sm:px-6 py-4 sm:py-5 flex gap-5">
        {!hideSidebar && (
          <Suspense fallback={<div className="hidden lg:block w-[224px] shrink-0" />}>
            <MarketplaceSidebar mobileOpen={mobileOpen} onCloseMobile={() => setMobileOpen(false)} />
          </Suspense>
        )}
        <main className="flex-1 min-w-0">{children}</main>
      </div>

      <Footer />
    </div>
  );
}
