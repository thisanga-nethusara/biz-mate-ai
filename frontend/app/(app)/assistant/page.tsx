import { requireUserAndBusiness } from "@/lib/business";
import { AssistantClient } from "@/components/assistant/assistant-client";
import { Badge } from "@/components/ui/badge";

export default async function AssistantPage() {
  const { business } = await requireUserAndBusiness();

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-neutral-900 dark:text-neutral-100">
            AI Business Assistant
          </h1>
          <p className="mt-1 text-sm text-neutral-500 dark:text-neutral-400">
            Ask questions about {business.business_name}&apos;s sales, expenses, and operating result.
          </p>
        </div>
        <Badge variant="default">Verified Tools Only</Badge>
      </div>

      <AssistantClient
        key={business.id}
        businessId={business.id}
        businessName={business.business_name}
        currency={business.currency}
      />
    </div>
  );
}
