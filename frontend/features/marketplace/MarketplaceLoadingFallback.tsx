import React from "react";

interface MarketplaceLoadingFallbackProps {
  variant?: "home" | "collection" | "detail";
}

export function MarketplaceLoadingFallback({
  variant = "collection",
}: MarketplaceLoadingFallbackProps) {
  return (
    <div className="min-h-screen flex flex-col bg-[#fffcf8] text-[#32190f] overflow-x-hidden">
      {/* Header height reservation matching MarketplaceHeader */}
      <div className="sticky top-0 z-40 w-full bg-white/95 border-b border-[#f1e5d8] h-[72px]" />

      <div className="flex-1 w-full max-w-[1440px] mx-auto px-3 sm:px-6 py-4 sm:py-5 flex gap-5 min-h-[1100px]">
        <div className="hidden lg:block w-[224px] shrink-0 rounded-2xl bg-[#f8efe5]/70 h-[640px]" />

        <div className="flex-1 min-w-0 space-y-6 animate-pulse">
          {variant === "home" ? (
            <>
              <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
                <div className="xl:col-span-8 h-[250px] sm:h-[290px] rounded-[20px] bg-[#f6ebe0]" />
                <div className="xl:col-span-4 grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-1 gap-4">
                  <div className="h-[136px] rounded-[20px] bg-[#f6ebe0]" />
                  <div className="h-[136px] rounded-[20px] bg-[#f6ebe0]" />
                </div>
              </div>
              <div className="flex xl:grid xl:grid-cols-10 gap-3 overflow-hidden">
                {Array.from({ length: 10 }).map((_, idx) => (
                  <div
                    key={idx}
                    className="h-[92px] min-w-[96px] xl:min-w-0 rounded-2xl bg-[#f6ebe0] shrink-0"
                  />
                ))}
              </div>
            </>
          ) : variant === "detail" ? (
            <div className="space-y-4">
              <div className="h-5 w-48 rounded-full bg-[#f6ebe0]" />
              <div className="h-[380px] rounded-3xl bg-[#f6ebe0]" />
            </div>
          ) : (
            <div className="h-28 rounded-2xl bg-[#f6ebe0]" />
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
            {Array.from({ length: 8 }).map((_, idx) => (
              <div key={idx} className="h-[172px] rounded-2xl bg-[#f6ebe0]" />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
