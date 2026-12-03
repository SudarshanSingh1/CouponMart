import { Suspense } from "react";
import { CategoryDetailClient } from "@/features/marketplace/CategoryDetailClient";
import { MarketplaceLoadingFallback } from "@/features/marketplace/MarketplaceLoadingFallback";
import {
  fetchCategoriesServer,
  fetchCategoryDetailServer,
} from "@/features/marketplace/marketplaceServer";

async function CategoryDetailServer({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const [initialDetail, initialCategories] = await Promise.all([
    fetchCategoryDetailServer(slug),
    fetchCategoriesServer(),
  ]);
  return (
    <CategoryDetailClient
      initialSlug={slug}
      initialDetail={initialDetail}
      initialCategories={initialCategories}
    />
  );
}

export default function CategoryDetailPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  return (
    <Suspense fallback={<MarketplaceLoadingFallback variant="collection" />}>
      <CategoryDetailServer params={params} />
    </Suspense>
  );
}
