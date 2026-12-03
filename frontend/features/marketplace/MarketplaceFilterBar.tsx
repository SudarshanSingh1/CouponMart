"use client";

import React, { useId } from "react";
import {
  BrandSummary,
  CategoryTree,
  ListingSearchParams,
  OFFER_FORMAT_OPTIONS,
} from "./marketplaceService";

export interface FilterValues {
  category?: string;
  brand?: string;
  coupon_type?: string;
  offer_format?: string;
  min_discount?: string;
  max_price?: string;
  sort: NonNullable<ListingSearchParams["sort"]>;
  page_size: number;
}

interface MarketplaceFilterBarProps {
  values: FilterValues;
  categories?: CategoryTree[];
  brands?: BrandSummary[];
  showCategoryFilter?: boolean;
  showBrandFilter?: boolean;
  hasExtraActiveFilter?: boolean;
  totalCount?: number;
  resultLabel?: string;
  onChange: (updates: Partial<FilterValues>) => void;
  onReset: () => void;
}

export function MarketplaceFilterBar({
  values,
  categories = [],
  brands = [],
  showCategoryFilter = true,
  showBrandFilter = true,
  hasExtraActiveFilter = false,
  totalCount,
  resultLabel,
  onChange,
  onReset,
}: MarketplaceFilterBarProps) {
  const baseId = useId();
  const hasAnyFilter = Boolean(
    hasExtraActiveFilter ||
      values.category ||
      values.brand ||
      values.coupon_type ||
      values.offer_format ||
      values.min_discount ||
      values.max_price ||
      values.sort !== "newest" ||
      values.page_size !== 12
  );

  return (
    <search aria-label="Filter and sort offers" className="bg-white rounded-2xl border border-[#f1e5d8] p-4 shadow-2xs space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-[#f8efe5]">
        <p aria-live="polite" className="text-xs font-bold text-[#32190f]">
          {typeof totalCount === "number"
            ? `${totalCount} ${totalCount === 1 ? "offer" : "offers"} ${resultLabel || "matched"}`
            : "Refine Marketplace Offers"}
        </p>

        {hasAnyFilter && (
          <button
            type="button"
            onClick={onReset}
            className="px-3 py-1 rounded-lg text-xs font-bold text-[#e77a00] hover:bg-[#fff7ed] transition-colors"
          >
            Clear Filters
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-3 xl:grid-cols-6 gap-2.5">
        {showCategoryFilter && (
          <div className="flex flex-col gap-1">
            <label htmlFor={`${baseId}-cat`} className="text-[11px] font-bold text-[#88796f] uppercase">
              Category
            </label>
            <select
              id={`${baseId}-cat`}
              value={values.category || ""}
              onChange={(e) => onChange({ category: e.target.value })}
              className="min-h-[38px] px-2.5 py-1.5 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] text-xs font-semibold text-[#32190f]"
            >
              <option value="">All Categories</option>
              {categories.map((cat) => (
                <React.Fragment key={cat.id}>
                  <option value={cat.slug}>{cat.name}</option>
                  {cat.children.map((sub) => (
                    <option key={sub.id} value={sub.slug}>
                      {"\u00A0\u00A0"}↳ {sub.name}
                    </option>
                  ))}
                </React.Fragment>
              ))}
            </select>
          </div>
        )}

        {showBrandFilter && (
          <div className="flex flex-col gap-1">
            <label htmlFor={`${baseId}-brand`} className="text-[11px] font-bold text-[#88796f] uppercase">
              Brand
            </label>
            <select
              id={`${baseId}-brand`}
              value={values.brand || ""}
              onChange={(e) => onChange({ brand: e.target.value })}
              className="min-h-[38px] px-2.5 py-1.5 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] text-xs font-semibold text-[#32190f]"
            >
              <option value="">All Brands</option>
              {brands.map((b) => (
                <option key={b.id} value={b.slug}>
                  {b.name}
                </option>
              ))}
            </select>
          </div>
        )}

        <div className="flex flex-col gap-1">
          <label htmlFor={`${baseId}-type`} className="text-[11px] font-bold text-[#88796f] uppercase">
            Coupon Type
          </label>
          <select
            id={`${baseId}-type`}
            value={values.coupon_type || ""}
            onChange={(e) => onChange({ coupon_type: e.target.value })}
            className="min-h-[38px] px-2.5 py-1.5 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] text-xs font-semibold text-[#32190f]"
          >
            <option value="">All Coupon Types</option>
            <option value="GIFT_CARD">Gift Card</option>
            <option value="DISCOUNT_CODE">Discount Code</option>
            <option value="SUBSCRIPTION_CODE">Subscription Code</option>
            <option value="CASHBACK_VOUCHER">Cashback Voucher</option>
          </select>
        </div>

        <div className="flex flex-col gap-1">
          <label htmlFor={`${baseId}-format`} className="text-[11px] font-bold text-[#88796f] uppercase">
            Offer Format
          </label>
          <select
            id={`${baseId}-format`}
            value={values.offer_format || ""}
            onChange={(e) => onChange({ offer_format: e.target.value })}
            className="min-h-[38px] px-2.5 py-1.5 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] text-xs font-semibold text-[#32190f]"
          >
            <option value="">All Offer Formats</option>
            {OFFER_FORMAT_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        <div className="flex flex-col gap-1">
          <label htmlFor={`${baseId}-disc`} className="text-[11px] font-bold text-[#88796f] uppercase">
            Minimum Discount
          </label>
          <select
            id={`${baseId}-disc`}
            value={values.min_discount || ""}
            onChange={(e) => onChange({ min_discount: e.target.value })}
            className="min-h-[38px] px-2.5 py-1.5 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] text-xs font-semibold text-[#32190f]"
          >
            <option value="">Any Discount</option>
            <option value="10">10% Off or more</option>
            <option value="20">20% Off or more</option>
            <option value="30">30% Off or more</option>
            <option value="40">40% Off or more</option>
            <option value="50">50% Off or more</option>
          </select>
        </div>

        <div className="flex flex-col gap-1">
          <label htmlFor={`${baseId}-price`} className="text-[11px] font-bold text-[#88796f] uppercase">
            Price Ceiling
          </label>
          <select
            id={`${baseId}-price`}
            value={values.max_price || ""}
            onChange={(e) => onChange({ max_price: e.target.value })}
            className="min-h-[38px] px-2.5 py-1.5 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] text-xs font-semibold text-[#32190f]"
          >
            <option value="">Any Price</option>
            <option value="300">Under ₹300</option>
            <option value="500">Under ₹500</option>
            <option value="1000">Under ₹1,000</option>
            <option value="2500">Under ₹2,500</option>
          </select>
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-end gap-3 pt-1">
        <div className="flex items-center gap-2">
          <label htmlFor={`${baseId}-sort`} className="text-xs font-bold text-[#7c6c62]">
            Sort by:
          </label>
          <select
            id={`${baseId}-sort`}
            value={values.sort}
            onChange={(e) =>
              onChange({ sort: e.target.value as NonNullable<ListingSearchParams["sort"]> })
            }
            className="min-h-[36px] px-2.5 py-1 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] text-xs font-semibold text-[#32190f]"
          >
            <option value="newest">Newest First</option>
            <option value="discount_desc">Highest Savings</option>
            <option value="price_asc">Price: Low to High</option>
            <option value="price_desc">Price: High to Low</option>
            <option value="expiring_soon">Expiring Soon</option>
          </select>
        </div>

        <div className="flex items-center gap-2">
          <label htmlFor={`${baseId}-size`} className="text-xs font-bold text-[#7c6c62]">
            Per page:
          </label>
          <select
            id={`${baseId}-size`}
            value={values.page_size}
            onChange={(e) => onChange({ page_size: Number(e.target.value) || 12 })}
            className="min-h-[36px] px-2.5 py-1 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] text-xs font-semibold text-[#32190f]"
          >
            <option value={12}>12</option>
            <option value={24}>24</option>
            <option value={36}>36</option>
          </select>
        </div>
      </div>
    </search>
  );
}
