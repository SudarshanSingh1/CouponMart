import type { Metadata } from "next";
import { DashboardShell } from "@/features/dashboard/DashboardShell";

export const metadata: Metadata = {
  title: "Admin Workspace — CouponMart",
  description: "CouponMart administrator authorization workspace.",
};

export default function AdminDashboardPage() {
  return <DashboardShell requiredPanel="admin" />;
}
