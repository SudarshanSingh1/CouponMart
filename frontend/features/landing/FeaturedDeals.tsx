const DEAL_TABS = ["All", "Food", "Fashion", "Travel", "Electronics"] as const;

export function FeaturedDeals() {
  return (
    <section id="deals" className="py-10 md:py-14 w-full scroll-mt-24">
      <div className="max-w-[1320px] mx-auto px-4 sm:px-8 lg:px-12">

        {/* Section Header with Tabs */}
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-5 mb-8">
          <div>
            <h2 className="text-[26px] md:text-[32px] font-bold text-[#32190f] leading-tight">
              Featured Deals
            </h2>
            <p className="text-[#7c6c62] text-[14px] md:text-[15px] mt-1">
              Handpicked coupons at great prices
            </p>
          </div>

          {/* Filter Pills + Nav Controls */}
          <div className="flex items-center gap-2 overflow-x-auto no-scrollbar pb-1">
            {DEAL_TABS.map((tab, i) => (
              <button
                key={tab}
                className={`shrink-0 px-4 py-1.5 rounded-full text-[13px] font-semibold transition-all border ${
                  i === 0
                    ? "bg-[#e77a00] border-[#e77a00] text-white shadow-xs shadow-[#e77a00]/25"
                    : "bg-white border-[#f1e5d8] text-[#7c6c62] hover:text-[#32190f] hover:border-[#fed7aa] hover:bg-[#fff7ed]"
                }`}
              >
                {tab}
              </button>
            ))}

            <span className="shrink-0 w-px h-5 bg-[#f1e5d8] mx-1" />

            <div className="flex items-center gap-1.5 shrink-0">
              <button
                disabled
                aria-label="Previous deals"
                className="w-8 h-8 rounded-full border border-[#f1e5d8] flex items-center justify-center text-[#88796f]/40 cursor-not-allowed bg-white"
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
                </svg>
              </button>
              <button
                disabled
                aria-label="Next deals"
                className="w-8 h-8 rounded-full border border-[#f1e5d8] flex items-center justify-center text-[#88796f]/40 cursor-not-allowed bg-white"
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                </svg>
              </button>
            </div>
          </div>
        </div>

        {/* Polished Empty State Panel with soft peach icon container */}
        <div className="flex flex-col items-center justify-center bg-white rounded-3xl border border-[#f1e5d8] py-14 px-6 text-center shadow-xs">
          <div className="w-14 h-14 rounded-2xl bg-[#fff7ed] border border-[#fed7aa]/60 flex items-center justify-center mb-3.5 shadow-2xs">
            <svg className="w-7 h-7 text-[#e77a00]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.75} d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4" />
            </svg>
          </div>
          <h3 className="font-bold text-[#32190f] text-[18px] mb-1.5">
            Deals are coming soon!
          </h3>
          <p className="text-[#7c6c62] text-[14px] max-w-sm leading-relaxed">
            We&apos;re working on bringing verified coupons from top brands.<br className="hidden sm:block" />
            Check back soon for amazing deals.
          </p>
        </div>

      </div>
    </section>
  );
}
