import React from "react";
import Link from "next/link";
import { CategoryIcon, getCategoryTint } from "./CategoryIcon";
import { CategorySummary } from "./marketplaceService";

interface CategoryCardProps {
  category?: CategorySummary;
  isViewAllTile?: boolean;
}

export function CategoryCard({ category, isViewAllTile = false }: CategoryCardProps) {
  const href = isViewAllTile ? "/categories" : `/categories/${category?.slug || ""}`;
  const label = isViewAllTile ? "All Categories" : category?.name || "Category";
  const tint = getCategoryTint(isViewAllTile ? "grid" : category?.icon_key);

  return (
    <Link
      href={href}
      className="group flex flex-col items-center justify-start gap-2 rounded-2xl bg-white border border-[#f1e5d8] hover:border-[#fed7aa] p-3 text-center shadow-2xs hover:shadow-sm transition-all min-w-[104px] shrink-0 xl:min-w-0"
    >
      <div
        className={`w-14 h-12 rounded-xl ${tint.bg} ${tint.color} flex items-center justify-center group-hover:scale-105 transition-transform`}
      >
        <CategoryIcon iconKey={isViewAllTile ? "grid" : category?.icon_key} className="w-6 h-6" />
      </div>
      <span className="text-[12px] font-semibold text-[#32190f] group-hover:text-[#e77a00] leading-snug line-clamp-2">
        {label}
      </span>
    </Link>
  );
}
