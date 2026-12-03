import { Suspense } from "react";
import { ListingCollectionView } from "@/features/marketplace/ListingCollectionView";
import { MarketplaceLoadingFallback } from "@/features/marketplace/MarketplaceLoadingFallback";
import { MarketplaceShell } from "@/features/marketplace/MarketplaceShell";
import {
  fetchBrandsServer,
  fetchCategoriesServer,
  fetchListingsServer,
} from "@/features/marketplace/marketplaceServer";
import type { ListingSearchParams } from "@/features/marketplace/marketplaceService";

type SearchParamsRecord = Record<string, string | string[] | undefined>;

function readParam(sp: SearchParamsRecord, key: string): string {
  const val = sp[key];
  if (typeof val === "string") return val;
  if (Array.isArray(val)) return val[0] || "";
  return "";
}

async function SearchServer({
  searchParams,
}: {
  searchParams: Promise<SearchParamsRecord>;
}) {
  const sp = await searchParams;
  const q = readParam(sp, "q");
  const category = readParam(sp, "category");
  const brand = readParam(sp, "brand");
  const filterParam = readParam(sp, "filter") as
    | NonNullable<ListingSearchParams["filter"]>
    | "";
  const couponType = readParam(sp, "coupon_type");
  const offerFormat = readParam(sp, "offer_format");
  const minDiscount = readParam(sp, "min_discount");
  const maxPrice = readParam(sp, "max_price");
  const sort = (readParam(sp, "sort") || "newest") as NonNullable<ListingSearchParams["sort"]>;
  const page = Math.max(1, Number(readParam(sp, "page") || "1") || 1);
  const pageSize = Math.min(48, Math.max(12, Number(readParam(sp, "page_size") || "12") || 12));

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
    retryNonce: 0,
  });

  const [initialCategories, initialBrands, initialResults] = await Promise.all([
    fetchCategoriesServer(),
    fetchBrandsServer(),
    fetchListingsServer({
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
    }),
  ]);

  return (
    <MarketplaceShell categories={initialCategories ?? undefined} initialSearchQuery={q}>
      <ListingCollectionView
        mode="search"
        initialResults={initialResults}
        initialCategories={initialCategories ?? undefined}
        initialBrands={initialBrands ?? undefined}
        initialRequestKey={requestKey}
      />
    </MarketplaceShell>
  );
}

export default function SearchPage({
  searchParams,
}: {
  searchParams: Promise<SearchParamsRecord>;
}) {
  return (
    <Suspense fallback={<MarketplaceLoadingFallback variant="collection" />}>
      <SearchServer searchParams={searchParams} />
    </Suspense>
  );
}
