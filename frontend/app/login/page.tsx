import type { Metadata } from "next";
import { Suspense } from "react";
import Image from "next/image";
import Link from "next/link";
import { LoginFormBoundary } from "@/features/auth/LoginFormBoundary";

export const metadata: Metadata = {
  title: "Sign In — CouponMart",
  description: "Sign in to your CouponMart account to manage your coupons, orders, and seller dashboard.",
};

export default function LoginPage() {
  return (
    <div className="relative min-h-screen w-full flex flex-col justify-between bg-[#FFF9F1] overflow-x-hidden font-sans selection:bg-[#fed7aa] selection:text-[#32190f]">
      {/* 
        Background Artwork:
        Uses public/couponmart-login-background.png (1672 x 941).
        Preserves natural aspect ratio without distortion.
        The 3D podium, laptop, books, and potted plant sit in the lower-left area.
      */}
      <div className="absolute inset-0 w-full h-full select-none pointer-events-none z-0 overflow-hidden">
        <Image
          src="/couponmart-login-background.png"
          alt="CouponMart Background"
          fill
          priority
          sizes="100vw"
          className="object-cover object-bottom lg:object-center"
        />
        {/* Subtle warm scrim on mobile to ensure optimal form contrast */}
        <div className="absolute inset-0 bg-[#FFF9F1]/80 sm:hidden" />
      </div>

      {/* Top Header: Floating Logo and Back Link without boxed background */}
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
      </header>

      {/* Main Login Area */}
      <main className="relative z-10 flex-1 flex flex-col justify-center w-full max-w-[1320px] mx-auto px-4 sm:px-8 lg:px-12 py-6 sm:py-8 lg:py-10">
        <div className="w-full grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-12 items-start">
          
          {/* Left Column: Heading & Subtitle pinned to top, leaving the bottom 3D laptop unobstructed */}
          <div className="lg:col-span-6 flex flex-col items-start text-left pt-2 lg:pt-6">
            <h1 className="text-[34px] sm:text-[42px] lg:text-[46px] font-extrabold text-[#32190f] leading-[1.12] tracking-tight">
              Welcome back to<br />
              <span className="text-[#e77a00]">CouponMart</span>
            </h1>

            <p className="text-[14.5px] sm:text-[15.5px] text-[#7c6c62] mt-3 sm:mt-3.5 max-w-sm sm:max-w-md leading-relaxed font-normal">
              Sign in to your account and continue discovering great deals.
            </p>
          </div>

          {/* Right Column: Sign In Form Card */}
          <div className="lg:col-span-6 flex justify-center lg:justify-end w-full">
            <div className="w-full max-w-[460px] min-h-[490px]">
              <Suspense
                fallback={
                  <div className="bg-white/95 rounded-[28px] border border-[#f1e5d8] p-8 shadow-xl min-h-[490px] flex items-center justify-center text-sm text-[#7c6c62]">
                    Loading sign-in form...
                  </div>
                }
              >
                <LoginFormBoundary />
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
