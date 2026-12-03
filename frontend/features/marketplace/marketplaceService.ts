import { apiClient } from "@/services/api";

export interface CategorySummary {
  id: number;
  name: string;
  slug: string;
  description: string | null;
  icon_key: string | null;
  image_url: string | null;
  parent_id: number | null;
  display_order: number;
}

export interface CategoryTree extends CategorySummary {
  children: CategorySummary[];
}

export interface BrandSummary {
  id: number;
  name: string;
  slug: string;
  description: string | null;
  logo_url: string | null;
  accent_color: string | null;
  primary_category_id: number | null;
  is_featured: boolean;
  display_order: number;
}

export interface CatalogProduct {
  id: number;
  brand_id: number;
  category_id: number;
  name: string;
  slug: string;
  description: string | null;
  coupon_type: string;
}

export interface Banner {
  id: number;
  banner_type: string;
  title: string;
  subtitle: string | null;
  badge_text: string | null;
  cta_label: string | null;
  image_url: string;
  mobile_image_url: string | null;
  alt_text: string;
  target_url: string;
  theme_variant: string;
  starts_at: string | null;
  ends_at: string | null;
  display_priority: number;
  placement: string;
}

export const OFFER_FORMAT_OPTIONS: Array<{ value: string; label: string }> = [
  { value: "FLAT_DISCOUNT", label: "Flat Discount" },
  { value: "PERCENTAGE_DISCOUNT", label: "Percentage Discount" },
  { value: "CASHBACK_OFFER", label: "Cashback Offer" },
  { value: "BOGO_OFFER", label: "Buy 1 Get 1 (BOGO)" },
  { value: "FIXED_VALUE_COUPON", label: "Fixed-Value Coupon" },
  { value: "CATEGORY_DISCOUNT", label: "Category Discount" },
  { value: "BRAND_DISCOUNT", label: "Brand Discount" },
  { value: "PRODUCT_OFFER", label: "Product Offer" },
  { value: "SERVICE_OFFER", label: "Service Offer" },
  { value: "LIMITED_PERIOD", label: "Limited Period" },
  { value: "SPECIAL_PROMOTIONAL", label: "Special Promotional" },
];

export const OFFER_FORMAT_LABELS: Record<string, string> = Object.fromEntries(
  OFFER_FORMAT_OPTIONS.map((opt) => [opt.value, opt.label])
);

export function formatOfferFormatLabel(format: string | null | undefined): string {
  if (!format) return "Coupon Offer";
  return OFFER_FORMAT_LABELS[format] || format.replaceAll("_", " ");
}

export interface ListingCard {
  id: number;
  slug: string;
  title: string;
  short_description: string;
  coupon_type: string;
  offer_format: string;
  face_value: string | null;
  selling_price: string;
  min_purchase_amount: string | null;
  currency: string;
  discount_percent: number | null;
  discount_label: string | null;
  starts_at: string | null;
  expires_at: string;
  available_quantity: number;
  is_trending: boolean;
  is_featured: boolean;
  is_purchasable: boolean;
  brand: BrandSummary;
  category: CategorySummary;
  seller_display_name: string;
  is_wishlisted: boolean;
}

export interface ListingDetail extends ListingCard {
  terms_and_conditions: string;
  usage_restrictions: string | null;
  is_transferable_declared: boolean;
  listing_status: string;
  supporting_image_url: string | null;
  product: CatalogProduct | null;
  related_listings: ListingCard[];
}

