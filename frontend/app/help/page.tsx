import Link from "next/link";
import { Suspense } from "react";
import { MarketplaceShell } from "@/features/marketplace/MarketplaceShell";

const FAQS = [
  {
    q: "Can I browse and add coupons to my cart without creating an account?",
    a: "Yes. Visitors can explore categories, brands, search results, and coupon details and add items to a persistent guest shopping cart. Authentication is only requested when saving to Wishlist, opening personal order/coupon vaults, selling listings, or proceeding to checkout.",
  },
  {
    q: "How are seller coupon codes protected?",
    a: "Coupon codes submitted by sellers are encrypted at rest before storage and are never returned through public marketplace or cart APIs.",
  },
  {
    q: "How do I become a seller on CouponMart?",
    a: "Sign in to your verified buyer account, open Account Settings -> Become a Seller (or click Start Selling), accept the seller guidelines, and activate your seller profile. Your buyer capabilities remain intact.",
  },
  {
    q: "How does online payment and coupon delivery work?",
    a: "Payments are processed through Razorpay checkout with server-side amount verification, signature validation, and webhook reconciliation. Your reserved coupon credentials are decrypted and released automatically once payment is confirmed as captured.",
  },
];

export default function HelpPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#fffcf8] p-8 text-sm">Loading help...</div>}>
      <MarketplaceShell>
        <div className="space-y-5">
          <div className="bg-white rounded-2xl border border-[#f1e5d8] p-6 shadow-2xs">
            <h1 className="text-2xl font-extrabold text-[#32190f]">CouponMart Help &amp; Support</h1>
            <p className="text-sm text-[#7c6c62] mt-1">
              Answers about browsing deals, guest carts, seller onboarding, and coupon security.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {FAQS.map((item) => (
              <div key={item.q} className="bg-white rounded-2xl border border-[#f1e5d8] p-5 shadow-2xs space-y-2">
                <h2 className="text-sm font-extrabold text-[#32190f]">{item.q}</h2>
                <p className="text-xs sm:text-[13px] text-[#7c6c62] leading-relaxed">{item.a}</p>
              </div>
            ))}
          </div>

          <div className="bg-[#fff7ed] border border-[#fed7aa] rounded-2xl p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-extrabold text-[#32190f]">Need account assistance?</h2>
              <p className="text-xs text-[#7c6c62] mt-0.5">
                Reach CouponMart Support at{" "}
                <span className="font-semibold text-[#32190f]">support@couponmart.com</span>
              </p>
            </div>
            <Link
              href="/offers"
              className="px-4 py-2 rounded-full bg-[#e77a00] text-white text-xs font-bold self-start sm:self-auto"
            >
              Browse Marketplace
            </Link>
          </div>
        </div>
      </MarketplaceShell>
    </Suspense>
  );
}
