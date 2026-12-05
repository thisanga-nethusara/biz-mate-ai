import { requireUserAndBusiness } from "@/lib/business";
import { UniversalAiCapture } from "@/components/capture/universal-ai-capture";

export default async function CapturePage() {
  const { business } = await requireUserAndBusiness();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-neutral-900 dark:text-neutral-100">
          Universal AI Capture
        </h1>
        <p className="mt-1 text-sm text-neutral-500 dark:text-neutral-400">
          Turn receipt photos or plain-text notes into structured {business.currency} proposals for{" "}
          {business.business_name}.
        </p>
      </div>

      <UniversalAiCapture
        key={business.id}
        businessId={business.id}
        currency={business.currency}
      />
    </div>
  );
}
