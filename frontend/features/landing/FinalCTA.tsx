import Image from "next/image";
import { Button } from "@/components/ui/Button";

export function FinalCTA() {
  return (
    <section className="py-10 md:py-14 w-full">
      <div className="max-w-[1320px] mx-auto px-4 sm:px-8 lg:px-12">

        <div className="relative rounded-[28px] overflow-hidden bg-[#241006] min-h-[300px] md:h-[340px] flex items-center shadow-md">

          {/* Background Artwork */}
          <Image
            src="/couponmart-cta-banner.png"
            alt="Golden gift boxes with orange discount coupon tickets and sparkles"
            fill
            className="object-cover object-right"
            sizes="(max-width: 768px) 100vw, 90vw"
          />

          {/* Dark gradient overlay on the left to guarantee readability */}
          <div
            aria-hidden
            className="absolute inset-0 bg-gradient-to-r from-[#241006] via-[#241006]/90 via-45% to-transparent z-0"
          />

          {/* Left Content */}
          <div className="relative z-10 w-full md:w-[55%] p-8 sm:p-10 md:p-12 lg:p-16 flex flex-col items-start gap-4">
            <h2 className="text-white font-extrabold text-[26px] sm:text-[32px] lg:text-[36px] leading-[1.15]">
              Your unused coupon<br />
              could be worth something.
            </h2>

            <p className="text-white/80 text-[14px] lg:text-[15px] leading-relaxed">
              Explore deals or start selling today.
            </p>

            <div className="flex flex-col sm:flex-row items-center gap-3.5 mt-2 w-full sm:w-auto">
              <Button
                href="/#deals"
                variant="primary"
                size="md"
                className="w-full sm:w-auto group"
                icon={
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z" />
                  </svg>
                }
              >
                Browse Deals
                <svg className="w-3.5 h-3.5 ml-1 group-hover:translate-x-0.5 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M14 5l7 7m0 0l-7 7m7-7H3" />
                </svg>
              </Button>

              <Button
                href="/register"
                variant="dark-secondary"
                size="md"
                className="w-full sm:w-auto group"
                icon={
                  <svg className="w-4 h-4 text-[#e77a00]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
                  </svg>
                }
              >
                Start Selling
                <svg className="w-3.5 h-3.5 ml-1 group-hover:translate-x-0.5 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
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
