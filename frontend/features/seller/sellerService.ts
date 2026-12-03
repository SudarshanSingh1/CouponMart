import { apiClient } from "@/services/api";
import { UserProfile } from "@/features/auth/authService";
import { BrandSummary, CategorySummary } from "@/features/marketplace/marketplaceService";

export interface SellerProfile {
  id: number;
  user_id: number;
  display_name: string;
  bio: string | null;
  seller_status: string;
  accepted_terms_at: string;
  created_at: string;
}

export interface SellerActivatePayload {
  display_name: string;
  bio?: string | null;
  accepted_seller_terms: boolean;
}

export interface SellerActivateResponse {
  message: string;
  seller_profile: SellerProfile;
  user: UserProfile;
  access_token: string;
  token_type: string;
  expires_in: number;
}

export interface SellerDashboardSummary {
  seller_profile: SellerProfile;
  total_listings: number;
  active_listings: number;
  draft_listings: number;
  pending_listings: number;
  paused_listings: number;
  sold_out_listings: number;
  showcase_listings?: number;
  total_available_units: number;
  total_reserved_units: number;
  total_sold_units: number;
  total_expired_units?: number;
  internal_available_units?: number;
  internal_reserved_units?: number;
  internal_sold_units?: number;
  internal_expired_units?: number;
  total_orders_count: number;
  listings_require_admin_approval: boolean;
}