export interface ListingSearchResponse {
  items: ListingCard[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface CategoryDetail {
  category: CategoryTree;
  breadcrumbs: CategorySummary[];
  subcategories: CategorySummary[];
  brands: BrandSummary[];
  listings: ListingSearchResponse;
}

export interface BrandDetail {
  brand: BrandSummary;
  primary_category: CategorySummary | null;
  products: CatalogProduct[];
  listings: ListingSearchResponse;
}

export interface SearchSuggestion {
  kind: "brand" | "category" | "product" | "listing";
  label: string;
  subtitle: string | null;
  href: string;
}

export interface HomepageData {
  hero_banners: Banner[];
  secondary_banners: Banner[];
  new_arrivals_banner: Banner | null;
  deal_of_the_day_banner: Banner | null;
  recent_trends_banner: Banner | null;
  departments: CategoryTree[];
  trending_offers: ListingCard[];
  new_arrivals: ListingCard[];
  deal_of_the_day: ListingCard[];
  featured_brands: BrandSummary[];
  recent_deals: ListingCard[];
}

export interface WishlistEntry {
  id: number;
  listing: ListingCard;
  created_at: string;
}

export interface UserNotification {
  id: number;
  notification_type: string;
  title: string;
  body: string;
  link_url: string | null;
  is_read: boolean;
  created_at: string;
}

export interface NotificationsResponse {
  items: UserNotification[];
  unread_count: number;
}

export interface ListingSearchParams {
  q?: string;
  category?: string;
  brand?: string;
  filter?: "trending" | "recent" | "new_arrivals" | "deal_of_the_day";
  coupon_type?: string;
  offer_format?: string;
  min_discount?: number;
  min_price?: number;
  max_price?: number;
  sort?: "newest" | "price_asc" | "price_desc" | "discount_desc" | "expiring_soon";
  page?: number;
  page_size?: number;
}

export function formatMoney(value: string | number | null | undefined, currency = "INR"): string {
  if (value === null || value === undefined || value === "") return "";
  const num = Number(value);
  if (!Number.isFinite(num)) return String(value);
  const symbol = currency === "INR" ? "₹" : `${currency} `;
  return `${symbol}${num % 1 === 0 ? num.toLocaleString("en-IN") : num.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

const CLIENT_CATALOG_TTL_MS = 30_000;

interface CachedEntry<T> {
  expiresAt: number;
  data: T;
}

let cachedCategoriesEntry: CachedEntry<CategoryTree[]> | null = null;
let inflightCategoriesPromise: Promise<CategoryTree[]> | null = null;

const cachedBrandsMap = new Map<string, CachedEntry<BrandSummary[]>>();
const inflightBrandsMap = new Map<string, Promise<BrandSummary[]>>();

export function primeMarketplaceCatalogCache(opts: {
  categories?: CategoryTree[] | null;
  brands?: BrandSummary[] | null;
}): void {
  const now = Date.now();
  if (opts.categories && opts.categories.length > 0) {
    cachedCategoriesEntry = {
      data: opts.categories,
      expiresAt: now + CLIENT_CATALOG_TTL_MS,
    };
  }
  if (opts.brands && opts.brands.length > 0) {
    cachedBrandsMap.set("all", {
      data: opts.brands,
      expiresAt: now + CLIENT_CATALOG_TTL_MS,
    });
  }
}

export function getCachedCategoriesSync(): CategoryTree[] | null {
  if (cachedCategoriesEntry && cachedCategoriesEntry.expiresAt > Date.now()) {
    return cachedCategoriesEntry.data;
  }
  return null;
}

export function getCachedBrandsSync(featuredOnly = false): BrandSummary[] | null {
  const key = featuredOnly ? "featured" : "all";
  const hit = cachedBrandsMap.get(key);
  if (hit && hit.expiresAt > Date.now()) {
    return hit.data;
  }
  return null;
}

export const marketplaceService = {
  async getHomepage(): Promise<HomepageData> {
    const res = await apiClient.get<HomepageData>("/marketplace/homepage");
    primeMarketplaceCatalogCache({ categories: res.data.departments });
    return res.data;
  },

  async getCategories(forceRefresh = false): Promise<CategoryTree[]> {
    const now = Date.now();
    if (!forceRefresh && cachedCategoriesEntry && cachedCategoriesEntry.expiresAt > now) {
      return cachedCategoriesEntry.data;
    }
    if (!forceRefresh && inflightCategoriesPromise) {
      return inflightCategoriesPromise;
    }
    inflightCategoriesPromise = apiClient
      .get<CategoryTree[]>("/marketplace/categories")
      .then((res) => {
        cachedCategoriesEntry = {
          data: res.data,
          expiresAt: Date.now() + CLIENT_CATALOG_TTL_MS,
        };
        return res.data;
      })
      .finally(() => {
        inflightCategoriesPromise = null;
      });
    return inflightCategoriesPromise;
  },

  async getCategoryDetail(
    slug: string,
    params?: {
      brand?: string;
      coupon_type?: string;
      offer_format?: string;
      min_discount?: number;
      min_price?: number;
      max_price?: number;
      sort?: string;
      page?: number;
      page_size?: number;
    }
  ): Promise<CategoryDetail> {
    const res = await apiClient.get<CategoryDetail>(`/marketplace/categories/${slug}`, { params });
    return res.data;
  },

  async getBrands(featuredOnly = false, forceRefresh = false): Promise<BrandSummary[]> {
    const key = featuredOnly ? "featured" : "all";
    const now = Date.now();
    const cached = cachedBrandsMap.get(key);
    if (!forceRefresh && cached && cached.expiresAt > now) {
      return cached.data;
    }
    const inflight = inflightBrandsMap.get(key);
    if (!forceRefresh && inflight) {
      return inflight;
    }
    const promise = apiClient
      .get<BrandSummary[]>("/marketplace/brands", {
        params: featuredOnly ? { featured: true } : undefined,
      })
      .then((res) => {
        cachedBrandsMap.set(key, {
          data: res.data,
          expiresAt: Date.now() + CLIENT_CATALOG_TTL_MS,
        });
        return res.data;
      })
      .finally(() => {
        inflightBrandsMap.delete(key);
      });
    inflightBrandsMap.set(key, promise);
    return promise;
  },

  async getBrandDetail(
    slug: string,
    params?: {
      category?: string;
      coupon_type?: string;
      offer_format?: string;
      min_discount?: number;
      min_price?: number;
      max_price?: number;
      sort?: string;
      page?: number;
      page_size?: number;
    }
  ): Promise<BrandDetail> {
    const res = await apiClient.get<BrandDetail>(`/marketplace/brands/${slug}`, { params });
    return res.data;
  },

  async getProducts(params?: { brand_id?: number; category_id?: number }): Promise<CatalogProduct[]> {
    const res = await apiClient.get<CatalogProduct[]>("/marketplace/products", { params });
    return res.data;
  },

  async searchListings(params: ListingSearchParams): Promise<ListingSearchResponse> {
    const res = await apiClient.get<ListingSearchResponse>("/marketplace/listings", { params });
    return res.data;
  },

  async getSuggestions(q: string): Promise<SearchSuggestion[]> {
    const res = await apiClient.get<SearchSuggestion[]>("/marketplace/search/suggestions", {
      params: { q },
    });
    return res.data;
  },

  async getListingDetail(slug: string): Promise<ListingDetail> {
    const res = await apiClient.get<ListingDetail>(`/marketplace/listings/${slug}`);
    return res.data;
  },

  async getWishlist(): Promise<WishlistEntry[]> {
    const res = await apiClient.get<WishlistEntry[]>("/users/me/wishlist");
    return res.data;
  },

  async addToWishlist(listingId: number): Promise<WishlistEntry> {
    const res = await apiClient.post<WishlistEntry>(`/users/me/wishlist/${listingId}`);
    return res.data;
  },

  async removeFromWishlist(listingId: number): Promise<void> {
    await apiClient.delete(`/users/me/wishlist/${listingId}`);
  },

  async getNotifications(): Promise<NotificationsResponse> {
    const res = await apiClient.get<NotificationsResponse>("/users/me/notifications");
    return res.data;
  },

  async markNotificationsRead(): Promise<NotificationsResponse> {
    const res = await apiClient.post<NotificationsResponse>("/users/me/notifications/read");
    return res.data;
  },
};
