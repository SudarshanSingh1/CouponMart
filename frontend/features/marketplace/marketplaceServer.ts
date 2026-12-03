import type {
  BrandDetail,
  BrandSummary,
  CategoryDetail,
  CategoryTree,
  HomepageData,
  ListingDetail,
  ListingSearchParams,
  ListingSearchResponse,
} from "./marketplaceService";

const SERVER_API_URL = (
  process.env.API_URL ||
  process.env.API_BASE_URL ||
  process.env.NEXT_PUBLIC_API_URL ||
  "http://localhost:8000/api/v1"
).replace(/\/+$/, "");

async function fetchServerJson<T>(path: string, timeoutMs = 4500): Promise<T | null> {
  try {
    const res = await fetch(`${SERVER_API_URL}${path}`, {
      cache: "no-store",
      headers: { Accept: "application/json" },
      signal: AbortSignal.timeout(timeoutMs),
    });
    if (!res.ok) {
      return null;
    }
    return (await res.json()) as T;
  } catch {
    return null;
  }
}

function buildQueryString(params: Record<string, string | number | undefined>): string {
  const qs = new URLSearchParams();
  for (const [key, val] of Object.entries(params)) {
    if (val !== undefined && val !== "") {
      qs.set(key, String(val));
    }
  }
  const encoded = qs.toString();
  return encoded ? `?${encoded}` : "";
}

export async function fetchHomepageServer(): Promise<HomepageData | null> {
  return fetchServerJson<HomepageData>("/marketplace/homepage");
}

export async function fetchCategoriesServer(): Promise<CategoryTree[] | null> {
  return fetchServerJson<CategoryTree[]>("/marketplace/categories");
}

export async function fetchBrandsServer(featuredOnly = false): Promise<BrandSummary[] | null> {
  const qs = featuredOnly ? "?featured=true" : "";
  return fetchServerJson<BrandSummary[]>(`/marketplace/brands${qs}`);
}

export async function fetchListingsServer(
  params: ListingSearchParams
): Promise<ListingSearchResponse | null> {
  const qs = buildQueryString({
    q: params.q,
    category: params.category,
    brand: params.brand,
    filter: params.filter,
    coupon_type: params.coupon_type,
    offer_format: params.offer_format,
    min_discount: params.min_discount,
    min_price: params.min_price,
    max_price: params.max_price,
    sort: params.sort,
    page: params.page,
    page_size: params.page_size,
  });
  return fetchServerJson<ListingSearchResponse>(`/marketplace/listings${qs}`);
}

export async function fetchCategoryDetailServer(slug: string): Promise<CategoryDetail | null> {
  return fetchServerJson<CategoryDetail>(`/marketplace/categories/${encodeURIComponent(slug)}`);
}

export async function fetchBrandDetailServer(slug: string): Promise<BrandDetail | null> {
  return fetchServerJson<BrandDetail>(`/marketplace/brands/${encodeURIComponent(slug)}`);
}

export async function fetchListingDetailServer(slug: string): Promise<ListingDetail | null> {
  return fetchServerJson<ListingDetail>(`/marketplace/listings/${encodeURIComponent(slug)}`);
}
