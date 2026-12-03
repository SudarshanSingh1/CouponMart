import { Suspense } from "react";
import { MarketplaceHome } from "@/features/marketplace/MarketplaceHome";
import { MarketplaceLoadingFallback } from "@/features/marketplace/MarketplaceLoadingFallback";
import { fetchHomepageServer } from "@/features/marketplace/marketplaceServer";

async function HomeServer() {
  const initialData = await fetchHomepageServer();
  return <MarketplaceHome initialData={initialData} />;
}

export default function Home() {
  return (
    <Suspense fallback={<MarketplaceLoadingFallback variant="home" />}>
      <HomeServer />
    </Suspense>
  );
}
