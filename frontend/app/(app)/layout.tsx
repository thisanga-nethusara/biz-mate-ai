import * as React from "react";
import { AppShell } from "@/components/layout/app-shell";
import { requireUserAndBusiness } from "@/lib/business";

export default async function ProtectedAppLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const { business, businesses } = await requireUserAndBusiness();

  return (
    <AppShell
      businessName={business.business_name}
      currency={business.currency}
      activeBusinessId={business.id}
      businesses={businesses}
    >
      {children}
    </AppShell>
  );
}
