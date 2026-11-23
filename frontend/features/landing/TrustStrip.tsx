const TRUST_ITEMS = [
  {
    title: "Verified Rewards",
    sub: "Buy with confidence",
    icon: (
      <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
      </svg>
    ),
  },
  {
    title: "Secure Transactions",
    sub: "Safe and reliable",
    icon: (
      <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
      </svg>
    ),
  },
  {
    title: "Trusted Sellers",
    sub: "Community driven",
    icon: (
      <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
      </svg>
    ),
  },
  {
    title: "Easy Redemption",
    sub: "Hassle free experience",
    icon: (
      <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
      </svg>
    ),
  },
] as const;

export function TrustStrip() {
  return (
    <div className="w-full border-y border-[#f1e5d8] bg-[#fffcf8]">
      <div className="max-w-[1320px] mx-auto px-4 sm:px-8 lg:px-12 py-6">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 lg:gap-8">
          {TRUST_ITEMS.map(({ title, sub, icon }) => (
            <div key={title} className="flex items-center gap-3.5 p-2 -m-2 rounded-xl hover:bg-[#fff7ed]/50 transition-colors">
              <span className="shrink-0 w-11 h-11 rounded-full bg-[#e77a00] flex items-center justify-center shadow-xs">
                {icon}
              </span>
              <div>
                <p className="font-bold text-[#32190f] text-[14px] leading-tight">{title}</p>
                <p className="text-[#7c6c62] text-[12px] leading-tight mt-1">{sub}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
