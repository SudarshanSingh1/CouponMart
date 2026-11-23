import { Navbar } from "@/components/layout/Navbar";
import { Footer } from "@/components/layout/Footer";
import { HeroSection } from "@/features/landing/HeroSection";
import { TrustStrip } from "@/features/landing/TrustStrip";
import { PopularCategories } from "@/features/landing/PopularCategories";
import { FeaturedDeals } from "@/features/landing/FeaturedDeals";
import { HowItWorks } from "@/features/landing/HowItWorks";
import { SellerCTA } from "@/features/landing/SellerCTA";
import { WhyCouponMart } from "@/features/landing/WhyCouponMart";
import { FinalCTA } from "@/features/landing/FinalCTA";

export default function Home() {
  return (
    <div className="flex flex-col min-h-screen bg-brand-cream text-brand-brown font-sans overflow-x-hidden">
      <Navbar />
      
      <main className="flex-1 flex flex-col w-full">
        <HeroSection />
        <TrustStrip />
        <PopularCategories />
        <FeaturedDeals />
        <HowItWorks />
        <SellerCTA />
        <WhyCouponMart />
        <FinalCTA />
      </main>

      <Footer />
    </div>
  );
}
