import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { ACTIVE_BUSINESS_COOKIE } from "@/lib/constants";
import { createClient } from "@/lib/supabase/server";
import { getSupabaseConfig } from "@/lib/supabase/config";
import type { Business } from "@/types/database";

export interface UserBusinessContext {
  userId: string;
  email: string;
  fullName: string;
  business: Business;
  businesses: Business[];
  supabaseConfigured: boolean;
}

/**
 * Resolve the authenticated user, all owned businesses, and the active business on the server.
 * Redirects to /login if unauthenticated, or /onboarding if no business exists yet.
 */
export async function requireUserAndBusiness(): Promise<UserBusinessContext> {
  const { isConfigured } = getSupabaseConfig();
  if (!isConfigured) {
    const fallbackBusiness: Business = {
      id: "setup-pending",
      owner_id: "demo-setup-pending",
      business_name: "Setup Pending",
      business_type: "Retail",
      currency: "LKR",
      created_at: new Date().toISOString(),
    };
    return {
      userId: "demo-setup-pending",
      email: "setup@bizmate.local",
      fullName: "Setup Pending",
      business: fallbackBusiness,
      businesses: [fallbackBusiness],
      supabaseConfigured: false,
    };
  }

  const supabase = await createClient();
  const {
    data: { user },
    error: authError,
  } = await supabase.auth.getUser();

  if (authError || !user) {
    redirect("/login");
  }

  const [{ data: businessesData, error: bizError }, { data: profileData }] =
    await Promise.all([
      supabase
        .from("businesses")
        .select("*")
        .eq("owner_id", user.id)
        .order("created_at", { ascending: true }),
      supabase
        .from("profiles")
        .select("full_name")
        .eq("id", user.id)
        .maybeSingle(),
    ]);

  if (bizError) {
    throw new Error(`Unable to load business profile: ${bizError.message}`);
  }

  const businesses = (businessesData as Business[] | null) ?? [];
  if (businesses.length === 0) {
    redirect("/onboarding");
  }

  const cookieStore = await cookies();
  const activeCookieId = cookieStore.get(ACTIVE_BUSINESS_COOKIE)?.value;
  const business =
    businesses.find((item) => item.id === activeCookieId) ?? businesses[0];

  const profileName =
    typeof profileData?.full_name === "string" ? profileData.full_name : "";
  const metadataName =
    typeof user.user_metadata?.full_name === "string"
      ? user.user_metadata.full_name
      : "";
  const fullName = profileName || metadataName;

  return {
    userId: user.id,
    email: user.email ?? "",
    fullName,
    business,
    businesses,
    supabaseConfigured: true,
  };
}
