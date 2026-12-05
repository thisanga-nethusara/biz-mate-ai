import Link from "next/link";
import { Sparkles } from "lucide-react";
import { requireUserAndBusiness } from "@/lib/business";
import { TransactionsClient } from "@/components/transactions/transactions-client";
import { Button } from "@/components/ui/button";

export default async function TransactionsPage() {
  const { business } = await requireUserAndBusiness();

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-neutral-900 dark:text-neutral-100">
            Transactions
          </h1>
          <p className="mt-1 text-sm text-neutral-500 dark:text-neutral-400">
            Confirmed sales and expenses for {business.business_name} ({business.currency}).
          </p>
        </div>

        <Link href="/capture">
          <Button variant="outline">
            <Sparkles className="h-4 w-4 text-emerald-600" />
            AI Capture
          </Button>
        </Link>
      </div>

      <TransactionsClient
        key={business.id}
        businessId={business.id}
        currency={business.currency}
      />
    </div>
  );
}
