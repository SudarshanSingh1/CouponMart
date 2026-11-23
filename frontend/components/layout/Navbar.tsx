"use client";

import React, { useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { Button } from "@/components/ui/Button";

export function Navbar() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  return (
    <header className="sticky top-0 z-50 bg-[#fffcf8]/95 backdrop-blur-sm border-b border-[#f1e5d8] w-full">
      <div className="max-w-[1320px] mx-auto px-4 sm:px-8 lg:px-12 h-[80px] sm:h-[88px] flex items-center justify-between gap-4">

        {/* Brand Logo: Clean transparent pill logo */}
        <Link href="/" className="shrink-0 flex items-center group">
          <Image
            src="/CouponMart Shopping Logo.png"
            alt="CouponMart"
            width={1008}
            height={264}
            className="w-[145px] sm:w-[165px] h-auto object-contain transition-transform group-hover:scale-[1.02]"
            priority
          />
        </Link>

        {/* Center: Nav links with warm peach accents */}
        <nav className="hidden lg:flex items-center gap-2 text-[14.5px] ml-4">
          <Link
            href="/"
            className="text-[#e77a00] font-semibold bg-[#fff7ed] border border-[#fed7aa]/60 px-3.5 py-1.5 rounded-full shadow-2xs"
          >
            Home
          </Link>
          <Link
            href="/#deals"
            className="text-[#32190f]/80 hover:text-[#e77a00] hover:bg-[#fff7ed] px-3.5 py-1.5 rounded-full font-medium transition-all"
          >
            Browse Deals
          </Link>
          <Link
            href="/#categories"
            className="text-[#32190f]/80 hover:text-[#e77a00] hover:bg-[#fff7ed] px-3.5 py-1.5 rounded-full font-medium transition-all"
          >
            Categories
          </Link>
          <Link
            href="/#seller"
            className="text-[#32190f]/80 hover:text-[#e77a00] hover:bg-[#fff7ed] px-3.5 py-1.5 rounded-full font-medium transition-all"
          >
            Sell Coupons
          </Link>
        </nav>

        {/* Right: Search & Actions */}
        <div className="hidden md:flex items-center gap-4 ml-auto">
          {/* Search pill with subtle peach focus */}
          <div className="relative flex items-center">
            <svg
              className="absolute left-3.5 w-4 h-4 text-[#88796f]/60 pointer-events-none"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
            <input
              type="search"
              placeholder="Search coupons, brands..."
              className="pl-10 pr-4 py-2 text-[13.5px] bg-white border border-[#f1e5d8] hover:border-[#fed7aa] focus:border-[#e77a00] focus:ring-2 focus:ring-[#fed7aa] rounded-full w-[200px] lg:w-[240px] focus:outline-none placeholder:text-[#88796f]/50 text-[#32190f] shadow-xs transition-colors"
            />
          </div>

          {/* Auth Actions */}
          <Link
            href="/login"
            className="text-[14px] font-semibold text-[#32190f] hover:text-[#e77a00] hover:bg-[#fff7ed] px-4 py-2 rounded-full transition-all"
          >
            Sign In
          </Link>
          <Button href="/register" variant="primary" size="md">
            Get Started
          </Button>
        </div>

        {/* Mobile menu button */}
        <div className="flex md:hidden items-center gap-2">
          <Link
            href="/login"
            className="text-[13px] font-semibold text-[#e77a00] px-3 py-1.5 rounded-full bg-[#fff7ed] border border-[#fed7aa]/60"
          >
            Sign In
          </Link>
          <button
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="p-2 text-[#32190f] hover:bg-[#fff7ed] rounded-full transition-colors"
            aria-label={mobileMenuOpen ? "Close menu" : "Open menu"}
          >
            {mobileMenuOpen ? (
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            ) : (
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
              </svg>
            )}
          </button>
        </div>

      </div>

      {/* Mobile Drawer Menu */}
      {mobileMenuOpen && (
        <div className="md:hidden border-t border-[#f1e5d8] bg-[#fffcf8] px-4 py-5 flex flex-col gap-3 shadow-lg">
          <Link
            href="/"
            onClick={() => setMobileMenuOpen(false)}
            className="text-[#32190f] font-semibold text-[14.5px] py-2 px-3 rounded-xl hover:bg-[#fff7ed]"
          >
            Home
          </Link>
          <Link
            href="/#deals"
            onClick={() => setMobileMenuOpen(false)}
            className="text-[#32190f] font-medium text-[14.5px] py-2 px-3 rounded-xl hover:bg-[#fff7ed]"
          >
            Browse Deals
          </Link>
          <Link
            href="/#categories"
            onClick={() => setMobileMenuOpen(false)}
            className="text-[#32190f] font-medium text-[14.5px] py-2 px-3 rounded-xl hover:bg-[#fff7ed]"
          >
            Categories
          </Link>
          <Link
            href="/#seller"
            onClick={() => setMobileMenuOpen(false)}
            className="text-[#32190f] font-medium text-[14.5px] py-2 px-3 rounded-xl hover:bg-[#fff7ed]"
          >
            Sell Coupons
          </Link>
          <div className="pt-3 border-t border-[#f1e5d8] flex flex-col gap-2">
            <Button
              href="/login"
              variant="secondary"
              size="md"
              fullWidth
              onClick={() => setMobileMenuOpen(false)}
            >
              Sign In
            </Button>
            <Button
              href="/register"
              variant="primary"
              size="md"
              fullWidth
              onClick={() => setMobileMenuOpen(false)}
            >
              Get Started
            </Button>
          </div>
        </div>
      )}
    </header>
  );
}
