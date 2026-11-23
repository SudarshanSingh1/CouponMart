import Image from "next/image";
import { Button } from "@/components/ui/Button";

export function SellerCTA() {
  return (
    <section id="seller" className="py-10 md:py-14 w-full scroll-mt-24">
      <div className="max-w-[1320px] mx-auto px-4 sm:px-8 lg:px-12">

        <div className="relative rounded-[28px] overflow-hidden bg-[#FFF6E9] border border-[#fed7aa]/80 flex flex-col md:flex-row items-center justify-between shadow-2xs">

          {/* Left Column: Seller Content (~48%) */}
          <div className="w-full md:w-[48%] p-8 sm:p-10 md:p-12 lg:p-16 flex flex-col items-start gap-4 z-10">
            <span className="bg-[#FFF0DD] border border-[#FED7AA] text-[#e77a00] text-[10px] font-bold tracking-widest uppercase px-3.5 py-1 rounded-full shadow-2xs">
              FOR SELLERS
            </span>

            <h2 className="text-[26px] sm:text-[30px] lg:text-[34px] font-extrabold text-[#32190f] leading-[1.15]">
              Have a reward you don&apos;t need?
            </h2>

            <p className="text-[#7c6c62] text-[14px] lg:text-[15px] leading-relaxed max-w-[360px]">
              Turn unused rewards into value. Earn money by selling coupons
              and gift cards you no longer use.
            </p>

            <Button
              href="/register"
              variant="primary"
              size="md"
              className="mt-2 group"
            >
              Start Selling
              <svg className="w-4 h-4 ml-1 group-hover:translate-x-0.5 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M14 5l7 7m0 0l-7 7m7-7H3" />
              </svg>
            </Button>
          </div>

          {/* Right Column: Wallet and Rewards Artwork (~52%) */}
          <div className="w-full md:w-[52%] h-[260px] sm:h-[300px] md:h-[340px] lg:h-[380px] relative overflow-hidden">
            <Image
              src="/couponmart-seller-banner.png"
              alt="Brown wallet with Amazon, Flipkart, Myntra reward cards, gold rupee coins, and analytics growth chart"
              fill
              className="object-contain md:object-cover object-right"
              sizes="(max-width: 768px) 100vw, 52vw"
            />
          </div>

        </div>

      </div>
    </section>
  );
}
