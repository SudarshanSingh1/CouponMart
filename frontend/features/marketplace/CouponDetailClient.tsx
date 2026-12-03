"use client";

import React, { useEffect, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Button } from "@/components/ui/Button";
import { useAuth } from "@/features/auth/AuthContext";
import { extractApiError } from "@/features/auth/authService";
import { useCart } from "@/features/cart/CartContext";
import { AuthPromptDialog } from "@/features/marketplace/AuthPromptDialog";
import { MarketplaceShell } from "@/features/marketplace/MarketplaceShell";
import {
  CategoryTree,
  formatMoney,
  formatOfferFormatLabel,
  ListingDetail,
  marketplaceService,
  primeMarketplaceCatalogCache,
} from "@/features/marketplace/marketplaceService";
import { OfferCard } from "@/features/marketplace/OfferCard";

interface CouponDetailClientProps {
  initialSlug?: string;
  initialDetail?: ListingDetail | null;
  initialCategories?: CategoryTree[] | null;
}

export function CouponDetailClient({
  initialSlug = "",
  initialDetail = null,
  initialCategories = null,
}: CouponDetailClientProps) {
  const params = useParams<{ slug: string }>();
  const slug = initialSlug || params?.slug || "";
  const router = useRouter();
  const { isAuthenticated } = useAuth();
  const { addToCart } = useCart();

  const [quantity, setQuantity] = useState(1);
  const [fetchState, setFetchState] = useState<{
    slug: string;
    detail: ListingDetail | null;
    error: string | null;
  }>(() =>
    initialDetail && slug
      ? { slug, detail: initialDetail, error: null }
      : { slug: "", detail: null, error: null }
  );

  const [addingToCart, setAddingToCart] = useState(false);
  const [cartNotice, setCartNotice] = useState<{ type: "success" | "error"; text: string } | null>(
    null
  );
  const [wishlistOverride, setWishlistOverride] = useState<{ slug: string; value: boolean } | null>(
    null
  );
  const [wishlistBusy, setWishlistBusy] = useState(false);
  const [authPromptOpen, setAuthPromptOpen] = useState(false);

  useEffect(() => {
    primeMarketplaceCatalogCache({ categories: initialCategories });
  }, [initialCategories]);

  useEffect(() => {
    if (!slug) return;
    const matchesInitial = Boolean(initialDetail && initialDetail.slug === slug);
    if (matchesInitial && !isAuthenticated) {
      return;
    }

    let active = true;
    marketplaceService
      .getListingDetail(slug)
      .then((res) => {
        if (!active) return;
        setFetchState({ slug, detail: res, error: null });
        if (!matchesInitial) {
          setQuantity(1);
        }
      })
      .catch(() => {
        if (!active || matchesInitial) return;
        setFetchState({
          slug,
          detail: null,
          error: "Coupon listing not found or expired.",
        });
      });
    return () => {
      active = false;
    };
  }, [slug, initialDetail, isAuthenticated]);

  const isLoading = Boolean(slug) && fetchState.slug !== slug;
  const detail = fetchState.slug === slug ? fetchState.detail : null;
  const error = fetchState.slug === slug ? fetchState.error : null;
  const wishlisted =
    wishlistOverride && wishlistOverride.slug === slug
      ? wishlistOverride.value
      : Boolean(detail?.is_wishlisted);

  const handleAddToCart = async () => {
    if (!detail || addingToCart) return;
    setAddingToCart(true);
    setCartNotice(null);
    try {
      await addToCart(detail.id, quantity);
      setCartNotice({
        type: "success",
        text: `Added ${quantity} × "${detail.title}" to your shopping cart.`,
      });
    } catch (err: unknown) {
      const parsed = extractApiError(err, "Unable to add this coupon to your cart.");
      setCartNotice({ type: "error", text: parsed.message });
    } finally {
      setAddingToCart(false);
    }
  };

  const handleToggleWishlist = async () => {
    if (!detail || wishlistBusy) return;
    if (!isAuthenticated) {
      setAuthPromptOpen(true);
      return;
    }
    setWishlistBusy(true);
    try {
      if (wishlisted) {
        await marketplaceService.removeFromWishlist(detail.id);
        setWishlistOverride({ slug, value: false });
      } else {
        await marketplaceService.addToWishlist(detail.id);
        setWishlistOverride({ slug, value: true });
      }
    } catch {
      // Leave wishlist state unchanged on failure
    } finally {
      setWishlistBusy(false);
    }
  };

  return (
    <MarketplaceShell categories={initialCategories ?? undefined}>
      {isLoading ? (
        <div className="space-y-4 animate-pulse">
          <div className="h-72 rounded-3xl bg-[#f6ebe0]" />
        </div>
      ) : error || !detail ? (
        <div className="bg-white rounded-3xl border border-[#f1e5d8] p-10 text-center space-y-3">
          <h1 className="text-xl font-extrabold text-[#32190f]">Coupon Listing Unavailable</h1>
          <p className="text-sm text-[#7c6c62]">{error}</p>
          <Button href="/offers" variant="primary" size="md">
            Browse Active Offers
          </Button>
        </div>
      ) : (
        <div className="space-y-6">
          {/* Breadcrumbs */}
          <nav aria-label="Breadcrumb" className="text-xs text-[#88796f] flex flex-wrap gap-1.5">
            <Link href="/" className="hover:text-[#e77a00]">
              Home
            </Link>
            <span>/</span>
            <Link href={`/categories/${detail.category.slug}`} className="hover:text-[#e77a00]">
              {detail.category.name}
            </Link>
            <span>/</span>
            <Link href={`/brands/${detail.brand.slug}`} className="hover:text-[#e77a00]">
              {detail.brand.name}
            </Link>
            <span>/</span>
            <span className="font-semibold text-[#32190f]">{detail.title}</span>
          </nav>

          {/* Main Product Detail Card */}
          <div className="bg-white rounded-3xl border border-[#f1e5d8] p-6 sm:p-8 shadow-2xs grid grid-cols-1 lg:grid-cols-12 gap-8">
            <div className="lg:col-span-7 space-y-5">
              <div className="flex items-start gap-4">
                <div className="w-16 h-16 rounded-2xl border border-[#f1e5d8] bg-[#fffcf8] flex items-center justify-center p-2 shrink-0">
                  <Image
                    src={detail.brand.logo_url || "/couponmart-favicon.png"}
                    alt={`${detail.brand.name} logo`}
                    width={64}
                    height={48}
                    className="max-h-12 w-auto object-contain"
                  />
                </div>
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <Link
                      href={`/brands/${detail.brand.slug}`}
                      className="text-xs font-extrabold uppercase tracking-wider text-[#e77a00] hover:underline"
                    >
                      {detail.brand.name}
                    </Link>
                    <span className="text-xs text-[#88796f]">•</span>
                    <span className="text-xs font-semibold text-[#7c6c62]">
                      {formatOfferFormatLabel(detail.offer_format)}
                    </span>
                    <span className="text-xs text-[#88796f]">•</span>
                    <span className="text-xs font-semibold text-[#7c6c62]">
                      {detail.coupon_type.replaceAll("_", " ")}
                    </span>
                    {detail.starts_at && new Date(detail.starts_at) > new Date() ? (
                      <span className="px-2.5 py-0.5 rounded-full bg-[#eff6ff] border border-[#bfdbfe] text-[#1d4ed8] text-[11px] font-bold">
                        Scheduled Offer
                      </span>
                    ) : detail.is_purchasable ? (
                      <span className="px-2.5 py-0.5 rounded-full bg-[#f6ffed] border border-[#b7eb8f] text-[#237804] text-[11px] font-bold">
                        In Stock · Ready for Checkout
                      </span>
                    ) : (
                      <span className="px-2.5 py-0.5 rounded-full bg-[#f5f5f5] border border-[#d9d9d9] text-[#595959] text-[11px] font-bold">
                        Sold Out
                      </span>
                    )}
                  </div>
                  <h1 className="text-2xl sm:text-3xl font-extrabold text-[#32190f] mt-1">
                    {detail.title}
                  </h1>
                  <p className="text-sm text-[#7c6c62] mt-2 leading-relaxed">
                    {detail.short_description}
                  </p>
                </div>
              </div>

              {detail.starts_at && new Date(detail.starts_at) > new Date() && (
                <div className="rounded-2xl bg-[#eff6ff] border border-[#bfdbfe] p-4 text-xs text-[#1e40af] space-y-1">
                  <p className="font-extrabold">Scheduled Launch</p>
                  <p>
                    This offer goes on sale starting{" "}
                    {new Date(detail.starts_at).toLocaleString("en-IN", {
                      day: "numeric",
                      month: "short",
                      year: "numeric",
                      hour: "2-digit",
                      minute: "2-digit",
                    })}
                    .
                  </p>
                </div>
              )}

              {/* Safe Metadata Grid (Never exposes coupon codes or redemption instructions before payment) */}
              <dl className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2">
                <div className="p-3 rounded-2xl bg-[#fffcf8] border border-[#f1e5d8]">
                  <dt className="text-[11px] font-semibold uppercase text-[#88796f]">Seller</dt>
                  <dd className="text-xs font-bold text-[#32190f] mt-1 truncate">
                    {detail.seller_display_name}
                  </dd>
                </div>
                <div className="p-3 rounded-2xl bg-[#fffcf8] border border-[#f1e5d8]">
                  <dt className="text-[11px] font-semibold uppercase text-[#88796f]">Availability</dt>
                  <dd
                    className={`text-xs font-bold mt-1 ${
                      detail.is_purchasable ? "text-[#389e0d]" : "text-[#595959]"
                    }`}
                  >
                    {detail.available_quantity > 0
                      ? `${detail.available_quantity} Available`
                      : "Sold Out"}
                  </dd>
                </div>
                <div className="p-3 rounded-2xl bg-[#fffcf8] border border-[#f1e5d8]">
                  <dt className="text-[11px] font-semibold uppercase text-[#88796f]">Valid Until</dt>
                  <dd className="text-xs font-bold text-[#32190f] mt-1">
                    {new Date(detail.expires_at).toLocaleDateString("en-IN", {
                      day: "numeric",
                      month: "short",
                      year: "numeric",
                    })}
                  </dd>
                </div>
                <div className="p-3 rounded-2xl bg-[#fffcf8] border border-[#f1e5d8]">
                  <dt className="text-[11px] font-semibold uppercase text-[#88796f]">
                    {detail.min_purchase_amount && Number(detail.min_purchase_amount) > 0
                      ? "Min Order"
                      : "Delivery"}
                  </dt>
                  <dd className="text-xs font-bold text-[#32190f] mt-1">
                    {detail.min_purchase_amount && Number(detail.min_purchase_amount) > 0
                      ? formatMoney(detail.min_purchase_amount, detail.currency)
                      : "Instant Digital Delivery"}
                  </dd>
                </div>
              </dl>

              <div className="space-y-3 pt-2">
                <div>
                  <h2 className="text-sm font-extrabold text-[#32190f]">Validity &amp; Terms</h2>
                  <p className="text-xs sm:text-[13px] text-[#7c6c62] mt-1 leading-relaxed whitespace-pre-line">
                    {detail.terms_and_conditions}
                  </p>
                </div>
                {detail.usage_restrictions && (
                  <div>
                    <h2 className="text-sm font-extrabold text-[#32190f]">Usage Restrictions</h2>
                    <p className="text-xs sm:text-[13px] text-[#7c6c62] mt-1 leading-relaxed whitespace-pre-line">
                      {detail.usage_restrictions}
                    </p>
                  </div>
                )}
                <div className="rounded-2xl bg-[#fff7ed] border border-[#fed7aa] p-3.5 text-xs text-[#7c6c62]">
                  <strong className="text-[#32190f]">Credential Protection:</strong> Encrypted
                  coupon codes and redemption instructions stay sealed until your Razorpay payment
                  is captured.
                </div>
              </div>
            </div>

            {/* Right Column: Pricing & Cart Box */}
            <div className="lg:col-span-5">
              <div className="rounded-2xl bg-[#fffcf8] border border-[#f1e5d8] p-5 sm:p-6 space-y-5">
                <div className="flex items-baseline justify-between gap-2">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wider text-[#88796f]">
                      Asking Price
                    </p>
                    <div className="flex items-baseline gap-2.5 mt-1">
                      <span className="text-3xl font-extrabold text-[#32190f]">
                        {formatMoney(detail.selling_price, detail.currency)}
                      </span>
                      {detail.face_value &&
                        Number(detail.face_value) > Number(detail.selling_price) && (
                          <span className="text-base text-[#88796f] line-through">
                            {formatMoney(detail.face_value, detail.currency)}
                          </span>
                        )}
                    </div>
                  </div>
                  {detail.discount_label && (
                    <span className="px-3 py-1 rounded-full bg-[#e77a00] text-white text-xs font-bold">
                      {detail.discount_label}
                    </span>
                  )}
                </div>

                {detail.available_quantity > 0 && detail.is_purchasable && (
                  <div className="flex items-center justify-between gap-4 py-3 border-y border-[#f1e5d8]">
                    <label htmlFor="detail-qty" className="text-xs font-bold text-[#32190f]">
                      Quantity
                    </label>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        aria-label="Decrease quantity"
                        disabled={quantity <= 1}
                        onClick={() => setQuantity((q) => Math.max(1, q - 1))}
                        className="w-8 h-8 rounded-full border border-[#f1e5d8] bg-white font-bold text-sm disabled:opacity-40"
                      >
                        -
                      </button>
                      <input
                        id="detail-qty"
                        type="number"
                        min={1}
                        max={Math.min(detail.available_quantity, 10)}
                        value={quantity}
                        onChange={(e) => {
                          const v = Math.max(
                            1,
                            Math.min(detail.available_quantity, 10, Number(e.target.value) || 1)
                          );
                          setQuantity(v);
                        }}
                        className="w-12 text-center text-sm font-bold bg-white border border-[#f1e5d8] rounded-lg py-1"
                      />
                      <button
                        type="button"
                        aria-label="Increase quantity"
                        disabled={quantity >= Math.min(detail.available_quantity, 10)}
                        onClick={() =>
                          setQuantity((q) => Math.min(detail.available_quantity, 10, q + 1))
                        }
                        className="w-8 h-8 rounded-full border border-[#f1e5d8] bg-white font-bold text-sm disabled:opacity-40"
                      >
                        +
                      </button>
                    </div>
                  </div>
                )}

                <div className="space-y-2.5">
                  <Button
                    type="button"
                    variant="primary"
                    size="lg"
                    fullWidth
                    disabled={
                      !detail.is_purchasable ||
                      Boolean(detail.starts_at && new Date(detail.starts_at) > new Date()) ||
                      addingToCart
                    }
                    onClick={handleAddToCart}
                  >
                    {addingToCart
                      ? "Adding to Cart..."
                      : detail.starts_at && new Date(detail.starts_at) > new Date()
                      ? "Scheduled Launch (Not Open Yet)"
                      : detail.is_purchasable
                      ? "Add to Cart"
                      : "Sold Out"}
                  </Button>

                  <Button
                    type="button"
                    variant="secondary"
                    size="md"
                    fullWidth
                    disabled={wishlistBusy}
                    onClick={handleToggleWishlist}
                  >
                    {wishlisted ? "Saved in Wishlist ✓" : "Save to Wishlist"}
                  </Button>
                </div>

                {cartNotice && (
                  <div
                    role="status"
                    className={`rounded-2xl p-3.5 text-xs space-y-2 border ${
                      cartNotice.type === "success"
                        ? "bg-[#f6ffed] border-[#b7eb8f] text-[#237804]"
                        : "bg-[#fff1f0] border-[#ffccc7] text-[#cf1322]"
                    }`}
                  >
                    <p className="font-semibold">{cartNotice.text}</p>
                    {cartNotice.type === "success" && (
                      <div className="flex items-center gap-3">
                        <button
                          type="button"
                          onClick={() => router.push("/cart")}
                          className="font-extrabold underline"
                        >
                          View Cart →
                        </button>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Related Coupons */}
          {detail.related_listings.length > 0 && (
            <section className="space-y-3.5">
              <h2 className="text-lg font-extrabold text-[#32190f]">Related Coupons</h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
                {detail.related_listings.map((rel) => (
                  <OfferCard key={rel.id} offer={rel} />
                ))}
              </div>
            </section>
          )}
        </div>
      )}

      <AuthPromptDialog
        open={authPromptOpen}
        title="Sign in to save coupons"
        description="Saving items to your Wishlist requires a verified CouponMart account so they stay synced across devices."
        nextPath={`/coupons/${slug}`}
        onClose={() => setAuthPromptOpen(false)}
      />
    </MarketplaceShell>
  );
}
