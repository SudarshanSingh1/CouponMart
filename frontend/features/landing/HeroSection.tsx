import Image from "next/image";
import { Button } from "@/components/ui/Button";

export function HeroSection() {
  return (
    <section className="relative w-full overflow-hidden bg-[#FFFCF8]">
      {/* 
        Full Uncut Hero Banner (2048 x 768) spanning end-to-end
        Left side contains warm waves and dot accents; right side contains the 3D phone artwork
      */}
      <div className="relative w-full min-h-[460px] sm:min-h-[500px] lg:min-h-[540px] xl:min-h-[600px] flex items-center">
        {/* Full Banner Image spanning end to end */}
        <div className="absolute inset-0 w-full h-full select-none pointer-events-none">
          <Image
            src="/couponmart-hero-banner.png"
            alt="CouponMart — Turn Unused Coupons Into Cash"
            fill
            priority
            className="object-cover object-[70%_center] sm:object-[65%_center] lg:object-center"
            sizes="100vw"
          />
          {/* Subtle mobile readability scrim on screens < lg */}
          <div className="absolute inset-0 bg-gradient-to-r from-[#FFFCF8] via-[#FFFCF8]/95 to-[#FFFCF8]/70 lg:hidden pointer-events-none" />
        </div>

        {/* Content overlaid on the left side of the full banner */}
        <div className="relative z-10 w-full max-w-[1320px] mx-auto px-4 sm:px-8 lg:px-12 py-10 sm:py-12 lg:py-16">
          <div className="w-full lg:w-[48%] max-w-[540px] flex flex-col items-start text-left gap-4 sm:gap-5">

            {/* Small Badge with warm peach tint */}
            <div className="inline-flex items-center gap-1.5 bg-[#FFF4E5] border border-[#FED7AA] rounded-full px-3.5 py-1 shadow-2xs">
              <svg className="w-3.5 h-3.5 text-[#e77a00]" fill="currentColor" viewBox="0 0 24 24">
                <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z" />
              </svg>
              <span className="text-[#e77a00] font-bold text-[11px] tracking-widest uppercase">
                BUY · SELL · SAVE MORE
              </span>
            </div>

            {/* Main Headline */}
            <h1 className="text-[36px] sm:text-[46px] lg:text-[52px] font-extrabold text-[#32190f] leading-[1.08] tracking-tight">
              Turn Unused<br />
              Coupons{" "}
              <span className="text-[#e77a00]">Into Cash.</span>
            </h1>

            {/* Sub-heading Description */}
            <p className="text-[15px] sm:text-[16px] lg:text-[17px] text-[#7c6c62] leading-relaxed max-w-md">
              Buy verified coupons at better prices.<br className="hidden sm:block" />
              Sell rewards you don&apos;t need.
            </p>

            {/* Dual CTA Buttons using shared Button component */}
            <div className="flex flex-col sm:flex-row items-center gap-3.5 mt-2 w-full sm:w-auto">
              <Button
                href="/#deals"
                variant="primary"
                size="lg"
                className="w-full sm:w-auto group"
                icon={
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z" />
                  </svg>
                }
              >
                Browse Deals
                <svg className="w-4 h-4 ml-1 group-hover:translate-x-0.5 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M14 5l7 7m0 0l-7 7m7-7H3" />
                </svg>
              </Button>

              <Button
                href="/register"
                variant="secondary"
                size="lg"
                className="w-full sm:w-auto group"
                icon={
                  <svg className="w-4 h-4 text-[#e77a00]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
                  </svg>
                }
              >
                Sell a Coupon
                <svg className="w-4 h-4 text-[#88796f] ml-1 group-hover:translate-x-0.5 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M14 5l7 7m0 0l-7 7m7-7H3" />
                </svg>
              </Button>
            </div>

          </div>
        </div>
      </div>
    </section>
  );
}
