import Link from "next/link";
import { Sparkles } from "lucide-react";
import { requireUserAndBusiness } from "@/lib/business";
import { DashboardClient } from "@/components/dashboard/dashboard-client";
import { BackendHealthBadge } from "@/components/shared/backend-health-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

export default async function DashboardPage() {
  const { business } = await requireUserAndBusiness();

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight text-neutral-900 dark:text-neutral-100">
              {business.business_name}
            </h1>
            <Badge variant="neutral">{business.business_type}</Badge>
          </div>
          <p className="mt-1 text-sm text-neutral-500 dark:text-neutral-400">
            Financial overview in {business.currency} calculated from confirmed Supabase records.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Link href="/capture">
            <Button>
              <Sparkles className="h-4 w-4" />
              AI Capture
            </Button>
          </Link>
          <Link href="/transactions">
            <Button variant="outline">Manage transactions</Button>
          </Link>
        </div>
      </div>

      <BackendHealthBadge />

      <DashboardClient
        key={business.id}
        businessId={business.id}
        currency={business.currency}
      />
    </div>
  );
}
