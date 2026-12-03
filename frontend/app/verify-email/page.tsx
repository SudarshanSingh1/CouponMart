import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { VerifyEmailForm } from "@/features/auth/VerifyEmailForm";

export const metadata: Metadata = {
  title: "Verify Your Email — CouponMart",
  description: "Enter the 6-digit verification code sent to your email address to activate your CouponMart account.",
};

export default function VerifyEmailPage() {
  return (
    <div className="relative min-h-screen w-full flex flex-col justify-between bg-[#FFF9F1] overflow-x-hidden font-sans selection:bg-[#fed7aa] selection:text-[#32190f]">
      <div className="absolute inset-0 w-full h-full select-none pointer-events-none z-0 overflow-hidden">
        <Image
          src="/auth-background.png"
          alt=""
          fill
          priority
          sizes="100vw"
          className="object-cover object-center opacity-35"
        />
        <div className="absolute inset-0 bg-[#FFF9F1]/75" />
      </div>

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
              <svg aria-hidden="true" className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M10 19l-7-7m0 0l7-7m-7 7h18" />
              </svg>
              <span>Back to Home</span>
            </Link>
          </div>
        </div>
      </header>

      <main className="relative z-10 flex-1 flex items-center justify-center w-full max-w-[1320px] mx-auto px-4 sm:px-8 py-8">
        <div className="w-full max-w-[460px]">
          <VerifyEmailForm />
        </div>
      </main>

      <footer className="relative z-10 w-full py-3 text-center text-[12px] text-[#7c6c62]/70">
        <p>© 2026 CouponMart. All rights reserved.</p>
      </footer>
    </div>
  );
}
