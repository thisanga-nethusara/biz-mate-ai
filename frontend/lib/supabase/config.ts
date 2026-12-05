export interface SupabaseConfig {
  url: string;
  anonKey: string;
  isConfigured: boolean;
}

/** Read public Supabase configuration safely without crashing builds when unset. */
export function getSupabaseConfig(): SupabaseConfig {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL?.trim() ?? "";
  const anonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY?.trim() ?? "";
  const isConfigured =
    url.startsWith("http") &&
    !url.includes("your-project-id") &&
    anonKey.length > 0 &&
    !anonKey.includes("your-supabase-anon-key");

  return { url, anonKey, isConfigured };
}
