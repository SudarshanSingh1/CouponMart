import { Suspense } from "react";
import { BrandDetailClient } from "@/features/marketplace/BrandDetailClient";
import { MarketplaceLoadingFallback } from "@/features/marketplace/MarketplaceLoadingFallback";
import {
  fetchBrandDetailServer,
  fetchCategoriesServer,
} from "@/features/marketplace/marketplaceServer";

async function BrandDetailServer({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const [initialDetail, initialCategories] = await Promise.all([
    fetchBrandDetailServer(slug),
    fetchCategoriesServer(),
  ]);
  return (
    <BrandDetailClient
      initialSlug={slug}
      initialDetail={initialDetail}
      initialCategories={initialCategories}
    />
  );
}

export default function BrandDetailPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  return (
    <Suspense fallback={<MarketplaceLoadingFallback variant="collection" />}>
      <BrandDetailServer params={params} />
    </Suspense>
  );
}
