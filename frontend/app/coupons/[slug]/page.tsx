import { Suspense } from "react";
import { CouponDetailClient } from "@/features/marketplace/CouponDetailClient";
import { MarketplaceLoadingFallback } from "@/features/marketplace/MarketplaceLoadingFallback";
import {
  fetchCategoriesServer,
  fetchListingDetailServer,
} from "@/features/marketplace/marketplaceServer";

async function CouponDetailServer({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const [initialDetail, initialCategories] = await Promise.all([
    fetchListingDetailServer(slug),
    fetchCategoriesServer(),
  ]);
  return (
    <CouponDetailClient
      initialSlug={slug}
      initialDetail={initialDetail}
      initialCategories={initialCategories}
    />
  );
}

export default function CouponDetailPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  return (
    <Suspense fallback={<MarketplaceLoadingFallback variant="detail" />}>
      <CouponDetailServer params={params} />
    </Suspense>
  );
}
