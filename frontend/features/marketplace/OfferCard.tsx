import React from "react";
import Image from "next/image";
import Link from "next/link";
import { formatMoney, formatOfferFormatLabel, ListingCard } from "./marketplaceService";

export function OfferCard({ offer }: { offer: ListingCard }) {
  const logoSrc = offer.brand.logo_url || "/couponmart-favicon.png";
  const formatLabel = formatOfferFormatLabel(offer.offer_format);

  return (
    <Link
      href={`/coupons/${offer.slug}`}
      className="group flex flex-col justify-between bg-white rounded-2xl border border-[#f1e5d8] hover:border-[#fed7aa] p-4 shadow-2xs hover:shadow-md transition-all"
    >
      <div>
        <div className="flex items-start justify-between gap-2">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-11 h-11 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] flex items-center justify-center overflow-hidden shrink-0 p-1">
              <Image
                src={logoSrc}
                alt={`${offer.brand.name} logo`}
                width={56}
                height={40}
                className="w-9 h-7 object-contain"
              />
            </div>
            <div className="min-w-0">
              <p className="text-[12px] font-bold text-[#7c6c62] truncate">{offer.brand.name}</p>
              <h3 className="text-[13.5px] font-extrabold text-[#32190f] group-hover:text-[#e77a00] leading-snug line-clamp-2 transition-colors">
                {offer.title}
              </h3>
            </div>
          </div>

          <div className="flex flex-col items-end gap-1 shrink-0">
            {offer.discount_label && (
              <span className="px-2 py-0.5 rounded-full bg-[#e77a00] text-white text-[10px] font-bold tracking-tight whitespace-nowrap">
                {offer.discount_label}
              </span>
            )}
          </div>
        </div>

        <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
          {offer.is_purchasable ? (
            <span className="px-2 py-0.5 rounded-full bg-[#f6ffed] border border-[#b7eb8f] text-[#237804] text-[10px] font-bold">
              {offer.available_quantity} Available
            </span>
          ) : (
            <span className="px-2 py-0.5 rounded-full bg-[#f5f5f5] border border-[#d9d9d9] text-[#595959] text-[10px] font-bold">
              Sold Out
            </span>
          )}
          <span className="px-2 py-0.5 rounded-full bg-[#fffcf8] border border-[#f1e5d8] text-[#7c6c62] text-[10px] font-semibold">
            {formatLabel}
          </span>
          {offer.min_purchase_amount && Number(offer.min_purchase_amount) > 0 && (
            <span className="px-2 py-0.5 rounded-full bg-[#fffcf8] border border-[#f1e5d8] text-[#7c6c62] text-[10px] font-semibold">
              Min spend {formatMoney(offer.min_purchase_amount, offer.currency)}
            </span>
          )}
        </div>

        <p className="mt-2 text-[12px] text-[#7c6c62] line-clamp-2 leading-relaxed">
          {offer.short_description}
        </p>
      </div>

      <div className="mt-3.5 pt-3 border-t border-[#f8efe5] flex items-center justify-between gap-2">
        <div className="flex items-baseline gap-1.5">
          <span className="text-[13.5px] font-extrabold text-[#e77a00]">
            From {formatMoney(offer.selling_price, offer.currency)}
          </span>
          {offer.face_value && Number(offer.face_value) > Number(offer.selling_price) && (
            <span className="text-[11.5px] text-[#88796f] line-through">
              {formatMoney(offer.face_value, offer.currency)}
            </span>
          )}
        </div>

        <span
          aria-hidden="true"
          className="w-7 h-7 rounded-full border border-[#f1e5d8] group-hover:border-[#e77a00] bg-[#fffcf8] group-hover:bg-[#e77a00] text-[#32190f] group-hover:text-white flex items-center justify-center transition-colors shrink-0"
        >
          <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.2} d="M9 5l7 7-7 7" />
          </svg>
        </span>
      </div>
    </Link>
  );
}
