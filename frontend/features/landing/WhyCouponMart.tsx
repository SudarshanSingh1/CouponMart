const WHY_FEATURES = [
  {
    title: "Secure",
    desc: "Your transactions are protected.",
    icon: (
      <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
      </svg>
    ),
  },
  {
    title: "Verified",
    desc: "Quality rewards with proper verification.",
    icon: (
      <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4M7.835 4.697a3.42 3.42 0 001.946-.806 3.42 3.42 0 014.438 0 3.42 3.42 0 001.946.806 3.42 3.42 0 013.138 3.138 3.42 3.42 0 00.806 1.946 3.42 3.42 0 010 4.438 3.42 3.42 0 00-.806 1.946 3.42 3.42 0 01-3.138 3.138 3.42 3.42 0 00-1.946.806 3.42 3.42 0 01-4.438 0 3.42 3.42 0 00-1.946-.806 3.42 3.42 0 01-3.138-3.138 3.42 3.42 0 00-.806-1.946 3.42 3.42 0 010-4.438 3.42 3.42 0 00.806-1.946 3.42 3.42 0 013.138-3.138z" />
      </svg>
    ),
  },
  {
    title: "Transparent",
    desc: "Fair pricing and clear details.",
    icon: (
      <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
      </svg>
    ),
  },
  {
    title: "Simple",
    desc: "Easy to buy, easy to sell, easy to redeem.",
    icon: (
      <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
      </svg>
    ),
  },
] as const;

export function WhyCouponMart() {
  return (
    <section className="py-10 md:py-14 w-full">
      <div className="max-w-[1320px] mx-auto px-4 sm:px-8 lg:px-12">

        {/* Section Header */}
        <div className="mb-8">
          <h2 className="text-[26px] md:text-[32px] font-bold text-[#32190f] leading-tight">
            Why Choose CouponMart?
          </h2>
          <p className="text-[#7c6c62] text-[14px] md:text-[15px] mt-1">
            A trusted marketplace for unused coupons and rewards
          </p>
        </div>

        {/* 4 Cards Row */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 md:gap-5">
          {WHY_FEATURES.map(({ title, desc, icon }) => (
            <div
              key={title}
              className="flex items-center gap-4 p-5 bg-white rounded-2xl border border-[#f1e5d8] hover:border-[#fed7aa] shadow-2xs hover:shadow-md hover:bg-[#fffdf9] hover:-translate-y-0.5 transition-all"
            >
              <span className="shrink-0 w-11 h-11 rounded-full bg-[#e77a00] flex items-center justify-center shadow-xs">
                {icon}
              </span>
              <div>
                <h3 className="font-bold text-[#32190f] text-[15px] leading-tight mb-0.5">
                  {title}
                </h3>
                <p className="text-[#7c6c62] text-[13px] leading-snug">
                  {desc}
                </p>
              </div>
            </div>
          ))}
        </div>

      </div>
    </section>
  );
}
