import React from "react";
import Image from "next/image";
import Link from "next/link";
import { BrandSummary } from "./marketplaceService";

interface BrandCardProps {
  brand?: BrandSummary;
  isMoreTile?: boolean;
}

export function BrandCard({ brand, isMoreTile = false }: BrandCardProps) {
  if (isMoreTile) {
    return (
      <Link
        href="/brands"
        className="group flex flex-col items-center justify-center gap-1.5 rounded-2xl bg-white border border-[#f1e5d8] hover:border-[#fed7aa] p-3 text-center shadow-2xs hover:shadow-sm transition-all min-w-[96px] shrink-0 xl:min-w-0 h-[92px]"
      >
        <span className="text-lg font-extrabold text-[#32190f] tracking-widest">•••</span>
        <span className="text-[12px] font-semibold text-[#7c6c62] group-hover:text-[#e77a00]">
          More Brands
        </span>
      </Link>
    );
  }

  const href = `/brands/${brand?.slug || ""}`;
  return (
    <Link
      href={href}
      className="group flex flex-col items-center justify-center gap-1.5 rounded-2xl bg-white border border-[#f1e5d8] hover:border-[#fed7aa] p-3 text-center shadow-2xs hover:shadow-sm transition-all min-w-[96px] shrink-0 xl:min-w-0 h-[92px]"
    >
      <div className="w-14 h-9 flex items-center justify-center">
        <Image
          src={brand?.logo_url || "/couponmart-favicon.png"}
          alt={`${brand?.name || "Brand"} logo`}
          width={64}
          height={44}
          className="max-h-9 w-auto object-contain group-hover:scale-105 transition-transform"
        />
      </div>
      <span className="text-[12px] font-semibold text-[#32190f] group-hover:text-[#e77a00] truncate max-w-full">
        {brand?.name}
      </span>
    </Link>
  );
}
