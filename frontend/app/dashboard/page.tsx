import type { Metadata } from "next";
import { DashboardShell } from "@/features/dashboard/DashboardShell";

export const metadata: Metadata = {
  title: "Dashboard — CouponMart",
  description: "Your authenticated CouponMart buyer account workspace.",
};

export default function BuyerDashboardPage() {
  return <DashboardShell requiredPanel="buyer" />;
}
