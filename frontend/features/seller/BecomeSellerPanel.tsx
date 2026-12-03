"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/Button";
import { useAuth } from "@/features/auth/AuthContext";
import { extractApiError } from "@/features/auth/authService";
import { SellerProfile, sellerService } from "./sellerService";

export function BecomeSellerPanel() {
  const router = useRouter();
  const { user, setSession } = useAuth();

  const [existingProfile, setExistingProfile] = useState<SellerProfile | null>(null);
  const [loadingStatus, setLoadingStatus] = useState(true);

  const [displayNameOverride, setDisplayNameOverride] = useState<string | null>(null);
  const displayName = displayNameOverride ?? user?.full_name ?? "";
  const [bio, setBio] = useState("");
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState<{ type: "error" | "success"; text: string } | null>(null);

  useEffect(() => {
    let active = true;
    sellerService
      .getStatus()
      .then((profile) => {
        if (active) setExistingProfile(profile);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoadingStatus(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleActivate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (submitting) return;
    setMessage(null);

    if (displayName.trim().length < 2) {
      setMessage({ type: "error", text: "Seller display name must be at least 2 characters." });
      return;
    }
    if (!acceptedTerms) {
      setMessage({ type: "error", text: "Please accept the seller responsibilities and platform guidelines." });
      return;
    }

    setSubmitting(true);
    try {
      const res = await sellerService.activate({
        display_name: displayName.trim(),
        bio: bio.trim() || null,
        accepted_seller_terms: acceptedTerms,
      });
      setSession(res.access_token, res.user);
      setExistingProfile(res.seller_profile);
      setMessage({ type: "success", text: res.message });
      window.setTimeout(() => {
        router.push("/dashboard/seller");
      }, 400);
    } catch (err: unknown) {
      const parsed = extractApiError(err, "Unable to activate seller profile right now.");
      setMessage({ type: "error", text: parsed.message });
    } finally {
      setSubmitting(false);
    }
  };

  if (loadingStatus) {
    return (
      <div className="bg-white rounded-3xl border border-[#f1e5d8] p-6 animate-pulse h-44" />
    );
  }

  if (existingProfile) {
    const isPending = existingProfile.seller_status === "PENDING_APPROVAL";
    return (
      <section className="bg-white rounded-3xl border border-[#f1e5d8] p-6 shadow-2xs space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <span className="text-xs font-extrabold uppercase tracking-wider text-[#e77a00]">
              Seller Profile Status
            </span>
            <h2 className="text-xl font-extrabold text-[#32190f] mt-0.5">
              {existingProfile.display_name}
            </h2>
          </div>
          <span
            className={`px-3 py-1 rounded-full text-xs font-bold border ${
              isPending
                ? "bg-[#fff7ed] border-[#fed7aa] text-[#c26300]"
                : "bg-[#f6ffed] border-[#b7eb8f] text-[#237804]"
            }`}
          >
            {isPending ? "Pending Approval" : existingProfile.seller_status}
          </span>
        </div>

        <p className="text-sm text-[#7c6c62]">
          {isPending
            ? "Your seller activation is awaiting approval before you can publish listings."
            : "Your account has active SELLER capabilities while keeping full BUYER access."}
        </p>

        {!isPending && (
          <Button href="/dashboard/seller" variant="primary" size="md">
            Open Seller Dashboard →
          </Button>
        )}
      </section>
    );
  }

  return (
    <section
      id="become-seller"
      className="bg-white rounded-3xl border border-[#f1e5d8] p-6 sm:p-8 shadow-2xs space-y-5 scroll-mt-24"
    >
      <div>
        <span className="inline-block px-3 py-1 rounded-full bg-[#fff7ed] border border-[#fed7aa] text-[11px] font-bold uppercase tracking-wider text-[#e77a00]">
          Become a Seller
        </span>
        <h2 className="text-xl sm:text-2xl font-extrabold text-[#32190f] mt-2">
          Activate Your Seller Workspace
        </h2>
        <p className="text-sm text-[#7c6c62] mt-1 leading-relaxed">
          List eligible gift cards and digital coupons for thousands of CouponMart buyers while
          retaining all your buyer privileges.
        </p>
      </div>

      <div className="rounded-2xl bg-[#fffcf8] border border-[#f1e5d8] p-4 space-y-2 text-xs text-[#7c6c62]">
        <p className="font-bold text-[#32190f]">Seller Responsibilities &amp; Platform Rules</p>
        <ul className="list-disc pl-4 space-y-1">
          <li>Only list legitimate, unexpired coupons that you lawfully own and can transfer.</li>
          <li>Provide accurate face value, asking price, validity terms, and usage restrictions.</li>
          <li>Private coupon codes are encrypted at rest and never exposed publicly before sale.</li>
          <li>Identity KYC document collection is managed separately in a future verification phase.</li>
        </ul>
      </div>

      <form onSubmit={handleActivate} className="space-y-4">
        <div>
          <label
            htmlFor="seller-display-name"
            className="block text-xs font-bold text-[#32190f] mb-1.5"
          >
            Seller Store / Display Name *
          </label>
          <input
            id="seller-display-name"
            type="text"
            required
            minLength={2}
            maxLength={100}
            value={displayName}
            onChange={(e) => setDisplayNameOverride(e.target.value)}
            placeholder="e.g., Sudarshan Deals Store"
            className="w-full px-4 py-2.5 rounded-xl border border-[#f1e5d8] bg-white text-sm outline-none focus:border-[#e77a00] focus:ring-2 focus:ring-[#fed7aa]"
          />
        </div>

        <div>
          <label htmlFor="seller-bio" className="block text-xs font-bold text-[#32190f] mb-1.5">
            Short Description (Optional)
          </label>
          <textarea
            id="seller-bio"
            rows={2}
            maxLength={500}
            value={bio}
            onChange={(e) => setBio(e.target.value)}
            placeholder="Tell buyers what kinds of coupons or gift cards you list..."
            className="w-full px-4 py-2.5 rounded-xl border border-[#f1e5d8] bg-white text-sm outline-none focus:border-[#e77a00] focus:ring-2 focus:ring-[#fed7aa]"
          />
        </div>

        <label className="flex items-start gap-2.5 cursor-pointer text-xs text-[#32190f]">
          <input
            type="checkbox"
            checked={acceptedTerms}
            onChange={(e) => setAcceptedTerms(e.target.checked)}
            className="mt-0.5 rounded border-[#d9c7b6] text-[#e77a00] focus:ring-[#e77a00]"
          />
          <span>
            I confirm that any coupons I list belong to me, are transferable, and follow CouponMart
            seller rules.
          </span>
        </label>

        {message && (
          <p
            role="status"
            className={`text-xs font-semibold ${
              message.type === "success" ? "text-[#389e0d]" : "text-red-600"
            }`}
          >
            {message.text}
          </p>
        )}

        <Button type="submit" variant="primary" size="md" disabled={submitting}>
          {submitting ? "Activating Seller Account..." : "Activate Seller Account →"}
        </Button>
      </form>
    </section>
  );
}
