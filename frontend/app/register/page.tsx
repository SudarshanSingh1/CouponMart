import type { Metadata } from "next";
import { Suspense } from "react";
import Image from "next/image";
import Link from "next/link";
import { RegisterForm } from "@/features/auth/RegisterForm";

export const metadata: Metadata = {
  title: "Join CouponMart — Create Your Account",
  description: "Join CouponMart to buy verified coupons at better prices and sell rewards you don't need.",
};

const JOIN_HIGHLIGHTS = [
  {
    title: "Discover",
    sub: "verified rewards",
    icon: (
      <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
      </svg>
    ),
  },
  {
    title: "Save more",
    sub: "when shopping",
    icon: (
      <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
    ),
  },
  {
    title: "Sell",
    sub: "unused coupons",
    icon: (
      <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
      </svg>
    ),
  },
] as const;

export default function RegisterPage() {
  return (
    <div className="relative min-h-screen w-full flex flex-col justify-between bg-[#FFF9F1] overflow-x-hidden font-sans selection:bg-[#fed7aa] selection:text-[#32190f]">
      {/* 
        Background Artwork:
        Uses public/auth-background.png (1536 x 1024).
        The 3D leather wallet with Amazon/Flipkart/Myntra/% cards, coins, and gift box
        sits cleanly in the middle-left area.
      */}
      <div className="absolute inset-0 w-full h-full select-none pointer-events-none z-0 overflow-hidden">
        <Image
          src="/auth-background.png"
          alt="CouponMart Rewards Artwork"
          fill
          priority
          sizes="100vw"
          className="object-cover object-center"
        />
        {/* Subtle warm scrim on mobile to ensure optimal form contrast */}
        <div className="absolute inset-0 bg-[#FFF9F1]/80 sm:hidden" />
      </div>

      {/* Top Header: Floating Logo, Sign In, and Back to Home */}
      <header className="relative z-20 w-full">
        <div className="max-w-[1320px] mx-auto px-4 sm:px-8 lg:px-12 pt-6 sm:pt-8 flex items-center justify-between">
          <Link href="/" className="shrink-0 flex items-center group">
            <Image
              src="/couponmart-logo.png"
              alt="CouponMart"
              width={400}
              height={105}
              sizes="(max-width: 640px) 145px, 165px"
              className="w-[145px] sm:w-[165px] h-auto object-contain transition-transform group-hover:scale-[1.02]"
              priority
            />
          </Link>
          <div className="flex items-center gap-3">
            <Link
              href="/login"
              className="text-[13.5px] font-semibold text-[#32190f] hover:text-[#e77a00] hover:bg-[#fff7ed] px-3.5 py-1.5 rounded-full transition-all"
            >
              Sign In
            </Link>
            <Link
              href="/"
              className="inline-flex items-center gap-1.5 text-[13px] font-semibold text-[#32190f] hover:text-[#e77a00] bg-white/80 hover:bg-white border border-[#f1e5d8] px-3.5 py-1.5 rounded-full shadow-2xs transition-all"
            >
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M10 19l-7-7m0 0l7-7m-7 7h18" />
              </svg>
              <span>Back to Home</span>
            </Link>
          </div>
        </div>
      </header>

      {/* Main Registration Area */}
      <main className="relative z-10 flex-1 flex flex-col justify-center w-full max-w-[1320px] mx-auto px-4 sm:px-8 lg:px-12 py-4 sm:py-6 lg:py-8">
        <div className="w-full grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-12 items-start">
          
          {/* Left Column: Top text, clear middle for wallet, bottom 3 feature cards */}
          <div className="lg:col-span-6 flex flex-col justify-between h-full min-h-[580px] lg:min-h-[640px] text-left pt-2 lg:pt-4">
            
            {/* Top Text Block: Sits cleanly in the upper clear region of the background */}
            <div>
              <div className="inline-flex items-center gap-1.5 bg-[#FFF4E5] border border-[#FED7AA] rounded-full px-3.5 py-1 mb-3.5 shadow-2xs">
                <svg className="w-3.5 h-3.5 text-[#e77a00]" fill="currentColor" viewBox="0 0 24 24">
                  <path d="M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z" />
                </svg>
                <span className="text-[#e77a00] font-bold text-[11px] tracking-widest uppercase">
                  JOIN COUPONMART
                </span>
              </div>

              <h1 className="text-[34px] sm:text-[42px] lg:text-[46px] font-extrabold text-[#32190f] leading-[1.12] tracking-tight">
                Join <span className="text-[#e77a00]">CouponMart</span>
              </h1>

              <p className="text-[14.5px] sm:text-[15.5px] text-[#7c6c62] mt-3 max-w-sm sm:max-w-md leading-relaxed font-normal">
                Turn unused rewards into value. Discover better deals and make more from the coupons you don&apos;t need.
              </p>
            </div>

            {/* Middle Spacer: Unobstructed area where the 3D wallet, cards, and coins artwork displays */}
            <div className="flex-1 min-h-[200px] lg:min-h-[260px]" aria-hidden="true" />

            {/* Bottom 3 Feature Cards (Desktop): Sits cleanly below the 3D wallet */}
            <div className="hidden lg:grid grid-cols-3 gap-3 w-full max-w-[490px] mt-auto">
              {JOIN_HIGHLIGHTS.map(({ title, sub, icon }) => (
                <div
                  key={title}
                  className="bg-white/85 backdrop-blur-xs border border-[#f1e5d8] rounded-2xl p-3 flex flex-col items-center text-center shadow-2xs hover:bg-white transition-all"
                >
                  <span className="w-9 h-9 rounded-full bg-[#e77a00] flex items-center justify-center shadow-xs mb-2">
                    {icon}
                  </span>
                  <p className="font-bold text-[#32190f] text-[12.5px] leading-tight">{title}</p>
                  <p className="text-[#7c6c62] text-[11px] leading-tight mt-0.5">{sub}</p>
                </div>
              ))}
            </div>

          </div>

          {/* Right Column: Registration Card */}
          <div className="lg:col-span-6 flex justify-center lg:justify-end w-full">
            <div className="w-full max-w-[460px]">
              <Suspense
                fallback={
                  <div className="bg-white/95 rounded-[28px] border border-[#f1e5d8] p-8 shadow-xl text-center text-sm text-[#7c6c62]">
                    Loading registration form...
                  </div>
                }
              >
                <RegisterForm />
              </Suspense>
            </div>
          </div>

        </div>
      </main>

      {/* Minimal Footer */}
      <footer className="relative z-10 w-full py-3 text-center text-[12px] text-[#7c6c62]/70">
        <p>© 2026 CouponMart. All rights reserved.</p>
      </footer>
    </div>
  );
}
