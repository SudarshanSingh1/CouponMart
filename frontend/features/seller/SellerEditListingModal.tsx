"use client";

import React, { useEffect, useMemo, useState } from "react";
import { Button } from "@/components/ui/Button";
import { extractApiError } from "@/features/auth/authService";
import {
  BrandSummary,
  CatalogProduct,
  OFFER_FORMAT_OPTIONS,
} from "@/features/marketplace/marketplaceService";
import {
  SellerListing,
  SellerUpdateListingPayload,
  sellerService,
} from "./sellerService";

interface SellerEditListingModalProps {
  listing: SellerListing;
  categories: { id: number; label: string }[];
  brands: BrandSummary[];
  products: CatalogProduct[];
  onClose: () => void;
  onSaved: (updated: SellerListing) => Promise<void> | void;
}

function toDateInputValue(iso: string | null | undefined): string {
  if (!iso) return "";
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return "";
  return dt.toISOString().slice(0, 10);
}

export function SellerEditListingModal({
  listing,
  categories,
  brands,
  products,
  onClose,
  onSaved,
}: SellerEditListingModalProps) {
  const [title, setTitle] = useState(listing.title);
  const [shortDesc, setShortDesc] = useState(listing.short_description);
  const [categoryId, setCategoryId] = useState(listing.category.id);
  const [brandId, setBrandId] = useState(listing.brand.id);
  const [catalogProductId, setCatalogProductId] = useState<string>("");
  const [couponType, setCouponType] = useState<
    "GIFT_CARD" | "DISCOUNT_CODE" | "SUBSCRIPTION_CODE" | "CASHBACK_VOUCHER"
  >(
    (listing.coupon_type as
      | "GIFT_CARD"
      | "DISCOUNT_CODE"
      | "SUBSCRIPTION_CODE"
      | "CASHBACK_VOUCHER") || "GIFT_CARD"
  );
  const [offerFormat, setOfferFormat] = useState(
    listing.offer_format || "FIXED_VALUE_COUPON"
  );
  const [faceValue, setFaceValue] = useState(listing.face_value || "");
  const [sellingPrice, setSellingPrice] = useState(listing.selling_price || "");
  const [minPurchaseAmount, setMinPurchaseAmount] = useState(
    listing.min_purchase_amount || ""
  );
  const [discountBadgeText, setDiscountBadgeText] = useState(
    listing.discount_badge_text || ""
  );
  const [startsAtDate, setStartsAtDate] = useState(toDateInputValue(listing.starts_at));
  const [expiresAtDate, setExpiresAtDate] = useState(toDateInputValue(listing.expires_at));
  const [terms, setTerms] = useState(listing.terms_and_conditions);
  const [restrictions, setRestrictions] = useState(listing.usage_restrictions || "");
  const [redemptionInstructions, setRedemptionInstructions] = useState(
    listing.redemption_instructions || ""
  );
  const [fulfillmentMethod, setFulfillmentMethod] = useState<
    "ENCRYPTED_CODE_VAULT" | "PROMO_ENTITLEMENT"
  >(
    listing.fulfillment_method === "PROMO_ENTITLEMENT"
      ? "PROMO_ENTITLEMENT"
      : "ENCRYPTED_CODE_VAULT"
  );
  const [transferableDeclared, setTransferableDeclared] = useState(
    Boolean(listing.is_transferable_declared)
  );
  const [saving, setSaving] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose]);

  const brandProducts = useMemo(
    () => products.filter((p) => p.brand_id === brandId),
    [products, brandId]
  );

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (saving) return;
    setErrorMsg(null);

    const parsedSell = Number(sellingPrice);
    if (!Number.isFinite(parsedSell) || parsedSell <= 0) {
      setErrorMsg("Selling price must be greater than zero.");
      return;
    }
    const parsedFace = faceValue.trim() ? Number(faceValue) : null;
    if (parsedFace !== null && (!Number.isFinite(parsedFace) || parsedFace < parsedSell)) {
      setErrorMsg("Face value cannot be lower than selling price.");
      return;
    }
    const parsedMinPurchase = minPurchaseAmount.trim() ? Number(minPurchaseAmount) : null;
    if (parsedMinPurchase !== null && (!Number.isFinite(parsedMinPurchase) || parsedMinPurchase < 0)) {
      setErrorMsg("Minimum purchase amount cannot be negative.");
      return;
    }
    if (!expiresAtDate) {
      setErrorMsg("Select a valid future expiry date.");
      return;
    }

    const payload: SellerUpdateListingPayload = {
      title: title.trim(),
      short_description: shortDesc.trim(),
      category_id: categoryId,
      brand_id: brandId,
      coupon_type: couponType,
      offer_format: offerFormat,
      face_value: parsedFace,
      selling_price: parsedSell,
      min_purchase_amount: parsedMinPurchase,
      discount_badge_text: discountBadgeText.trim() || null,
      starts_at: startsAtDate ? new Date(`${startsAtDate}T00:00:00Z`).toISOString() : null,
      expires_at: new Date(`${expiresAtDate}T23:59:59Z`).toISOString(),
      terms_and_conditions: terms.trim(),
      usage_restrictions: restrictions.trim() || null,
      redemption_instructions: redemptionInstructions.trim() || null,
      fulfillment_method: fulfillmentMethod,
      is_transferable_declared: transferableDeclared,
    };

    if (catalogProductId) {
      payload.catalog_product_id = Number(catalogProductId);
    }

    setSaving(true);
    try {
      const updated = await sellerService.updateListing(listing.id, payload);
      await onSaved(updated);
      onClose();
    } catch (err: unknown) {
      const parsed = extractApiError(err, "Unable to save listing updates.");
      setErrorMsg(parsed.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="edit-listing-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-3 sm:p-6 overflow-y-auto"
    >
      <div className="bg-white rounded-3xl border border-[#f1e5d8] shadow-xl w-full max-w-2xl max-h-[90vh] overflow-y-auto p-5 sm:p-6 space-y-4">
        <div className="flex items-start justify-between gap-3 border-b border-[#f8efe5] pb-3">
          <div>
            <h2 id="edit-listing-title" className="text-lg font-extrabold text-[#32190f]">
              Edit Offer Metadata
            </h2>
            <p className="text-xs text-[#7c6c62] mt-0.5">
              {listing.is_sample_showcase
                ? "Promotional entitlement offer metadata. Upload merchant codes in Inventory before converting."
                : "Verified seller listing metadata."}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close edit dialog"
            className="px-3 py-1 rounded-full border border-[#f1e5d8] text-xs font-bold text-[#7c6c62] hover:bg-[#fff7ed]"
          >
            Close
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3.5 text-xs">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label htmlFor="edit-cat" className="block font-bold mb-1">
                Category / Subcategory
              </label>
              <select
                id="edit-cat"
                value={categoryId}
                onChange={(e) => setCategoryId(Number(e.target.value))}
                className="w-full px-3 py-2 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] font-semibold"
              >
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="edit-brand" className="block font-bold mb-1">
                Brand
              </label>
              <select
                id="edit-brand"
                value={brandId}
                onChange={(e) => {
                  setBrandId(Number(e.target.value));
                  setCatalogProductId("");
                }}
                className="w-full px-3 py-2 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] font-semibold"
              >
                {brands.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label htmlFor="edit-prod" className="block font-bold mb-1">
                Catalog Product (Optional)
              </label>
              <select
                id="edit-prod"
                value={catalogProductId}
                onChange={(e) => setCatalogProductId(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-[#f1e5d8] bg-[#fffcf8]"
              >
                <option value="">Keep current / None</option>
                {brandProducts.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="edit-format" className="block font-bold mb-1">
                Offer Format
              </label>
              <select
                id="edit-format"
                value={offerFormat}
                onChange={(e) => setOfferFormat(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] font-semibold"
              >
                {OFFER_FORMAT_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label htmlFor="edit-type" className="block font-bold mb-1">
                Coupon Type
              </label>
              <select
                id="edit-type"
                value={couponType}
                onChange={(e) =>
                  setCouponType(
                    e.target.value as
                      | "GIFT_CARD"
                      | "DISCOUNT_CODE"
                      | "SUBSCRIPTION_CODE"
                      | "CASHBACK_VOUCHER"
                  )
                }
                className="w-full px-3 py-2 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] font-semibold"
              >
                <option value="GIFT_CARD">Gift Card</option>
                <option value="DISCOUNT_CODE">Discount Code</option>
                <option value="SUBSCRIPTION_CODE">Subscription Code</option>
                <option value="CASHBACK_VOUCHER">Cashback Voucher</option>
              </select>
            </div>
            <div>
              <label htmlFor="edit-badge" className="block font-bold mb-1">
                Discount Badge Label (Optional)
              </label>
              <input
                id="edit-badge"
                type="text"
                maxLength={48}
                value={discountBadgeText}
                onChange={(e) => setDiscountBadgeText(e.target.value)}
                placeholder="Flat Rs 500 Off / 20% Off"
                className="w-full px-3 py-2 rounded-xl border border-[#f1e5d8]"
              />
            </div>
          </div>

          <div>
            <label htmlFor="edit-title" className="block font-bold mb-1">
              Listing Title
            </label>
            <input
              id="edit-title"
              type="text"
              required
              minLength={4}
              maxLength={160}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-[#f1e5d8]"
            />
          </div>

          <div>
            <label htmlFor="edit-desc" className="block font-bold mb-1">
              Short Description
            </label>
            <input
              id="edit-desc"
              type="text"
              required
              minLength={10}
              maxLength={300}
              value={shortDesc}
              onChange={(e) => setShortDesc(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-[#f1e5d8]"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label htmlFor="edit-face" className="block font-bold mb-1">
                Face Value (INR)
              </label>
              <input
                id="edit-face"
                type="number"
                min={1}
                step="0.01"
                value={faceValue}
                onChange={(e) => setFaceValue(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-[#f1e5d8]"
              />
            </div>
            <div>
              <label htmlFor="edit-price" className="block font-bold mb-1">
                Selling Price (INR)
              </label>
              <input
                id="edit-price"
                type="number"
                required
                min={1}
                step="0.01"
                value={sellingPrice}
                onChange={(e) => setSellingPrice(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-[#f1e5d8]"
              />
            </div>
            <div>
              <label htmlFor="edit-minspend" className="block font-bold mb-1">
                Min Spend (INR)
              </label>
              <input
                id="edit-minspend"
                type="number"
                min={0}
                step="0.01"
                value={minPurchaseAmount}
                onChange={(e) => setMinPurchaseAmount(e.target.value)}
                placeholder="Optional"
                className="w-full px-3 py-2 rounded-xl border border-[#f1e5d8]"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label htmlFor="edit-start" className="block font-bold mb-1">
                Starts At (Optional)
              </label>
              <input
                id="edit-start"
                type="date"
                value={startsAtDate}
                onChange={(e) => setStartsAtDate(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-[#f1e5d8]"
              />
            </div>
            <div>
              <label htmlFor="edit-exp" className="block font-bold mb-1">
                Expires At
              </label>
              <input
                id="edit-exp"
                type="date"
                required
                value={expiresAtDate}
                onChange={(e) => setExpiresAtDate(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-[#f1e5d8]"
              />
            </div>
            <div>
              <label htmlFor="edit-fulfill" className="block font-bold mb-1">
                Fulfillment Method
              </label>
              <select
                id="edit-fulfill"
                value={fulfillmentMethod}
                onChange={(e) =>
                  setFulfillmentMethod(
                    e.target.value as "ENCRYPTED_CODE_VAULT" | "PROMO_ENTITLEMENT"
                  )
                }
                className="w-full px-3 py-2 rounded-xl border border-[#f1e5d8] bg-[#fffcf8]"
              >
                <option value="ENCRYPTED_CODE_VAULT">Encrypted Code Vault</option>
                <option value="PROMO_ENTITLEMENT">Promo Entitlement</option>
              </select>
            </div>
          </div>

          <div>
            <label htmlFor="edit-redeem" className="block font-bold mb-1">
              Buyer Redemption Instructions (Released Only After Payment)
            </label>
            <textarea
              id="edit-redeem"
              rows={2}
              value={redemptionInstructions}
              onChange={(e) => setRedemptionInstructions(e.target.value)}
              placeholder="Step-by-step instructions unlocked for verified buyers after Razorpay capture..."
              className="w-full px-3 py-2 rounded-xl border border-[#f1e5d8]"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label htmlFor="edit-terms" className="block font-bold mb-1">
                Terms &amp; Conditions
              </label>
              <textarea
                id="edit-terms"
                required
                minLength={10}
                rows={3}
                value={terms}
                onChange={(e) => setTerms(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-[#f1e5d8]"
              />
            </div>
            <div>
              <label htmlFor="edit-rest" className="block font-bold mb-1">
                Usage Restrictions
              </label>
              <textarea
                id="edit-rest"
                rows={3}
                value={restrictions}
                onChange={(e) => setRestrictions(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-[#f1e5d8]"
              />
            </div>
          </div>

          <label className="flex items-start gap-2 cursor-pointer pt-1">
            <input
              type="checkbox"
              checked={transferableDeclared}
              onChange={(e) => setTransferableDeclared(e.target.checked)}
              className="mt-0.5 rounded border-[#d9c7b6] text-[#e77a00]"
            />
            <span>
              I declare any coupon codes uploaded under this listing are authentic and transferable.
            </span>
          </label>

          {errorMsg && (
            <p role="alert" className="text-xs font-semibold text-red-600">
              {errorMsg}
            </p>
          )}

          <div className="flex justify-end gap-2 pt-2 border-t border-[#f8efe5]">
            <Button type="button" variant="secondary" size="sm" onClick={onClose}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" size="sm" disabled={saving}>
              {saving ? "Saving..." : "Save Changes"}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
