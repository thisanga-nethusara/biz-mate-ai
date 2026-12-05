import { requireUserAndBusiness } from "@/lib/business";
import { BackendHealthBadge } from "@/components/shared/backend-health-badge";
import { SettingsClient } from "@/components/settings/settings-client";

export default async function SettingsPage() {
  const { email, fullName, business, businesses } = await requireUserAndBusiness();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-neutral-900 dark:text-neutral-100">
          Settings & Business Profile
        </h1>
        <p className="mt-1 text-sm text-neutral-500 dark:text-neutral-400">
          Customize your active business details, owner profile, and multiple businesses.
        </p>
      </div>

      <BackendHealthBadge />

      <SettingsClient
        key={business.id}
        activeBusiness={business}
        businesses={businesses}
        email={email}
        initialFullName={fullName}
      />
    </div>
  );
}
