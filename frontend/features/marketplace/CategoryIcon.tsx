import React from "react";

const TINT_BY_ICON: Record<string, { bg: string; color: string }> = {
  laptop: { bg: "bg-[#eef2ff]", color: "text-[#4f46e5]" },
  hanger: { bg: "bg-[#fdf2f8]", color: "text-[#db2777]" },
  utensils: { bg: "bg-[#fefce8]", color: "text-[#ca8a04]" },
  plane: { bg: "bg-[#eff6ff]", color: "text-[#2563eb]" },
  clapperboard: { bg: "bg-[#f5f3ff]", color: "text-[#7c3aed]" },
  basket: { bg: "bg-[#ecfdf5]", color: "text-[#059669]" },
  graduation: { bg: "bg-[#eef2ff]", color: "text-[#2563eb]" },
  landmark: { bg: "bg-[#fff7ed]", color: "text-[#d97706]" },
  gamepad: { bg: "bg-[#f0f9ff]", color: "text-[#0284c7]" },
  grid: { bg: "bg-[#f8fafc]", color: "text-[#32190f]" },
};

export function getCategoryTint(iconKey: string | null | undefined) {
  return TINT_BY_ICON[iconKey || "grid"] || TINT_BY_ICON.grid;
}

export function CategoryIcon({
  iconKey,
  className = "w-6 h-6",
}: {
  iconKey?: string | null;
  className?: string;
}) {
  switch (iconKey) {
    case "laptop":
    case "smartphone":
    case "headphones":
      return (
        <svg aria-hidden="true" className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M7 4h10a2 2 0 012 2v12a2 2 0 01-2 2H7a2 2 0 01-2-2V6a2 2 0 012-2zm4 14h2" />
        </svg>
      );
    case "hanger":
    case "shirt":
    case "sparkles":
      return (
        <svg aria-hidden="true" className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 7a2 2 0 10-2-2m2 2v2l8 5.2A1.5 1.5 0 0119.2 17H4.8a1.5 1.5 0 01-.8-2.8L12 9z" />
        </svg>
      );
    case "utensils":
    case "bike":
    case "coffee":
      return (
        <svg aria-hidden="true" className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M4 11h16M5 11a7 7 0 0114 0M6 15h12a2 2 0 01-2 4H8a2 2 0 01-2-4z" />
        </svg>
      );
    case "plane":
    case "luggage":
    case "car":
      return (
        <svg aria-hidden="true" className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M21 16v-2l-8-5V3.5a1.5 1.5 0 00-3 0V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5l8 2.5z" />
        </svg>
      );
    case "clapperboard":
    case "tv":
    case "ticket":
      return (
        <svg aria-hidden="true" className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M4 7h16v11a2 2 0 01-2 2H6a2 2 0 01-2-2V7zm0 0l2-4h12l2 4M10 11l5 3-5 3v-6z" />
        </svg>
      );
    case "basket":
    case "zap":
    case "home":
      return (
        <svg aria-hidden="true" className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M5 10h14l-1.5 9h-11L5 10zm3 0l4-6 4 6" />
        </svg>
      );
    case "graduation":
    case "book":
      return (
        <svg aria-hidden="true" className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 4L3 9l9 5 9-5-9-5zm-5 8.5V17c0 1.5 2.2 3 5 3s5-1.5 5-3v-4.5" />
        </svg>
      );
    case "landmark":
    case "credit-card":
      return (
        <svg aria-hidden="true" className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M3 10h18M4 10l8-6 8 6M6 10v8m4-8v8m4-8v8m4-8v8M3 18h18" />
        </svg>
      );
    case "gamepad":
      return (
        <svg aria-hidden="true" className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M6 11h4m-2-2v4m7-2h.01M17 13h.01M6 7h12a4 4 0 013.8 5.2l-1.2 4A2.5 2.5 0 0118.2 18c-1.1 0-2-.6-2.5-1.5L15 15H9l-.7 1.5A2.7 2.7 0 015.8 18a2.5 2.5 0 01-2.4-1.8l-1.2-4A4 4 0 016 7z" />
        </svg>
      );
    default:
      return (
        <svg aria-hidden="true" className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M4 4h6v6H4V4zm10 0h6v6h-6V4zM4 14h6v6H4v-6zm10 0h6v6h-6v-6z" />
        </svg>
      );
  }
}
