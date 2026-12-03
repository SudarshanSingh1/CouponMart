"use client";

import React from "react";

interface PaginationControlsProps {
  page: number;
  totalPages: number;
  totalItems?: number;
  onPageChange: (nextPage: number) => void;
}

export function PaginationControls({
  page,
  totalPages,
  totalItems,
  onPageChange,
}: PaginationControlsProps) {
  if (totalPages <= 1) return null;

  const pageNumbers: number[] = [];
  const start = Math.max(1, page - 2);
  const end = Math.min(totalPages, page + 2);
  for (let i = start; i <= end; i += 1) {
    pageNumbers.push(i);
  }

  return (
    <nav aria-label="Offers pagination" className="flex flex-wrap items-center justify-center gap-2 pt-3">
      <button
        type="button"
        disabled={page <= 1}
        onClick={() => onPageChange(page - 1)}
        className="min-h-[36px] px-4 py-1.5 rounded-full border border-[#f1e5d8] bg-white text-xs font-bold text-[#32190f] hover:border-[#fed7aa] disabled:opacity-40"
      >
        Previous
      </button>

      {start > 1 && (
        <>
          <button
            type="button"
            onClick={() => onPageChange(1)}
            className="min-w-[36px] min-h-[36px] px-2.5 rounded-full border border-[#f1e5d8] bg-white text-xs font-bold text-[#32190f] hover:border-[#fed7aa]"
          >
            1
          </button>
          {start > 2 && <span className="text-xs text-[#88796f] px-1">…</span>}
        </>
      )}

      {pageNumbers.map((num) => (
        <button
          key={num}
          type="button"
          aria-current={num === page ? "page" : undefined}
          onClick={() => onPageChange(num)}
          className={`min-w-[36px] min-h-[36px] px-2.5 rounded-full border text-xs font-bold transition-colors ${
            num === page
              ? "bg-[#e77a00] border-[#e77a00] text-white"
              : "bg-white border-[#f1e5d8] text-[#32190f] hover:border-[#fed7aa]"
          }`}
        >
          {num}
        </button>
      ))}

      {end < totalPages && (
        <>
          {end < totalPages - 1 && <span className="text-xs text-[#88796f] px-1">…</span>}
          <button
            type="button"
            onClick={() => onPageChange(totalPages)}
            className="min-w-[36px] min-h-[36px] px-2.5 rounded-full border border-[#f1e5d8] bg-white text-xs font-bold text-[#32190f] hover:border-[#fed7aa]"
          >
            {totalPages}
          </button>
        </>
      )}

      <button
        type="button"
        disabled={page >= totalPages}
        onClick={() => onPageChange(page + 1)}
        className="min-h-[36px] px-4 py-1.5 rounded-full border border-[#f1e5d8] bg-white text-xs font-bold text-[#32190f] hover:border-[#fed7aa] disabled:opacity-40"
      >
        Next
      </button>

      {typeof totalItems === "number" && (
        <span className="text-xs font-semibold text-[#7c6c62] ml-2">
          Page {page} of {totalPages} ({totalItems} total)
        </span>
      )}
    </nav>
  );
}
