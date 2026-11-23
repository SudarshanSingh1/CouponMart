import React, { Fragment } from "react";

const WORK_STEPS = [
  {
    num: 1,
    title: "Sell",
    desc: "List a reward you don't need.",
    icon: (
      <svg className="w-8 h-8 text-[#e77a00]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
      </svg>
    ),
  },
  {
    num: 2,
    title: "Verify",
    desc: "The reward goes through our verification process.",
    icon: (
      <svg className="w-8 h-8 text-[#e77a00]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
      </svg>
    ),
  },
  {
    num: 3,
    title: "Buy",
    desc: "Another user discovers and buys the reward.",
    icon: (
      <svg className="w-8 h-8 text-[#e77a00]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M3 3h2l.4 2M7 13h10l4-8H5.4M7 13L5.4 5M7 13l-2.293 2.293c-.63.63-.184 1.707.707 1.707H17m0 0a2 2 0 100 4 2 2 0 000-4zm-8 2a2 2 0 11-4 0 2 2 0 014 0z" />
      </svg>
    ),
  },
  {
    num: 4,
    title: "Redeem",
    desc: "The buyer completes the authorized redemption process.",
    icon: (
      <svg className="w-8 h-8 text-[#e77a00]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 8v13m0-13V6a2 2 0 112 2h-2zm0 0V5.5A2.5 2.5 0 109.5 8H12zm-7 4h14M5 12a2 2 0 00-2 2v6a2 2 0 002 2h14a2 2 0 002-2v-6a2 2 0 00-2-2H5z" />
      </svg>
    ),
  },
] as const;

export function HowItWorks() {
  return (
    <section id="how-it-works" className="py-12 md:py-16 w-full scroll-mt-24">
      <div className="max-w-[1320px] mx-auto px-4 sm:px-8 lg:px-12">

        {/* Section Heading */}
        <div className="mb-10 text-center sm:text-left">
          <h2 className="text-[26px] md:text-[32px] font-bold text-[#32190f] leading-tight">
            How CouponMart Works
          </h2>
          <p className="text-[#7c6c62] text-[14px] md:text-[15px] mt-1">
            A simple and secure way to buy and sell coupons
          </p>
        </div>

        {/* 4 Steps Row */}
        <div className="flex flex-col lg:flex-row items-center justify-between gap-6 lg:gap-2">
          {WORK_STEPS.map((step, idx) => (
            <Fragment key={step.num}>
              <div className="flex flex-col items-center text-center flex-1 w-full max-w-[220px]">
                {/* Numbered Icon Box */}
                <div className="relative w-20 h-20 mb-4 group">
                  <div className="w-full h-full bg-white rounded-2xl border border-[#f1e5d8] group-hover:border-[#fed7aa] shadow-xs flex items-center justify-center transition-colors">
                    {step.icon}
                  </div>
                  <span className="absolute -top-2.5 -left-2.5 w-6 h-6 rounded-full bg-[#FFF4E5] border border-[#FED7AA] text-[#e77a00] text-[11px] font-bold flex items-center justify-center shadow-2xs">
                    {step.num}
                  </span>
                </div>

                <h3 className="font-bold text-[#32190f] text-[16px] leading-tight mb-1.5">
                  {step.title}
                </h3>
                <p className="text-[#7c6c62] text-[13px] leading-relaxed">
                  {step.desc}
                </p>
              </div>

              {/* Connecting Arrow for Desktop */}
              {idx < WORK_STEPS.length - 1 && (
                <div className="hidden lg:flex items-center justify-center shrink-0 w-8 text-[#fed7aa] mb-8">
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M9 5l7 7-7 7" />
                  </svg>
                </div>
              )}
            </Fragment>
          ))}
        </div>

      </div>
    </section>
  );
}
