import { Suspense } from "react";
import { CategoriesDirectoryClient } from "@/features/marketplace/CategoriesDirectoryClient";
import { MarketplaceLoadingFallback } from "@/features/marketplace/MarketplaceLoadingFallback";
import { fetchCategoriesServer } from "@/features/marketplace/marketplaceServer";

async function CategoriesServer() {
  const initialCategories = await fetchCategoriesServer();
  return <CategoriesDirectoryClient initialCategories={initialCategories} />;
}

export default function CategoriesPage() {
  return (
    <Suspense fallback={<MarketplaceLoadingFallback variant="collection" />}>
      <CategoriesServer />
    </Suspense>
  );
}
