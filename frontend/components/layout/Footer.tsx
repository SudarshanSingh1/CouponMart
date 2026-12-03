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
                src="/couponmart-logo.png"
                alt="CouponMart Logo"
                width={1008}
                height={264}
                className="w-[140px] sm:w-[150px] h-auto object-contain transition-transform group-hover:scale-[1.02]"
              />
            </Link>
            <p className="text-[13px] text-[#7c6c62] leading-relaxed max-w-[220px]">
              Buy Smart · Sell Smarter · Save More
            </p>
            <p className="text-[12px] text-[#88796f] leading-relaxed max-w-[230px]">
              Verified voucher discovery, guest-first carts, and seller-managed coupon listings.
            </p>
          </div>

          {/* Col 2: Marketplace */}
          <div className="flex flex-col gap-2.5 text-[13.5px]">
            <h3 className="font-bold text-[#32190f] text-[14.5px] mb-1">Marketplace</h3>
            <Link href="/offers" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">Browse Offers</Link>
            <Link href="/categories" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">Categories</Link>
            <Link href="/brands" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">Top Brands</Link>
            <Link href="/dashboard?tab=become-seller" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">Sell on CouponMart</Link>
          </div>

          {/* Col 3: Support */}
          <div className="flex flex-col gap-2.5 text-[13.5px]">
            <h3 className="font-bold text-[#32190f] text-[14.5px] mb-1">Support</h3>
            <Link href="/help" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">Help Center</Link>
            <Link href="/help" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">FAQ</Link>
            <Link href="/cart" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">Shopping Cart</Link>
            <Link href="/dashboard" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">My Account</Link>
          </div>

          {/* Col 4: Legal */}
          <div className="flex flex-col gap-2.5 text-[13.5px]">
            <h3 className="font-bold text-[#32190f] text-[14.5px] mb-1">Legal</h3>
            <Link href="/help" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">Privacy Policy</Link>
            <Link href="/help" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">Terms of Service</Link>
            <Link href="/help" className="text-[#7c6c62] hover:text-[#e77a00] transition-colors">Buyer Protection</Link>
          </div>

          {/* Col 5: Newsletter */}
          <div className="flex flex-col gap-2.5">
            <h3 className="font-bold text-[#32190f] text-[14.5px] mb-1">Stay Updated</h3>
            <p className="text-[12.5px] text-[#7c6c62] leading-snug">
              Explore live trending deals or register for verified notifications inside your account.
            </p>
            <Link
              href="/offers?filter=trending"
              className="inline-flex items-center justify-center bg-[#e77a00] hover:bg-[#ff8a00] text-white text-[13px] font-semibold px-5 h-[40px] rounded-full transition-colors w-fit"
            >
              Explore Trending Deals →
            </Link>
          </div>

        </div>

        {/* Bottom Legal Row */}
        <div className="pt-6 flex flex-col sm:flex-row items-center justify-between gap-4 text-[12px] text-[#7c6c62]/80">
          <p>© 2026 CouponMart. All rights reserved.</p>
          <div className="flex items-center gap-6">
            <Link href="/help" className="hover:text-[#e77a00] transition-colors">Privacy</Link>
            <Link href="/help" className="hover:text-[#e77a00] transition-colors">Terms</Link>
            <Link href="/help" className="hover:text-[#e77a00] transition-colors">Support</Link>
          </div>
        </div>

      </div>
    </footer>
  );
}
