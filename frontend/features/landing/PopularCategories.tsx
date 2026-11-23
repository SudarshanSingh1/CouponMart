import Image from "next/image";
import Link from "next/link";

const CATEGORIES = [
  { label: "Food & Dining", src: "/category-food-dining.png", width: 1402, height: 1122 },
  { label: "Fashion", src: "/couponmart-bag.png", width: 1494, height: 1053 },
  { label: "Travel", src: "/couponmart-travel.png", width: 1374, height: 1145 },
  { label: "Electronics", src: "/couponmart-electronics.png", width: 1324, height: 1188 },
  { label: "Beauty", src: "/couponmart-beauty.png", width: 1254, height: 1254 },
  { label: "Home & Living", src: "/couponmart-home-living.png", width: 1254, height: 1254 },
] as const;

export function PopularCategories() {
  return (
    <section id="categories" className="py-12 md:py-16 w-full scroll-mt-24">
      <div className="max-w-[1320px] mx-auto px-4 sm:px-8 lg:px-12">

        {/* Section Header */}
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-8">
          <div>
            <h2 className="text-[26px] md:text-[32px] font-bold text-[#32190f] leading-tight">
              Popular Categories
            </h2>
            <p className="text-[#7c6c62] text-[14px] md:text-[15px] mt-1">
              Explore coupons from top categories
            </p>
          </div>
          <Link
            href="#"
            className="self-start sm:self-auto inline-flex items-center gap-1.5 text-[#32190f] hover:text-[#e77a00] font-semibold text-[13px] border border-[#f1e5d8] hover:border-[#fed7aa] rounded-full px-4 py-2 hover:bg-[#fff7ed] transition-all shadow-2xs bg-white"
          >
            View All
            <svg className="w-3.5 h-3.5 text-[#e77a00]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M9 5l7 7-7 7" />
            </svg>
          </Link>
        </div>

        {/* 6 Category Cards Grid */}
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4 md:gap-5">
          {CATEGORIES.map(({ label, src, width, height }) => (
            <Link
              key={label}
              href="#"
              className="group flex flex-col items-center justify-between bg-white rounded-2xl border border-[#f1e5d8] hover:border-[#fed7aa] p-4 h-[188px] shadow-2xs hover:shadow-md hover:bg-[#fffdf9] hover:-translate-y-0.5 transition-all text-center"
            >
              {/* Artwork Container */}
              <div className="relative w-full h-[84px] flex items-center justify-center mt-1">
                <Image
                  src={src}
                  alt={label}
                  width={width}
                  height={height}
                  className="max-h-[76px] w-auto object-contain group-hover:scale-105 transition-transform duration-300"
                />
              </div>

              {/* Title + Small Circular Arrow Control with Peach Accent */}
              <div className="flex flex-col items-center gap-2 w-full mt-auto mb-1">
                <span className="font-bold text-[#32190f] text-[13.5px] leading-tight">
                  {label}
                </span>
                <span className="w-6 h-6 rounded-full border border-[#f1e5d8] group-hover:border-[#fed7aa] bg-[#fff7ed]/80 text-[#e77a00] group-hover:bg-[#e77a00] group-hover:text-white flex items-center justify-center transition-colors">
                  <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M9 5l7 7-7 7" />
                  </svg>
                </span>
              </div>
            </Link>
          ))}
        </div>

      </div>
    </section>
  );
}
