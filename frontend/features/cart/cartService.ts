import { apiClient } from "@/services/api";
import { BrandSummary, CategorySummary } from "@/features/marketplace/marketplaceService";

export interface CartItem {
  id: number;
  listing_id: number;
  listing_slug: string;
  title: string;
  coupon_type: string;
  face_value: string | null;
  unit_price: string;
  line_total: string;
  currency: string;
  quantity: number;
  available_quantity: number;
  availability_status: "AVAILABLE" | "LOW_STOCK" | "UNAVAILABLE" | "PRICE_CHANGED";
  price_changed: boolean;
  brand: BrandSummary;
  category: CategorySummary;
  seller_display_name: string;
  expires_at: string;
}

export interface CartResponse {
  id: string | null;
  cart_scope: "GUEST" | "USER";
  item_count: number;
  total_quantity: number;
  subtotal_amount: string;
  currency: string;
  items: CartItem[];
  notices: string[];
}

export interface CartMergeResponse {
  cart: CartResponse;
  merged_items_count: number;
  warnings: string[];
}

export interface PaymentRecord {
  id: number;
  user_id?: number | null;
  provider: string;
  provider_order_id: string | null;
  provider_payment_id: string | null;
  provider_signature_verified: boolean;
  payment_status: string;
  amount: string;
  amount_subunits: number;
  currency: string;
  status_reason: string | null;
  failure_code: string | null;
  failure_description: string | null;
  verified_at: string | null;
  captured_at?: string | null;
  created_at: string;
}

export interface OrderItem {
  id: number;
  listing_id: number;
  listing_title_snapshot: string;
  brand_name_snapshot: string;
  quantity: number;
  unit_price: string;
  line_total: string;
  listing_slug: string | null;
}

export interface OrderResponse {
  id: number;
  order_number: string;
  order_status: string;
  currency: string;
  subtotal_amount: string;
  platform_fee_amount: string;
  total_amount: string;
  notes: string | null;
  reservation_expires_at: string | null;
  paid_at: string | null;
  celebration_seen_at: string | null;
  celebration_completed_at: string | null;
  celebration_eligible: boolean;
  created_at: string;
  items: OrderItem[];
  payment_records: PaymentRecord[];
}

export interface PromoEntitlement {
  id: number;
  listing_id: number;
  title: string;
  benefit_summary: string;
  code_hint: string;
  entitlement_code: string | null;
  entitlement_status: "ISSUED" | "REDEEMED" | "EXPIRED" | "CANCELLED";
  min_purchase_amount: string | null;
  expires_at: string;
  issued_at: string;
  redeemed_at: string | null;
  redemption_receipt_code: string | null;
  redemption_order_reference: string | null;
}

export interface BuyerCouponEntry {
  order_id: number;
  order_number: string;
  order_status: string;
  payment_status: string;
  fulfillment_method: "ENCRYPTED_CODE_VAULT" | "PROMO_ENTITLEMENT";
  listing_title: string;
  brand_name: string;
  offer_format?: string | null;
  min_purchase_amount?: string | null;
  expires_at?: string | null;
  redemption_instructions?: string | null;
  quantity: number;
  unit_price: string;
  code_release_status: string;
  revealed_codes: string[];
  entitlements: PromoEntitlement[];
  created_at: string;
}

export interface PaymentConfig {
  provider: string;
  configured: boolean;
  webhook_configured: boolean;
  currency: string;
  key_id: string | null;
  reservation_timeout_minutes: number;
}

export interface RazorpayCheckoutOrderResponse {
  order: OrderResponse;
  razorpay_key_id: string;
  razorpay_order_id: string;
  amount: string;
  amount_subunits: number;
  currency: string;
  receipt: string;
  prefill_name: string;
  prefill_email: string;
  description: string;
}

export const cartService = {
  async getCart(): Promise<CartResponse> {
    const res = await apiClient.get<CartResponse>("/cart");
    return res.data;
  },

  async addItem(listingId: number, quantity = 1): Promise<CartResponse> {
    const res = await apiClient.post<CartResponse>("/cart/items", {
      listing_id: listingId,
      quantity,
    });
    return res.data;
  },

  async updateItem(itemId: number, quantity: number): Promise<CartResponse> {
    const res = await apiClient.patch<CartResponse>(`/cart/items/${itemId}`, { quantity });
    return res.data;
  },

  async removeItem(itemId: number): Promise<CartResponse> {
    const res = await apiClient.delete<CartResponse>(`/cart/items/${itemId}`);
    return res.data;
  },

  async mergeGuestCart(): Promise<CartMergeResponse> {
    const res = await apiClient.post<CartMergeResponse>("/cart/merge", {});
    return res.data;
  },

  async getPaymentConfig(): Promise<PaymentConfig> {
    const res = await apiClient.get<PaymentConfig>("/payments/config");
    return res.data;
  },

  async createRazorpayOrder(payload: {
    idempotency_key: string;
    order_id?: number;
    notes?: string | null;
  }): Promise<RazorpayCheckoutOrderResponse> {
    const res = await apiClient.post<RazorpayCheckoutOrderResponse>(
      "/payments/razorpay/create-order",
      {
        idempotency_key: payload.idempotency_key,
        order_id: payload.order_id ?? null,
        notes: payload.notes ?? null,
      },
    );
    return res.data;
  },

  async verifyRazorpayPayment(payload: {
    order_id: number;
    razorpay_order_id: string;
    razorpay_payment_id: string;
    razorpay_signature: string;
  }): Promise<OrderResponse> {
    const res = await apiClient.post<OrderResponse>("/payments/razorpay/verify", payload);
    return res.data;
  },

  async recordRazorpayFailure(payload: {
    order_id: number;
    razorpay_order_id?: string | null;
    razorpay_payment_id?: string | null;
    error_code?: string | null;
    error_description?: string | null;
    cancelled_by_user?: boolean;
  }): Promise<OrderResponse> {
    const res = await apiClient.post<OrderResponse>("/payments/razorpay/fail", payload);
    return res.data;
  },

  async listOrders(): Promise<OrderResponse[]> {
    const res = await apiClient.get<OrderResponse[]>("/orders");
    return res.data;
  },

  async getOrder(orderId: number): Promise<OrderResponse> {
    const res = await apiClient.get<OrderResponse>(`/orders/${orderId}`);
    return res.data;
  },

  async acknowledgeCelebration(
    orderId: number,
    phase: "started" | "completed" = "started",
  ): Promise<OrderResponse> {
    const res = await apiClient.post<OrderResponse>(
      `/orders/${orderId}/celebration/acknowledge`,
      { phase },
    );
    return res.data;
  },

  async cancelOrder(orderId: number): Promise<OrderResponse> {
    const res = await apiClient.post<OrderResponse>(`/orders/${orderId}/cancel`, {});
    return res.data;
  },

  async listMyCoupons(orderId?: number): Promise<BuyerCouponEntry[]> {
    const res = await apiClient.get<BuyerCouponEntry[]>("/users/me/coupons", {
      params: orderId ? { order_id: orderId } : undefined,
    });
    return res.data;
  },

  async redeemEntitlement(
    entitlementId: number,
    payload: { purchase_amount?: number | null; reference?: string | null }
  ): Promise<PromoEntitlement> {
    const res = await apiClient.post<PromoEntitlement>(
      `/users/me/entitlements/${entitlementId}/redeem`,
      payload
    );
    return res.data;
  },
};