export interface SellerListing {
  id: number;
  slug: string;
  title: string;
  short_description: string;
  coupon_type: string;
  offer_format?: string;
  is_sample_showcase?: boolean;
  inventory_mode?: "INTERNAL_ENTITLEMENT" | "REAL";
  eligible_for_conversion?: boolean;
  face_value: string | null;
  selling_price: string;
  min_purchase_amount?: string | null;
  discount_badge_text?: string | null;
  currency: string;
  starts_at?: string | null;
  expires_at: string;
  terms_and_conditions: string;
  usage_restrictions: string | null;
  redemption_instructions?: string | null;
  fulfillment_method?: string;
  is_transferable_declared: boolean;
  listing_status: string;
  available_quantity: number;
  reserved_quantity: number;
  sold_quantity: number;
  expired_quantity?: number;
  internal_available_quantity?: number;
  internal_reserved_quantity?: number;
  internal_sold_quantity?: number;
  internal_expired_quantity?: number;
  brand: BrandSummary;
  category: CategorySummary;
  published_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface SellerCreateListingPayload {
  category_id: number;
  brand_id: number;
  catalog_product_id?: number | null;
  title: string;
  short_description: string;
  coupon_type: "GIFT_CARD" | "DISCOUNT_CODE" | "SUBSCRIPTION_CODE" | "CASHBACK_VOUCHER";
  offer_format?: string;
  face_value?: number | null;
  selling_price: number;
  min_purchase_amount?: number | null;
  discount_badge_text?: string | null;
  starts_at?: string | null;
  expires_at: string;
  terms_and_conditions: string;
  usage_restrictions?: string | null;
  redemption_instructions?: string | null;
  fulfillment_method?: "ENCRYPTED_CODE_VAULT" | "PROMO_ENTITLEMENT";
  is_transferable_declared: boolean;
  supporting_image_url?: string | null;
  coupon_codes: string[];
  publish_immediately: boolean;
}

export interface SellerUpdateListingPayload {
  category_id?: number;
  brand_id?: number;
  catalog_product_id?: number | null;
  title?: string;
  short_description?: string;
  coupon_type?: "GIFT_CARD" | "DISCOUNT_CODE" | "SUBSCRIPTION_CODE" | "CASHBACK_VOUCHER";
  offer_format?: string;
  face_value?: number | null;
  selling_price?: number;
  min_purchase_amount?: number | null;
  discount_badge_text?: string | null;
  starts_at?: string | null;
  expires_at?: string;
  terms_and_conditions?: string;
  usage_restrictions?: string | null;
  redemption_instructions?: string | null;
  fulfillment_method?: "ENCRYPTED_CODE_VAULT" | "PROMO_ENTITLEMENT";
  is_transferable_declared?: boolean;
  listing_status?: "DRAFT" | "ACTIVE" | "PAUSED" | "ARCHIVED";
}

export interface SellerConvertListingPayload {
  is_transferable_declared: boolean;
  redemption_instructions?: string | null;
  min_purchase_amount?: number | null;
  publish_immediately?: boolean;
}

export interface SellerInventoryUnit {
  id: number;
  code_hint: string;
  inventory_mode?: "INTERNAL_ENTITLEMENT" | "REAL";
  inventory_status: string;
  effective_status?: string;
  order_item_id: number | null;
  expires_at?: string | null;
  created_at: string;
}

export interface SellerCsvPreviewRow {
  row_number: number;
  code_hint: string;
  expires_at: string | null;
  status: "VALID" | "INVALID";
  error_code: string | null;
  error_message: string | null;
}

export interface SellerCsvPreview {
  listing_id: number;
  total_rows: number;
  valid_count: number;
  invalid_count: number;
  duplicate_count: number;
  expired_count: number;
  missing_code_count: number;
  confirm_eligible: boolean;
  rows: SellerCsvPreviewRow[];
}

export interface SellerCsvConfirmResponse {
  listing: SellerListing;
  imported_count: number;
  converted_to_purchasable: boolean;
}

export interface SellerOrderLine {
  order_id: number;
  order_number: string;
  order_status: string;
  payment_status: string;
  listing_id: number;
  listing_title: string;
  brand_name: string;
  quantity: number;
  unit_price: string;
  line_total: string;
  created_at: string;
}

export const sellerService = {
  async getStatus(): Promise<SellerProfile | null> {
    const res = await apiClient.get<SellerProfile | null>("/seller/status");
    return res.data;
  },

  async activate(payload: SellerActivatePayload): Promise<SellerActivateResponse> {
    const res = await apiClient.post<SellerActivateResponse>("/seller/activate", payload);
    return res.data;
  },

  async updateProfile(payload: { display_name?: string; bio?: string | null }): Promise<SellerProfile> {
    const res = await apiClient.patch<SellerProfile>("/seller/profile", payload);
    return res.data;
  },

  async getDashboard(): Promise<SellerDashboardSummary> {
    const res = await apiClient.get<SellerDashboardSummary>("/seller/dashboard");
    return res.data;
  },

  async getListings(includeShowcase = false): Promise<SellerListing[]> {
    const res = await apiClient.get<SellerListing[]>("/seller/listings", {
      params: { include_showcase: includeShowcase },
    });
    return res.data;
  },

  async createListing(payload: SellerCreateListingPayload): Promise<SellerListing> {
    const res = await apiClient.post<SellerListing>("/seller/listings", payload);
    return res.data;
  },

  async updateListing(listingId: number, payload: SellerUpdateListingPayload): Promise<SellerListing> {
    const res = await apiClient.patch<SellerListing>(`/seller/listings/${listingId}`, payload);
    return res.data;
  },

  async getListingInventory(listingId: number): Promise<SellerInventoryUnit[]> {
    const res = await apiClient.get<SellerInventoryUnit[]>(`/seller/listings/${listingId}/inventory`);
    return res.data;
  },

  async downloadCsvTemplate(): Promise<Blob> {
    const res = await apiClient.get<Blob>("/seller/inventory/csv-template", {
      responseType: "blob",
    });
    return res.data;
  },

  async previewCsvInventory(
    listingId: number,
    payload: { file?: File | null; csvContent?: string }
  ): Promise<SellerCsvPreview> {
    if (payload.file) {
      const formData = new FormData();
      formData.append("file", payload.file);
      const res = await apiClient.post<SellerCsvPreview>(
        `/seller/listings/${listingId}/inventory/csv-preview`,
        formData
      );
      return res.data;
    }
    const res = await apiClient.post<SellerCsvPreview>(
      `/seller/listings/${listingId}/inventory/csv-preview`,
      { csv_content: payload.csvContent || "" }
    );
    return res.data;
  },

  async confirmCsvInventory(
    listingId: number,
    payload: {
      file?: File | null;
      csvContent?: string;
      convertAndPublish?: boolean;
      isTransferableDeclared?: boolean;
    }
  ): Promise<SellerCsvConfirmResponse> {
    if (payload.file) {
      const formData = new FormData();
      formData.append("file", payload.file);
      if (payload.convertAndPublish) formData.append("convert_and_publish", "true");
      if (payload.isTransferableDeclared !== undefined) {
        formData.append("is_transferable_declared", payload.isTransferableDeclared ? "true" : "false");
      }
      const res = await apiClient.post<SellerCsvConfirmResponse>(
        `/seller/listings/${listingId}/inventory/csv-confirm`,
        formData
      );
      return res.data;
    }
    const res = await apiClient.post<SellerCsvConfirmResponse>(
      `/seller/listings/${listingId}/inventory/csv-confirm`,
      {
        csv_content: payload.csvContent || "",
        convert_and_publish: Boolean(payload.convertAndPublish),
        is_transferable_declared: payload.isTransferableDeclared,
      }
    );
    return res.data;
  },

  async convertToPurchasable(
    listingId: number,
    payload: SellerConvertListingPayload
  ): Promise<SellerListing> {
    const res = await apiClient.post<SellerListing>(
      `/seller/listings/${listingId}/convert-to-purchasable`,
      payload
    );
    return res.data;
  },

  async getOrders(): Promise<SellerOrderLine[]> {
    const res = await apiClient.get<SellerOrderLine[]>("/seller/orders");
    return res.data;
  },
};
