import { NextResponse, type NextRequest } from "next/server";
import type { EmailOtpType } from "@supabase/supabase-js";
import { createClient } from "@/lib/supabase/server";
import { getSupabaseConfig } from "@/lib/supabase/config";

const ALLOWED_TYPES: ReadonlySet<EmailOtpType> = new Set([
  "signup",
  "magiclink",
  "email",
  "recovery",
  "invite",
  "email_change",
]);

/** Verify Supabase token_hash links sent via Resend and establish an authenticated session. */
export async function GET(request: NextRequest) {
  const { searchParams } = new URL(request.url);
  const tokenHash = searchParams.get("token_hash")?.trim() ?? "";
  const rawType = searchParams.get("type")?.trim() ?? "";
  const rawNext = searchParams.get("next")?.trim() ?? "";
  const safeNext =
    rawNext.startsWith("/") && !rawNext.startsWith("//") ? rawNext : null;
  const type = ALLOWED_TYPES.has(rawType as EmailOtpType)
    ? (rawType as EmailOtpType)
    : null;

  const loginUrl = request.nextUrl.clone();
  loginUrl.pathname = "/login";
  loginUrl.search = "";

  const { isConfigured } = getSupabaseConfig();
  if (!isConfigured) {
    loginUrl.searchParams.set("error", "Supabase is not configured.");
    return NextResponse.redirect(loginUrl);
  }

  if (!tokenHash || !type) {
    loginUrl.searchParams.set(
      "error",
      "Invalid or incomplete verification link. Please request a new one."
    );
    return NextResponse.redirect(loginUrl);
  }

  const supabase = await createClient();
  const { error } = await supabase.auth.verifyOtp({
    token_hash: tokenHash,
    type,
  });

  if (error) {
    loginUrl.searchParams.set(
      "error",
      "This verification link has expired or was already used. Sign in or request a new link."
    );
    return NextResponse.redirect(loginUrl);
  }

  const {
    data: { user },
  } = await supabase.auth.getUser();

  const destinationUrl = request.nextUrl.clone();
  destinationUrl.search = "";

  if (safeNext) {
    destinationUrl.pathname = safeNext;
    return NextResponse.redirect(destinationUrl);
  }

  if (user) {
    const { data: existingBusinesses } = await supabase
      .from("businesses")
      .select("id")
      .eq("owner_id", user.id)
      .limit(1);

    destinationUrl.pathname =
      existingBusinesses && existingBusinesses.length > 0
        ? "/dashboard"
        : "/onboarding";
    return NextResponse.redirect(destinationUrl);
  }

  loginUrl.searchParams.set("verified", "1");
  return NextResponse.redirect(loginUrl);
}
