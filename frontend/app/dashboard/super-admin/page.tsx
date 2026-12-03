import type { Metadata } from "next";
import { DashboardShell } from "@/features/dashboard/DashboardShell";

export const metadata: Metadata = {
  title: "Super Admin Workspace — CouponMart",
  description: "CouponMart super administrator authorization workspace.",
};

export default function SuperAdminDashboardPage() {
  return <DashboardShell requiredPanel="super-admin" />;
}
