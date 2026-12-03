"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/Button";
import { useAuth } from "@/features/auth/AuthContext";
import { authService, extractApiError } from "@/features/auth/authService";
import { MarketplaceShell } from "@/features/marketplace/MarketplaceShell";
import { BecomeSellerPanel } from "@/features/seller/BecomeSellerPanel";

function SettingsInner() {
  const router = useRouter();
  const { user, isAuthenticated, isLoading: authLoading, isLoggingOut, updateUser } = useAuth();
  const [nameOverride, setNameOverride] = useState<string | null>(null);
  const fullName = nameOverride ?? user?.full_name ?? "";
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    if (authLoading || isLoggingOut) return;
    if (!isAuthenticated) {
      router.replace("/login?next=/dashboard/settings");
    }
  }, [authLoading, isAuthenticated, isLoggingOut, router]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (saving || fullName.trim().length < 2) return;
    setSaving(true);
    setNotice(null);
    try {
      const updated = await authService.updateProfile(fullName.trim());
      updateUser(updated);
      setNameOverride(null);
      setNotice("Profile name updated.");
    } catch (err: unknown) {
      const parsed = extractApiError(err, "Unable to save account settings.");
      setNotice(parsed.message);
    } finally {
      setSaving(false);
    }
  };

  if (isLoggingOut || authLoading || !isAuthenticated) {
    return (
      <MarketplaceShell>
        <div className="bg-white rounded-3xl border border-[#f1e5d8] p-10 text-center text-sm text-[#7c6c62]">
          {isLoggingOut ? "Signing out securely..." : "Verifying your authenticated session..."}
        </div>
      </MarketplaceShell>
    );
  }

  return (
    <MarketplaceShell>
      <div className="space-y-6">
        <div className="bg-white rounded-2xl border border-[#f1e5d8] p-6 shadow-2xs flex items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold text-[#32190f]">Account Settings</h1>
            <p className="text-sm text-[#7c6c62] mt-1">
              Manage your profile identity and seller activation status.
            </p>
          </div>
          <Link href="/dashboard" className="text-xs font-bold text-[#e77a00] hover:underline">
            Account Overview →
          </Link>
        </div>

        <section className="bg-white rounded-3xl border border-[#f1e5d8] p-6 shadow-2xs space-y-4">
          <h2 className="text-lg font-extrabold text-[#32190f]">Profile Preferences</h2>
          <form onSubmit={handleSave} className="space-y-3 max-w-md">
            <div>
              <label htmlFor="settings-name" className="block text-xs font-bold mb-1">
                Full Name
              </label>
              <input
                id="settings-name"
                type="text"
                required
                minLength={2}
                maxLength={150}
                value={fullName}
                onChange={(e) => setNameOverride(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl border border-[#f1e5d8] text-sm"
              />
            </div>
            {notice && <p className="text-xs font-semibold text-[#e77a00]">{notice}</p>}
            <Button type="submit" variant="primary" size="md" disabled={saving}>
              {saving ? "Saving..." : "Update Profile"}
            </Button>
          </form>
        </section>

        <BecomeSellerPanel />
      </div>
    </MarketplaceShell>
  );
}

export default function SettingsPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#fffcf8] p-8 text-sm">Loading settings...</div>}>
      <SettingsInner />
    </Suspense>
  );
}
