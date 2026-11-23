import Image from "next/image";
import Link from "next/link";

export function Footer() {
  return (
    <footer className="w-full border-t border-[#f1e5d8] bg-[#fffcf8] pt-12 pb-8">
      <div className="max-w-[1320px] mx-auto px-4 sm:px-8 lg:px-12">

        {/* Main Footer Row: 5 Balanced Columns on Desktop */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-8 lg:gap-8 pb-10 border-b border-[#f1e5d8] items-start">

          {/* Col 1: Brand & Social Links */}
          <div className="flex flex-col items-start gap-4">
            <Link href="/" className="inline-block group">
              <Image
                src="/CouponMart Shopping Logo.png"
                alt="CouponMart Logo"
                width={1008}
                height={264}
                className="w-[140px] sm:w-[150px] h-auto object-contain transition-transform group-hover:scale-[1.02]"
              />
            </Link>
            <p className="text-[13px] text-[#7c6c62] leading-relaxed max-w-[220px]">
              Buy Smart · Sell Smarter · Save More
            </p>
            <div className="flex items-center gap-2 mt-1 text-[#7c6c62]">
              <a
                href="#"
                aria-label="X / Twitter"
                className="w-8 h-8 rounded-full flex items-center justify-center hover:text-[#e77a00] hover:bg-[#fff7ed] transition-colors"
              >
                <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24">
                  <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/>
                </svg>
              </a>
              <a
                href="#"
                aria-label="LinkedIn"
                className="w-8 h-8 rounded-full flex items-center justify-center hover:text-[#e77a00] hover:bg-[#fff7ed] transition-colors"
              >
                <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24">
                  <path d="M19 0h-14c-2.761 0-5 2.239-5 5v14c0 2.761 2.239 5 5 5h14c2.762 0 5-2.239 5-5v-14c0-2.761-2.238-5-5-5zm-11 19h-3v-11h3v11zm-1.5-12.268c-.966 0-1.75-.79-1.75-1.764s.784-1.764 1.75-1.764 1.75.79 1.75 1.764-.783 1.764-1.75 1.764zm13.5 12.268h-3v-5.604c0-3.368-4-3.113-4 0v5.604h-3v-11h3v1.765c1.396-2.586 7-2.777 7 2.476v6.759z"/>
                </svg>
              </a>
              <a
                href="#"
                aria-label="Instagram"
                className="w-8 h-8 rounded-full flex items-center justify-center hover:text-[#e77a00] hover:bg-[#fff7ed] transition-colors"
              >
                <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24">
                  <path d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zM12 0C8.741 0 8.333.014 7.053.072 2.695.272.273 2.69.073 7.052.014 8.333 0 8.741 0 12c0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98C8.333 23.986 8.741 24 12 24c3.259 0 3.668-.014 4.948-.072 4.354-.2 6.782-2.618 6.979-6.98.059-1.28.073-1.689.073-4.948 0-3.259-.014-3.667-.072-4.947-.196-4.354-2.617-6.78-6.979-6.98C15.668.014 15.259 0 12 0zm0 5.838a6.162 6.162 0 100 12.324 6.162 6.162 0 000-12.324zM12 16a4 4 0 110-8 4 4 0 010 8zm6.406-11.845a1.44 1.44 0 100 2.881 1.44 1.44 0 000-2.881z"/>
                </svg>
              </a>
              <a
                href="#"
                aria-label="YouTube"
                className="w-8 h-8 rounded-full flex items-center justify-center hover:text-[#e77a00] hover:bg-[#fff7ed] transition-colors"
              >
                <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24">
                  <path d="M23.498 6.186a3.016 3.016 0 00-2.122-2.136C19.505 3.5 12 3.5 12 3.5s-7.505 0-9.377.55a3.016 3.016 0 00-2.122 2.136C0 8.07 0 12 0 12s0 3.93.501 5.814a3.016 3.016 0 002.122 2.136c1.871.55 9.377.55 9.377.55s7.505 0 9.377-.55a3.016 3.016 0 002.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/>
                </svg>
              </a>
            </div>
          </div>

          {/* Col 2: Marketplace */}
          <div className="flex flex-col gap-2.5 text-[13.5px]">
            <h3 className="font-bold text-[#32190f] text-[14.5px] mb-1">Marketplace</h3>
            <Link href="/#deals" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">Browse Deals</Link>
            <Link href="/#categories" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">Categories</Link>
            <Link href="/register" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">Sell Coupons</Link>
            <Link href="/#how-it-works" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">How It Works</Link>
          </div>

          {/* Col 3: Support */}
          <div className="flex flex-col gap-2.5 text-[13.5px]">
            <h3 className="font-bold text-[#32190f] text-[14.5px] mb-1">Support</h3>
            <Link href="#" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">Help Center</Link>
            <Link href="#" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">Contact Us</Link>
            <Link href="#" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">Report an Issue</Link>
            <Link href="#" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">FAQ</Link>
          </div>

          {/* Col 4: Legal */}
          <div className="flex flex-col gap-2.5 text-[13.5px]">
            <h3 className="font-bold text-[#32190f] text-[14.5px] mb-1">Legal</h3>
            <Link href="#" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">Privacy Policy</Link>
            <Link href="#" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">Terms of Service</Link>
            <Link href="#" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">Refund Policy</Link>
          </div>

          {/* Col 5: Newsletter */}
          <div className="flex flex-col gap-2.5">
            <h3 className="font-bold text-[#32190f] text-[14.5px] mb-1">Newsletter</h3>
            <p className="text-[12.5px] text-[#7c6c62] leading-snug">
              Get updates on new deals and features.
            </p>
            <form action="#" className="flex items-center w-full mt-1 border border-[#f1e5d8] hover:border-[#fed7aa] focus-within:border-[#e77a00] focus-within:ring-2 focus-within:ring-[#fed7aa] rounded-full overflow-hidden bg-white h-[42px] transition-all shadow-2xs">
              <input
                type="email"
                placeholder="Enter your email"
                className="w-full text-[13px] pl-4 pr-2 py-2 outline-none text-[#32190f] bg-transparent placeholder:text-[#88796f]/50"
              />
              <button
                type="submit"
                className="bg-[#e77a00] hover:bg-[#ff8a00] text-white text-[13px] font-semibold px-5 h-full transition-colors shrink-0"
              >
                Subscribe
              </button>
            </form>
          </div>

        </div>

        {/* Bottom Legal Row */}
        <div className="pt-6 flex flex-col sm:flex-row items-center justify-between gap-4 text-[12px] text-[#7c6c62]/80">
          <p>© 2026 CouponMart. All rights reserved.</p>
          <div className="flex items-center gap-6">
            <Link href="#" className="hover:text-[#e77a00] transition-colors">Privacy</Link>
            <Link href="#" className="hover:text-[#e77a00] transition-colors">Terms</Link>
            <Link href="#" className="hover:text-[#e77a00] transition-colors">Cookies</Link>
          </div>
        </div>

      </div>
    </footer>
  );
}
