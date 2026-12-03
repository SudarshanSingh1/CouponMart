import { Suspense } from "react";
import { BrandsDirectoryClient } from "@/features/marketplace/BrandsDirectoryClient";
import { MarketplaceLoadingFallback } from "@/features/marketplace/MarketplaceLoadingFallback";
import { fetchBrandsServer, fetchCategoriesServer } from "@/features/marketplace/marketplaceServer";

async function BrandsServer() {
  const [initialBrands, initialCategories] = await Promise.all([
    fetchBrandsServer(),
    fetchCategoriesServer(),
  ]);
  return (
    <BrandsDirectoryClient
      initialBrands={initialBrands}
      initialCategories={initialCategories}
    />
  );
}

export default function BrandsPage() {
  return (
    <Suspense fallback={<MarketplaceLoadingFallback variant="collection" />}>
      <BrandsServer />
    </Suspense>
  );
}
