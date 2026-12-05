"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { ArrowLeft, Building2, Loader2 } from "lucide-react";
import { createBusiness } from "@/lib/api";
import { setActiveBusinessCookie } from "@/lib/active-business";
import { BUSINESS_TYPES, SUPPORTED_CURRENCIES } from "@/lib/constants";
import { ThemeToggle } from "@/components/shared/theme-toggle";
import { createClient } from "@/lib/supabase/client";
import { getSupabaseConfig } from "@/lib/supabase/config";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Alert } from "@/components/ui/alert";

function OnboardingForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const isAdditionalBusiness = searchParams.get("new") === "1";
  const { isConfigured } = getSupabaseConfig();

  const [businessName, setBusinessName] = React.useState("");
  const [selectedType, setSelectedType] = React.useState<string>(BUSINESS_TYPES[0]);
  const [customType, setCustomType] = React.useState("");
  const [currency, setCurrency] = React.useState("LKR");
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const effectiveType =
    selectedType === "Other Small Business" && customType.trim()
      ? customType.trim()
      : selectedType;

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);

    if (!isConfigured) {
      setError("Supabase environment variables are not configured.");
      return;
    }

    const trimmedName = businessName.trim();
    if (!trimmedName) {
      setError("Please enter your business name.");
      return;
    }

    setLoading(true);
    try {
      const supabase = createClient();
      const {
        data: { session },
      } = await supabase.auth.getSession();

      if (!session?.access_token) {
        router.push("/login");
        return;
      }

      const created = await createBusiness(session.access_token, {
        business_name: trimmedName,
        business_type: effectiveType,
        currency,
      });

      setActiveBusinessCookie(created.id);
      router.push("/dashboard");
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to create business profile.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card className="w-full max-w-lg">
      <CardHeader className="space-y-1">
        <div className="flex items-center justify-between">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-emerald-50 text-emerald-600">
            <Building2 className="h-5 w-5" />
          </div>
          {isAdditionalBusiness ? (
            <Link
              href="/dashboard"
              className="inline-flex items-center gap-1 text-xs font-medium text-neutral-600 hover:text-neutral-900"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Back to dashboard
            </Link>
          ) : null}
        </div>
        <CardTitle className="pt-2 text-xl">
          {isAdditionalBusiness ? "Create another business" : "Set up your business profile"}
        </CardTitle>
        <CardDescription>
          {isAdditionalBusiness
            ? "Add another business under your owner account. Each business keeps its own separate ledger and receipts."
            : "Tell BizMate AI about your business. All records default to Sri Lankan Rupees (LKR)."}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {error ? <Alert variant="destructive">{error}</Alert> : null}

        <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="businessName">Business name</Label>
            <Input
              id="businessName"
              type="text"
              required
              maxLength={120}
              placeholder="e.g., Lanka Mart"
              value={businessName}
              onChange={(e) => setBusinessName(e.target.value)}
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="businessType">Business type</Label>
            <select
              id="businessType"
              value={selectedType}
              onChange={(e) => setSelectedType(e.target.value)}
              className="flex h-10 w-full rounded-lg border border-neutral-300 bg-white px-3 py-2 text-sm text-neutral-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-600"
            >
              {BUSINESS_TYPES.map((type) => (
                <option key={type} value={type}>
                  {type}
                </option>
              ))}
            </select>
          </div>

          {selectedType === "Other Small Business" ? (
            <div className="space-y-2">
              <Label htmlFor="customBusinessType">Custom business type (optional)</Label>
              <Input
                id="customBusinessType"
                type="text"
                maxLength={80}
                placeholder="e.g., Mobile Phone Repair"
                value={customType}
                onChange={(e) => setCustomType(e.target.value)}
              />
            </div>
          ) : null}

          <div className="space-y-2">
            <Label htmlFor="currency">Currency</Label>
            <select
              id="currency"
              value={currency}
              onChange={(e) => setCurrency(e.target.value)}
              className="flex h-10 w-full rounded-lg border border-neutral-300 bg-white px-3 py-2 text-sm text-neutral-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-600"
            >
              {SUPPORTED_CURRENCIES.map((item) => (
                <option key={item.code} value={item.code}>
                  {item.label}
                </option>
              ))}
            </select>
          </div>

          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Saving business...
              </>
            ) : isAdditionalBusiness ? (
              "Create business & switch"
            ) : (
              "Continue to dashboard"
            )}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}

export default function OnboardingPage() {
  return (
    <div className="relative flex min-h-screen items-center justify-center bg-neutral-50 px-4 py-12 dark:bg-neutral-950">
      <div className="absolute right-4 top-4">
        <ThemeToggle compact />
      </div>
      <React.Suspense fallback={<div className="text-sm text-neutral-500">Loading...</div>}>
        <OnboardingForm />
      </React.Suspense>
    </div>
  );
}
