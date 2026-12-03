"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import dynamic from "next/dynamic";
import Image from "next/image";
import Link from "next/link";
import { Button } from "@/components/ui/Button";
import { extractApiError } from "@/features/auth/authService";
import {
  BrandSummary,
  CatalogProduct,
  CategoryTree,
  OFFER_FORMAT_OPTIONS,
  formatMoney,
  formatOfferFormatLabel,
  marketplaceService,
} from "@/features/marketplace/marketplaceService";
import {
  SellerDashboardSummary,
  SellerInventoryUnit,
  SellerListing,
  SellerOrderLine,
  sellerService,
} from "./sellerService";

const SellerCsvInventoryPanel = dynamic(
  () => import("./SellerCsvInventoryPanel").then((m) => m.SellerCsvInventoryPanel),
  { ssr: false }
);
const SellerEditListingModal = dynamic(
  () => import("./SellerEditListingModal").then((m) => m.SellerEditListingModal),
  { ssr: false }
);

type SellerTab =
  | "overview"
  | "listings"
  | "create"
  | "orders"
  | "inventory"
  | "catalog-requests"
  | "settings";

export function SellerWorkspace() {
  const [activeTab, setActiveTab] = useState<SellerTab>("overview");
  const [summary, setSummary] = useState<SellerDashboardSummary | null>(null);
  const [listings, setListings] = useState<SellerListing[]>([]);
  const [orders, setOrders] = useState<SellerOrderLine[]>([]);
  const [categories, setCategories] = useState<CategoryTree[]>([]);
  const [brands, setBrands] = useState<BrandSummary[]>([]);
  const [products, setProducts] = useState<CatalogProduct[]>([]);

  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  // Create listing form state
  const [categoryId, setCategoryId] = useState<number>(0);
  const [brandId, setBrandId] = useState<number>(0);
  const [productId, setProductId] = useState<string>("");
  const [title, setTitle] = useState("");
  const [shortDesc, setShortDesc] = useState("");
  const [couponType, setCouponType] = useState<
    "GIFT_CARD" | "DISCOUNT_CODE" | "SUBSCRIPTION_CODE" | "CASHBACK_VOUCHER"
  >("GIFT_CARD");
  const [offerFormat, setOfferFormat] = useState("FIXED_VALUE_COUPON");
  const [faceValue, setFaceValue] = useState("");
  const [sellingPrice, setSellingPrice] = useState("");
  const [minPurchaseAmount, setMinPurchaseAmount] = useState("");
  const [discountBadgeText, setDiscountBadgeText] = useState("");
  const [startsAt, setStartsAt] = useState("");
  const [expiresAt, setExpiresAt] = useState("");
  const [terms, setTerms] = useState("");
  const [restrictions, setRestrictions] = useState("");
  const [redemptionInstructions, setRedemptionInstructions] = useState("");
  const [fulfillmentMethod, setFulfillmentMethod] = useState<
    "ENCRYPTED_CODE_VAULT" | "PROMO_ENTITLEMENT"
  >("ENCRYPTED_CODE_VAULT");
  const [transferableConfirmed, setTransferableConfirmed] = useState(false);
  const [codesInput, setCodesInput] = useState("");
  const [publishNow, setPublishNow] = useState(true);
  const [creating, setCreating] = useState(false);
  const [createFeedback, setCreateFeedback] = useState<{
    type: "error" | "success";
    text: string;
  } | null>(null);

  // Listings filter & edit dialog state
  const [listingFilter, setListingFilter] = useState<"all" | "verified" | "showcase">("all");
  const [listingSearch, setListingSearch] = useState("");
  const [deptFilter, setDeptFilter] = useState<string>("all");
  const [editingListing, setEditingListing] = useState<SellerListing | null>(null);

  // Inventory inspector state
  const [selectedListingId, setSelectedListingId] = useState<number | null>(null);
  const [inventoryState, setInventoryState] = useState<{
    listingId: number | null;
    units: SellerInventoryUnit[];
  }>({ listingId: null, units: [] });

  // Settings form state
  const [editDisplayName, setEditDisplayName] = useState("");
  const [editBio, setEditBio] = useState("");
  const [savingSettings, setSavingSettings] = useState(false);
  const [settingsMsg, setSettingsMsg] = useState<string | null>(null);

  const applyWorkspaceSnapshot = useCallback(
    (
      sum: SellerDashboardSummary,
      lst: SellerListing[],
      ord: SellerOrderLine[],
      cats: CategoryTree[],
      brs: BrandSummary[],
      prods: CatalogProduct[]
    ) => {
      setSummary(sum);
      setListings(lst);
      setOrders(ord);
      setCategories(cats);
      setBrands(brs);
      setProducts(prods);
      setEditDisplayName(sum.seller_profile.display_name);
      setEditBio(sum.seller_profile.bio || "");
      setCategoryId((prev) => (prev === 0 && cats.length > 0 ? cats[0].id : prev));
      setBrandId((prev) => (prev === 0 && brs.length > 0 ? brs[0].id : prev));
      setSelectedListingId((prev) => (prev === null && lst.length > 0 ? lst[0].id : prev));
    },
    []
  );

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    try {
      const [sum, lst, ord, cats, brs, prods] = await Promise.all([
        sellerService.getDashboard(),
        sellerService.getListings(true),
        sellerService.getOrders(),
        marketplaceService.getCategories(),
        marketplaceService.getBrands(),
        marketplaceService.getProducts(),
      ]);
      applyWorkspaceSnapshot(sum, lst, ord, cats, brs, prods);
    } catch (err: unknown) {
      const parsed = extractApiError(err, "Unable to load Seller Workspace.");
      setLoadError(parsed.message);
    } finally {
      setLoading(false);
    }
  }, [applyWorkspaceSnapshot]);

  useEffect(() => {
    let active = true;
    Promise.all([
      sellerService.getDashboard(),
      sellerService.getListings(true),
      sellerService.getOrders(),
      marketplaceService.getCategories(),
      marketplaceService.getBrands(),
      marketplaceService.getProducts(),
    ])
      .then(([sum, lst, ord, cats, brs, prods]) => {
        if (!active) return;
        applyWorkspaceSnapshot(sum, lst, ord, cats, brs, prods);
        setLoadError(null);
      })
      .catch((err: unknown) => {
        if (!active) return;
        const parsed = extractApiError(err, "Unable to load Seller Workspace.");
        setLoadError(parsed.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [applyWorkspaceSnapshot]);

  const refreshSelectedInventory = useCallback(
    async (updatedListing?: SellerListing) => {
      if (updatedListing) {
        setListings((prev) =>
          prev.map((row) => (row.id === updatedListing.id ? updatedListing : row))
        );
      }
      await loadWorkspace();
      if (selectedListingId) {
        try {
          const units = await sellerService.getListingInventory(selectedListingId);
          setInventoryState({ listingId: selectedListingId, units });
        } catch {
          setInventoryState({ listingId: selectedListingId, units: [] });
        }
      }
    },
    [loadWorkspace, selectedListingId]
  );

  useEffect(() => {
    if (activeTab !== "inventory" || !selectedListingId) return;
    let active = true;
    sellerService
      .getListingInventory(selectedListingId)
      .then((units) => {
        if (active) setInventoryState({ listingId: selectedListingId, units });
      })
      .catch(() => {
        if (active) setInventoryState({ listingId: selectedListingId, units: [] });
      });
    return () => {
      active = false;
    };
  }, [activeTab, selectedListingId]);

  const inventoryLoading =
    activeTab === "inventory" &&
    selectedListingId !== null &&
    inventoryState.listingId !== selectedListingId;
  const inventoryUnits =
    selectedListingId !== null && inventoryState.listingId === selectedListingId
      ? inventoryState.units
      : [];

  const flatCategories = useMemo(() => {
    const items: { id: number; label: string }[] = [];
    categories.forEach((dept) => {
      items.push({ id: dept.id, label: dept.name });
      dept.children.forEach((sub) => {
        items.push({ id: sub.id, label: `${dept.name} › ${sub.name}` });
      });
    });
    return items;
  }, [categories]);

  const filteredProducts = useMemo(
    () => products.filter((p) => p.brand_id === brandId),
    [products, brandId]
  );

  const filteredListings = useMemo(() => {
    const q = listingSearch.trim().toLowerCase();
    return listings.filter((lst) => {
      if (listingFilter === "verified" && lst.is_sample_showcase) return false;
      if (listingFilter === "showcase" && !lst.is_sample_showcase) return false;
      if (deptFilter !== "all") {
        const selectedDept = categories.find((d) => String(d.id) === deptFilter);
        const allowedIds = new Set<number>();
        if (selectedDept) {
          allowedIds.add(selectedDept.id);
          selectedDept.children.forEach((c) => allowedIds.add(c.id));
        }
        if (!allowedIds.has(lst.category.id)) return false;
      }
      if (q) {
        const hay = `${lst.title} ${lst.brand.name} ${lst.category.name}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [listings, listingFilter, deptFilter, listingSearch, categories]);

  const parsedCodes = useMemo(
    () =>
      codesInput
        .split(/\r?\n/)
        .map((s) => s.trim())
        .filter(Boolean),
    [codesInput]
  );

  const handleCreateListing = async (e: React.FormEvent) => {
    e.preventDefault();
    if (creating) return;
    setCreateFeedback(null);

    if (parsedCodes.length === 0) {
      setCreateFeedback({
        type: "error",
        text: "Enter at least one coupon code (one code per line) matching your quantity.",
      });
      return;
    }

    const parsedSell = Number(sellingPrice);
    if (!Number.isFinite(parsedSell) || parsedSell <= 0) {
      setCreateFeedback({ type: "error", text: "Selling price must be greater than zero." });
      return;
    }
    const parsedFace = faceValue.trim() ? Number(faceValue) : null;
    if (parsedFace !== null && (!Number.isFinite(parsedFace) || parsedFace < parsedSell)) {
      setCreateFeedback({ type: "error", text: "Face value must be at least the selling price." });
      return;
    }
    const parsedMinPurchase = minPurchaseAmount.trim() ? Number(minPurchaseAmount) : null;
    if (parsedMinPurchase !== null && (!Number.isFinite(parsedMinPurchase) || parsedMinPurchase < 0)) {
      setCreateFeedback({ type: "error", text: "Minimum purchase amount cannot be negative." });
      return;
    }
    if (!expiresAt) {
      setCreateFeedback({ type: "error", text: "Please choose a future expiry date." });
      return;
    }
    if (!transferableConfirmed) {
      setCreateFeedback({
        type: "error",
        text: "You must confirm ownership and transferability eligibility.",
      });
      return;
    }

    setCreating(true);
    try {
      const created = await sellerService.createListing({
        category_id: categoryId,
        brand_id: brandId,
        catalog_product_id: productId ? Number(productId) : null,
        title: title.trim(),
        short_description: shortDesc.trim(),
        coupon_type: couponType,
        offer_format: offerFormat,
        face_value: parsedFace,
        selling_price: parsedSell,
        min_purchase_amount: parsedMinPurchase,
        discount_badge_text: discountBadgeText.trim() || null,
        starts_at: startsAt ? new Date(`${startsAt}T00:00:00Z`).toISOString() : null,
        expires_at: new Date(`${expiresAt}T23:59:59Z`).toISOString(),
        terms_and_conditions: terms.trim(),
        usage_restrictions: restrictions.trim() || null,
        redemption_instructions: redemptionInstructions.trim() || null,
        fulfillment_method: fulfillmentMethod,
        is_transferable_declared: transferableConfirmed,
        coupon_codes: parsedCodes,
        publish_immediately: publishNow,
      });

      setCreateFeedback({
        type: "success",
        text: `Listing "${created.title}" created with status ${created.listing_status}!`,
      });
      setTitle("");
      setShortDesc("");
      setFaceValue("");
      setSellingPrice("");
      setMinPurchaseAmount("");
      setDiscountBadgeText("");
      setStartsAt("");
      setExpiresAt("");
      setTerms("");
      setRestrictions("");
      setRedemptionInstructions("");
      setTransferableConfirmed(false);
      setCodesInput("");
      await loadWorkspace();
      setSelectedListingId(created.id);
      setActiveTab("listings");
    } catch (err: unknown) {
      const parsed = extractApiError(err, "Failed to create coupon listing.");
      setCreateFeedback({ type: "error", text: parsed.message });
    } finally {
      setCreating(false);
    }
  };

  const handleToggleListingStatus = async (listing: SellerListing) => {
    const nextStatus = listing.listing_status === "ACTIVE" ? "PAUSED" : "ACTIVE";
    try {
      const updated = await sellerService.updateListing(listing.id, { listing_status: nextStatus });
      setListings((prev) => prev.map((row) => (row.id === listing.id ? updated : row)));
      await loadWorkspace();
    } catch (err: unknown) {
      const parsed = extractApiError(err, "Unable to change listing status.");
      setLoadError(parsed.message);
    }
  };

  const handleSaveSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    if (savingSettings) return;
    setSavingSettings(true);
    setSettingsMsg(null);
    try {
      const updated = await sellerService.updateProfile({
        display_name: editDisplayName.trim(),
        bio: editBio.trim() || null,
      });
      setSummary((prev) => (prev ? { ...prev, seller_profile: updated } : prev));
      setSettingsMsg("Seller profile updated.");
    } catch (err: unknown) {
      const parsed = extractApiError(err, "Could not update seller settings.");
      setSettingsMsg(parsed.message);
    } finally {
      setSavingSettings(false);
    }
  };

  if (loading && !summary) {
    return (
      <div className="bg-white rounded-3xl border border-[#f1e5d8] p-10 text-center text-sm text-[#7c6c62]">
        Loading Seller Dashboard...
      </div>
    );
  }

  if (loadError && !summary) {
    return (
      <div className="bg-white rounded-3xl border border-[#ffccc7] p-8 text-center space-y-3">
        <h2 className="text-lg font-extrabold text-[#32190f]">Seller Profile Unavailable</h2>
        <p className="text-sm text-[#7c6c62]">{loadError}</p>
        <Button href="/dashboard?tab=become-seller" variant="primary" size="md">
          Complete Seller Activation
        </Button>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
      {/* Seller Navigation Sidebar */}
      <aside className="lg:col-span-3 bg-white rounded-3xl border border-[#f1e5d8] p-4 shadow-2xs space-y-2">
        <div className="px-3 py-2 border-b border-[#f8efe5]">
          <p className="text-[11px] font-bold uppercase tracking-wider text-[#e77a00]">
            Seller Workspace
          </p>
          <p className="text-sm font-extrabold text-[#32190f] truncate">
            {summary?.seller_profile.display_name}
          </p>
        </div>

        <nav aria-label="Seller workspace sections" className="space-y-1">
          {[
            { id: "overview", label: "Overview" },
            { id: "listings", label: `My Listings (${summary?.total_listings ?? 0})` },
            { id: "create", label: "+ Create Listing" },
            { id: "orders", label: `Orders & Sales (${summary?.total_orders_count ?? 0})` },
            { id: "inventory", label: "Inventory Vault" },
            { id: "catalog-requests", label: "Catalog Requests" },
            { id: "settings", label: "Settings" },
          ].map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => setActiveTab(item.id as SellerTab)}
              className={`w-full text-left px-3.5 py-2.5 rounded-xl text-[13px] font-semibold transition-colors ${
                activeTab === item.id
                  ? "bg-[#e77a00] text-white"
                  : "text-[#32190f] hover:bg-[#fff7ed] hover:text-[#e77a00]"
              }`}
            >
              {item.label}
            </button>
          ))}
        </nav>

        <div className="pt-2 border-t border-[#f8efe5]">
          <Link
            href="/"
            className="block px-3.5 py-2 rounded-xl text-[13px] font-bold text-[#7c6c62] hover:bg-[#fff7ed] hover:text-[#e77a00]"
          >
            ← Back to Marketplace
          </Link>
        </div>
      </aside>

      {/* Main Seller Panel Content */}
      <div className="lg:col-span-9 space-y-5">
        {loadError && (
          <div role="alert" className="rounded-2xl bg-[#fff1f0] border border-[#ffccc7] p-4 text-xs text-[#cf1322] font-semibold">
            {loadError}
          </div>
        )}

        {activeTab === "overview" && summary && (
          <div className="space-y-5">
            <div className="bg-white rounded-3xl border border-[#f1e5d8] p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <h2 className="text-xl font-extrabold text-[#32190f]">Seller Overview</h2>
                <p className="text-xs text-[#7c6c62] mt-1">
                  Real-time verified listing and inventory counts persisted in PostgreSQL.
                </p>
              </div>
              <Button type="button" variant="primary" size="md" onClick={() => setActiveTab("create")}>
                + Create Coupon Listing
              </Button>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4">
              {[
                { label: "Verified Listings", val: summary.total_listings },
                { label: "Merchant Available Units", val: summary.total_available_units },
                { label: "Merchant Reserved Units", val: summary.total_reserved_units },
                { label: "Merchant Sold Units", val: summary.total_sold_units },
                { label: "Catalog Entitlement Offers", val: summary.showcase_listings || 0 },
                { label: "Entitlement Available", val: summary.internal_available_units || 0 },
                { label: "Entitlement Sold", val: summary.internal_sold_units || 0 },
                { label: "Seller Orders", val: summary.total_orders_count },
              ].map((stat) => (
                <div
                  key={stat.label}
                  className="bg-white rounded-2xl border border-[#f1e5d8] p-4 shadow-2xs"
                >
                  <p className="text-[11px] font-bold uppercase tracking-wider text-[#88796f]">
                    {stat.label}
                  </p>
                  <p className="text-2xl font-extrabold text-[#32190f] mt-1">{stat.val}</p>
                </div>
              ))}
            </div>

            {typeof summary.showcase_listings === "number" && summary.showcase_listings > 0 && (
              <div className="rounded-2xl bg-[#fff7ed] border border-[#fed7aa] p-4 text-xs text-[#7c6c62] flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <strong className="text-[#b45309]">
                    CouponMart Promotional Entitlements ({summary.showcase_listings} Offers):
                  </strong>{" "}
                  Internal entitlement stock ({summary.internal_available_units || 0} units available)
                  stays strictly isolated from verified merchant CSV stock (
                  {summary.total_available_units} units). Upload merchant coupon codes via CSV anytime
                  to convert an offer to Merchant Code Vault fulfillment.
                </div>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => {
                    setListingFilter("showcase");
                    setActiveTab("listings");
                  }}
                >
                  Manage Catalog Offers →
                </Button>
              </div>
            )}

            {summary.total_listings === 0 && (
              <div className="bg-white rounded-3xl border border-[#f1e5d8] p-8 text-center space-y-2">
                <h3 className="text-base font-extrabold text-[#32190f]">
                  No merchant CSV listings yet
                </h3>
                <p className="text-xs text-[#7c6c62]">
                  Create a merchant listing with encrypted voucher codes or convert an entitlement
                  offer after uploading codes via CSV.
                </p>
              </div>
            )}
          </div>
        )}

        {activeTab === "listings" && (
          <div className="bg-white rounded-3xl border border-[#f1e5d8] p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-xl font-extrabold text-[#32190f]">My Coupon Listings</h2>
                <p className="text-xs text-[#7c6c62]">
                  Manage merchant voucher listings and CouponMart entitlement entries (
                  {filteredListings.length} shown).
                </p>
              </div>
              <Button type="button" variant="primary" size="sm" onClick={() => setActiveTab("create")}>
                + New Listing
              </Button>
            </div>

            <div className="flex flex-wrap items-center gap-2 pt-1">
              {(
                [
                  { id: "all", label: `All (${listings.length})` },
                  {
                    id: "verified",
                    label: `Merchant Vault (${listings.filter((l) => !l.is_sample_showcase).length})`,
                  },
                  {
                    id: "showcase",
                    label: `Entitlement Catalog (${listings.filter((l) => l.is_sample_showcase).length})`,
                  },
                ] as const
              ).map((pill) => (
                <button
                  key={pill.id}
                  type="button"
                  onClick={() => setListingFilter(pill.id)}
                  className={`px-3 py-1.5 rounded-full text-xs font-bold border transition-colors ${
                    listingFilter === pill.id
                      ? "bg-[#32190f] text-white border-[#32190f]"
                      : "bg-[#fffcf8] text-[#7c6c62] border-[#f1e5d8] hover:border-[#fed7aa]"
                  }`}
                >
                  {pill.label}
                </button>
              ))}

              <input
                type="search"
                aria-label="Filter listings by title or brand"
                value={listingSearch}
                onChange={(e) => setListingSearch(e.target.value)}
                placeholder="Search title or brand..."
                className="px-3 py-1.5 rounded-full border border-[#f1e5d8] bg-[#fffcf8] text-xs min-w-[180px]"
              />

              <select
                aria-label="Filter listings by department"
                value={deptFilter}
                onChange={(e) => setDeptFilter(e.target.value)}
                className="px-3 py-1.5 rounded-full border border-[#f1e5d8] bg-[#fffcf8] text-xs font-semibold"
              >
                <option value="all">All Departments</option>
                {categories.map((dept) => (
                  <option key={dept.id} value={dept.id}>
                    {dept.name}
                  </option>
                ))}
              </select>
            </div>

            {filteredListings.length === 0 ? (
              <p className="text-sm text-[#7c6c62] py-6 text-center">
                No listings match the selected filters.
              </p>
            ) : (
              <div className="space-y-3">
                {filteredListings.map((lst) => (
                  <div
                    key={lst.id}
                    className="rounded-2xl border border-[#f1e5d8] bg-[#fffcf8] p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-4"
                  >
                    <div className="space-y-1 min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-xs font-bold text-[#e77a00]">{lst.brand.name}</span>
                        <span className="text-[11px] font-semibold text-[#7c6c62]">
                          {lst.category.name}
                        </span>
                        <span className="px-2 py-0.5 rounded-full bg-white border border-[#f1e5d8] text-[10.5px] font-semibold text-[#7c6c62]">
                          {formatOfferFormatLabel(lst.offer_format)}
                        </span>
                        {lst.is_sample_showcase ? (
                          <span className="px-2 py-0.5 rounded-full text-[10.5px] font-bold border bg-[#fff7ed] border-[#fed7aa] text-[#b45309]">
                            Promo Entitlement
                          </span>
                        ) : (
                          <span
                            className={`px-2 py-0.5 rounded-full text-[10.5px] font-bold border ${
                              lst.listing_status === "ACTIVE"
                                ? "bg-[#f6ffed] border-[#b7eb8f] text-[#237804]"
                                : "bg-[#fff7ed] border-[#fed7aa] text-[#c26300]"
                            }`}
                          >
                            {lst.listing_status}
                          </span>
                        )}
                      </div>
                      <h3 className="text-sm font-extrabold text-[#32190f]">{lst.title}</h3>
                      <p className="text-xs text-[#7c6c62]">
                        {formatMoney(lst.selling_price, lst.currency)} •{" "}
                        {lst.is_sample_showcase ? (
                          <>
                            Internal: {lst.internal_available_quantity || 0} avail •{" "}
                            {lst.internal_reserved_quantity || 0} res •{" "}
                            {lst.internal_sold_quantity || 0} sold | Merchant CSV:{" "}
                            {lst.available_quantity}
                          </>
                        ) : (
                          <>
                            {lst.available_quantity} available • {lst.reserved_quantity} reserved •{" "}
                            {lst.sold_quantity} sold • {lst.expired_quantity || 0} expired
                          </>
                        )}
                      </p>
                    </div>

                    <div className="flex flex-wrap items-center gap-2 shrink-0">
                      <button
                        type="button"
                        onClick={() => setEditingListing(lst)}
                        className="px-3 py-1.5 rounded-full border border-[#f1e5d8] bg-white text-xs font-bold text-[#32190f] hover:border-[#fed7aa]"
                      >
                        Edit Details
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setSelectedListingId(lst.id);
                          setActiveTab("inventory");
                        }}
                        className="px-3 py-1.5 rounded-full border border-[#f1e5d8] bg-white text-xs font-bold text-[#7c6c62] hover:border-[#fed7aa]"
                      >
                        CSV / Inventory
                      </button>
                      {lst.is_sample_showcase ? (
                        <button
                          type="button"
                          onClick={() => {
                            setSelectedListingId(lst.id);
                            setActiveTab("inventory");
                          }}
                          className="px-3 py-1.5 rounded-full bg-[#fff7ed] border border-[#fed7aa] text-xs font-bold text-[#b45309]"
                        >
                          {lst.eligible_for_conversion
                            ? "Convert to Purchasable"
                            : "Upload Stock to Convert"}
                        </button>
                      ) : (
                        <>
                          {lst.listing_status === "ACTIVE" && (
                            <Link
                              href={`/coupons/${lst.slug}`}
                              className="px-3 py-1.5 rounded-full border border-[#f1e5d8] bg-white text-xs font-bold text-[#32190f] hover:border-[#fed7aa]"
                            >
                              View Public
                            </Link>
                          )}
                          {(lst.listing_status === "ACTIVE" ||
                            lst.listing_status === "PAUSED" ||
                            lst.listing_status === "DRAFT") && (
                            <button
                              type="button"
                              onClick={() => handleToggleListingStatus(lst)}
                              className="px-3 py-1.5 rounded-full bg-[#fff7ed] border border-[#fed7aa] text-xs font-bold text-[#e77a00]"
                            >
                              {lst.listing_status === "ACTIVE" ? "Pause" : "Publish"}
                            </button>
                          )}
                        </>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {activeTab === "create" && (
          <div className="bg-white rounded-3xl border border-[#f1e5d8] p-6 space-y-5">
            <div>
              <h2 className="text-xl font-extrabold text-[#32190f]">Create Coupon Listing</h2>
              <p className="text-xs text-[#7c6c62] mt-1">
                Select an existing approved category, brand, and product. Coupon codes are encrypted
                at rest and never returned publicly.
              </p>
            </div>

            <form onSubmit={handleCreateListing} className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label htmlFor="lst-cat" className="block text-xs font-bold mb-1">
                    Department / Category *
                  </label>
                  <select
                    id="lst-cat"
                    value={categoryId}
                    onChange={(e) => setCategoryId(Number(e.target.value))}
                    className="w-full px-3 py-2.5 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] text-xs font-semibold"
                  >
                    {flatCategories.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="lst-brand" className="block text-xs font-bold mb-1">
                    Approved Brand *
                  </label>
                  <div className="flex items-center gap-2">
                    {(() => {
                      const activeBrand = brands.find((b) => b.id === brandId);
                      if (!activeBrand?.logo_url) return null;
                      return (
                        <div className="w-10 h-10 rounded-xl border border-[#f1e5d8] bg-white flex items-center justify-center p-1 shrink-0">
                          <Image
                            src={activeBrand.logo_url}
                            alt={`${activeBrand.name} logo`}
                            width={32}
                            height={32}
                            className="max-h-7 w-auto object-contain"
                          />
                        </div>
                      );
                    })()}
                    <select
                      id="lst-brand"
                      value={brandId}
                      onChange={(e) => {
                        setBrandId(Number(e.target.value));
                        setProductId("");
                      }}
                      className="w-full px-3 py-2.5 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] text-xs font-semibold"
                    >
                      {brands.map((b) => (
                        <option key={b.id} value={b.id}>
                          {b.name}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div>
                  <label htmlFor="lst-prod" className="block text-xs font-bold mb-1">
                    Catalog Product (Optional)
                  </label>
                  <select
                    id="lst-prod"
                    value={productId}
                    onChange={(e) => setProductId(e.target.value)}
                    className="w-full px-3 py-2.5 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] text-xs font-semibold"
                  >
                    <option value="">General Brand Voucher</option>
                    {filteredProducts.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label htmlFor="lst-title" className="block text-xs font-bold mb-1">
                    Coupon Title *
                  </label>
                  <input
                    id="lst-title"
                    type="text"
                    required
                    minLength={4}
                    maxLength={160}
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    placeholder="e.g., ₹500 Amazon Pay E-Gift Card"
                    className="w-full px-3.5 py-2.5 rounded-xl border border-[#f1e5d8] text-sm"
                  />
                </div>
                <div>
                  <label htmlFor="lst-type" className="block text-xs font-bold mb-1">
                    Coupon Type *
                  </label>
                  <select
                    id="lst-type"
                    value={couponType}
                    onChange={(e) =>
                      setCouponType(
                        e.target.value as
                          | "GIFT_CARD"
                          | "DISCOUNT_CODE"
                          | "SUBSCRIPTION_CODE"
                          | "CASHBACK_VOUCHER"
                      )
                    }
                    className="w-full px-3 py-2.5 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] text-xs font-semibold"
                  >
                    <option value="GIFT_CARD">Gift Card</option>
                    <option value="DISCOUNT_CODE">Discount Code</option>
                    <option value="SUBSCRIPTION_CODE">Subscription Code</option>
                    <option value="CASHBACK_VOUCHER">Cashback Voucher</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label htmlFor="lst-format" className="block text-xs font-bold mb-1">
                    Offer Format *
                  </label>
                  <select
                    id="lst-format"
                    value={offerFormat}
                    onChange={(e) => setOfferFormat(e.target.value)}
                    className="w-full px-3 py-2.5 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] text-xs font-semibold"
                  >
                    {OFFER_FORMAT_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label htmlFor="lst-badge" className="block text-xs font-bold mb-1">
                    Badge Text (Optional)
                  </label>
                  <input
                    id="lst-badge"
                    type="text"
                    maxLength={48}
                    value={discountBadgeText}
                    onChange={(e) => setDiscountBadgeText(e.target.value)}
                    placeholder="Flat Rs 500 Off"
                    className="w-full px-3.5 py-2.5 rounded-xl border border-[#f1e5d8] text-xs"
                  />
                </div>
                <div>
                  <label htmlFor="lst-fulfill" className="block text-xs font-bold mb-1">
                    Fulfillment Mode
                  </label>
                  <select
                    id="lst-fulfill"
                    value={fulfillmentMethod}
                    onChange={(e) =>
                      setFulfillmentMethod(
                        e.target.value as "ENCRYPTED_CODE_VAULT" | "PROMO_ENTITLEMENT"
                      )
                    }
                    className="w-full px-3 py-2.5 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] text-xs font-semibold"
                  >
                    <option value="ENCRYPTED_CODE_VAULT">Encrypted Code Vault</option>
                    <option value="PROMO_ENTITLEMENT">Promo Entitlement</option>
                  </select>
                </div>
              </div>

              <div>
                <label htmlFor="lst-desc" className="block text-xs font-bold mb-1">
                  Short Public Summary *
                </label>
                <input
                  id="lst-desc"
                  type="text"
                  required
                  minLength={10}
                  maxLength={300}
                  value={shortDesc}
                  onChange={(e) => setShortDesc(e.target.value)}
                  placeholder="Describe what buyers get and key eligibility..."
                  className="w-full px-3.5 py-2.5 rounded-xl border border-[#f1e5d8] text-sm"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-5 gap-3">
                <div>
                  <label htmlFor="lst-face" className="block text-xs font-bold mb-1">
                    Face Value (INR)
                  </label>
                  <input
                    id="lst-face"
                    type="number"
                    min={1}
                    step="0.01"
                    value={faceValue}
                    onChange={(e) => setFaceValue(e.target.value)}
                    placeholder="500"
                    className="w-full px-3.5 py-2.5 rounded-xl border border-[#f1e5d8] text-sm"
                  />
                </div>
                <div>
                  <label htmlFor="lst-price" className="block text-xs font-bold mb-1">
                    Selling Price *
                  </label>
                  <input
                    id="lst-price"
                    type="number"
                    required
                    min={1}
                    step="0.01"
                    value={sellingPrice}
                    onChange={(e) => setSellingPrice(e.target.value)}
                    placeholder="425"
                    className="w-full px-3.5 py-2.5 rounded-xl border border-[#f1e5d8] text-sm"
                  />
                </div>
                <div>
                  <label htmlFor="lst-minspend" className="block text-xs font-bold mb-1">
                    Min Purchase
                  </label>
                  <input
                    id="lst-minspend"
                    type="number"
                    min={0}
                    step="0.01"
                    value={minPurchaseAmount}
                    onChange={(e) => setMinPurchaseAmount(e.target.value)}
                    placeholder="0"
                    className="w-full px-3.5 py-2.5 rounded-xl border border-[#f1e5d8] text-sm"
                  />
                </div>
                <div>
                  <label htmlFor="lst-start" className="block text-xs font-bold mb-1">
                    Starts At
                  </label>
                  <input
                    id="lst-start"
                    type="date"
                    value={startsAt}
                    onChange={(e) => setStartsAt(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-[#f1e5d8] text-sm"
                  />
                </div>
                <div>
                  <label htmlFor="lst-exp" className="block text-xs font-bold mb-1">
                    Expiry Date *
                  </label>
                  <input
                    id="lst-exp"
                    type="date"
                    required
                    value={expiresAt}
                    onChange={(e) => setExpiresAt(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-[#f1e5d8] text-sm"
                  />
                </div>
              </div>

              <div>
                <label htmlFor="lst-redeem" className="block text-xs font-bold mb-1">
                  Buyer Redemption Instructions (Optional; sealed until payment)
                </label>
                <textarea
                  id="lst-redeem"
                  rows={2}
                  value={redemptionInstructions}
                  onChange={(e) => setRedemptionInstructions(e.target.value)}
                  placeholder="Step-by-step redemption instructions unlocked only after verified payment..."
                  className="w-full px-3.5 py-2 rounded-xl border border-[#f1e5d8] text-xs"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label htmlFor="lst-terms" className="block text-xs font-bold mb-1">
                    Terms &amp; Conditions *
                  </label>
                  <textarea
                    id="lst-terms"
                    required
                    rows={3}
                    minLength={10}
                    value={terms}
                    onChange={(e) => setTerms(e.target.value)}
                    placeholder="Official redemption process and minimum spend conditions..."
                    className="w-full px-3.5 py-2 rounded-xl border border-[#f1e5d8] text-xs"
                  />
                </div>
                <div>
                  <label htmlFor="lst-rest" className="block text-xs font-bold mb-1">
                    Usage Restrictions (Optional)
                  </label>
                  <textarea
                    id="lst-rest"
                    rows={3}
                    value={restrictions}
                    onChange={(e) => setRestrictions(e.target.value)}
                    placeholder="Single-use, region limits, non-combinable exclusions..."
                    className="w-full px-3.5 py-2 rounded-xl border border-[#f1e5d8] text-xs"
                  />
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between mb-1">
                  <label htmlFor="lst-codes" className="text-xs font-bold">
                    Private Coupon Codes (1 code per line; determines quantity) *
                  </label>
                  <span className="text-[11px] font-bold text-[#e77a00]">
                    Quantity detected: {parsedCodes.length}
                  </span>
                </div>
                <textarea
                  id="lst-codes"
                  rows={3}
                  required
                  value={codesInput}
                  onChange={(e) => setCodesInput(e.target.value)}
                  placeholder={"AMZN-CODE-1111\nAMZN-CODE-2222"}
                  className="w-full px-3.5 py-2 rounded-xl border border-[#f1e5d8] font-mono text-xs"
                />
              </div>

              <div className="flex flex-col gap-2 text-xs text-[#32190f]">
                <label className="flex items-start gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={transferableConfirmed}
                    onChange={(e) => setTransferableConfirmed(e.target.checked)}
                    className="mt-0.5 rounded border-[#d9c7b6] text-[#e77a00]"
                  />
                  <span>
                    I declare these coupon codes are unused, transferable, and valid through the
                    stated expiry date.
                  </span>
                </label>

                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={publishNow}
                    onChange={(e) => setPublishNow(e.target.checked)}
                    className="rounded border-[#d9c7b6] text-[#e77a00]"
                  />
                  <span>
                    Publish immediately to marketplace (otherwise saved as Draft)
                  </span>
                </label>
              </div>

              {createFeedback && (
                <p
                  role="status"
                  className={`text-xs font-semibold ${
                    createFeedback.type === "success" ? "text-[#389e0d]" : "text-red-600"
                  }`}
                >
                  {createFeedback.text}
                </p>
              )}

              <Button type="submit" variant="primary" size="md" disabled={creating}>
                {creating
                  ? "Encrypting & Saving Listing..."
                  : publishNow
                  ? "Publish Coupon Listing"
                  : "Save Listing Draft"}
              </Button>
            </form>
          </div>
        )}

        {activeTab === "orders" && (
          <div className="bg-white rounded-3xl border border-[#f1e5d8] p-6 space-y-4">
            <h2 className="text-xl font-extrabold text-[#32190f]">Orders &amp; Reservations</h2>
            {orders.length === 0 ? (
              <p className="text-sm text-[#7c6c62] py-6 text-center">
                No buyer orders for your listings yet.
              </p>
            ) : (
              <div className="space-y-3">
                {orders.map((ord) => (
                  <div
                    key={`${ord.order_id}-${ord.listing_id}`}
                    className="rounded-2xl border border-[#f1e5d8] bg-[#fffcf8] p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                  >
                    <div>
                      <p className="text-xs font-bold text-[#e77a00]">
                        {ord.order_number} • {ord.order_status}
                      </p>
                      <p className="text-sm font-extrabold text-[#32190f]">
                        {ord.quantity} × {ord.brand_name} — {ord.listing_title}
                      </p>
                      <p className="text-xs text-[#7c6c62]">Payment: {ord.payment_status}</p>
                    </div>
                    <span className="text-sm font-extrabold text-[#32190f]">
                      {formatMoney(ord.line_total)}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {activeTab === "inventory" && (() => {
          const selectedListing = listings.find((l) => l.id === selectedListingId) || null;
          return (
            <div className="bg-white rounded-3xl border border-[#f1e5d8] p-6 space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="text-xl font-extrabold text-[#32190f]">
                    Encrypted Inventory Vault &amp; CSV Upload
                  </h2>
                  <p className="text-xs text-[#7c6c62]">
                    Download the CSV template, validate coupon rows before saving, and inspect
                    encrypted vault units.
                  </p>
                </div>
                {listings.length > 0 && (
                  <select
                    aria-label="Select listing for inventory"
                    value={selectedListingId || ""}
                    onChange={(e) => setSelectedListingId(Number(e.target.value))}
                    className="px-3 py-2 rounded-xl border border-[#f1e5d8] bg-[#fffcf8] text-xs font-semibold max-w-full sm:max-w-xs"
                  >
                    {listings.map((lst) => (
                      <option key={lst.id} value={lst.id}>
                        {lst.title} ({lst.is_sample_showcase ? "Entitlement" : lst.listing_status})
                      </option>
                    ))}
                  </select>
                )}
              </div>

              {!selectedListing ? (
                <p className="text-sm text-[#7c6c62] py-6 text-center">
                  Select or create a listing first to upload CSV codes or inspect encrypted units.
                </p>
              ) : (
                <SellerCsvInventoryPanel
                  key={selectedListing.id}
                  listing={selectedListing}
                  units={inventoryUnits}
                  loadingUnits={inventoryLoading}
                  onInventoryChanged={refreshSelectedInventory}
                />
              )}
            </div>
          );
        })()}

        {activeTab === "catalog-requests" && (
          <div className="bg-white rounded-3xl border border-[#f1e5d8] p-6 space-y-3">
            <h2 className="text-xl font-extrabold text-[#32190f]">Catalog Requests</h2>
            <p className="text-sm text-[#7c6c62] leading-relaxed">
              New brand or product catalog request submissions require Admin Catalog Review, which is
              scheduled for the upcoming Admin Dashboard phase. Sellers currently choose from
              existing approved departments, brands, and catalog products when creating listings.
            </p>
          </div>
        )}

        {activeTab === "settings" && (
          <div className="bg-white rounded-3xl border border-[#f1e5d8] p-6 space-y-4">
            <h2 className="text-xl font-extrabold text-[#32190f]">Seller Settings</h2>
            <form onSubmit={handleSaveSettings} className="space-y-3 max-w-lg">
              <div>
                <label htmlFor="s-name" className="block text-xs font-bold mb-1">
                  Display Name
                </label>
                <input
                  id="s-name"
                  type="text"
                  required
                  minLength={2}
                  maxLength={100}
                  value={editDisplayName}
                  onChange={(e) => setEditDisplayName(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-[#f1e5d8] text-sm"
                />
              </div>
              <div>
                <label htmlFor="s-bio" className="block text-xs font-bold mb-1">
                  Store Bio
                </label>
                <textarea
                  id="s-bio"
                  rows={3}
                  value={editBio}
                  onChange={(e) => setEditBio(e.target.value)}
                  className="w-full px-3.5 py-2 rounded-xl border border-[#f1e5d8] text-sm"
                />
              </div>
              {settingsMsg && <p className="text-xs font-semibold text-[#e77a00]">{settingsMsg}</p>}
              <Button type="submit" variant="primary" size="md" disabled={savingSettings}>
                {savingSettings ? "Saving..." : "Save Seller Settings"}
              </Button>
            </form>
          </div>
        )}
      </div>

      {editingListing && (
        <SellerEditListingModal
          listing={editingListing}
          categories={flatCategories}
          brands={brands}
          products={products}
          onClose={() => setEditingListing(null)}
          onSaved={refreshSelectedInventory}
        />
      )}
    </div>
  );
}
