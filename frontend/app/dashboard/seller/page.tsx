import type { Metadata } from "next";
import { DashboardShell } from "@/features/dashboard/DashboardShell";

export const metadata: Metadata = {
  title: "Seller Workspace — CouponMart",
  description: "CouponMart seller authorization workspace.",
};

export default function SellerDashboardPage() {
  return <DashboardShell requiredPanel="seller" />;
}
