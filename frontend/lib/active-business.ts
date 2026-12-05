import { ACTIVE_BUSINESS_COOKIE } from "./constants";

/** Persist the selected active business ID in a client cookie for SSR page loads. */
export function setActiveBusinessCookie(businessId: string): void {
  if (typeof document === "undefined") {
    return;
  }
  const encoded = encodeURIComponent(businessId);
  document.cookie = `${ACTIVE_BUSINESS_COOKIE}=${encoded}; path=/; max-age=31536000; samesite=lax`;
}

/** Clear the active business cookie so the next load falls back to the first owned business. */
export function clearActiveBusinessCookie(): void {
  if (typeof document === "undefined") {
    return;
  }
  document.cookie = `${ACTIVE_BUSINESS_COOKIE}=; path=/; max-age=0; samesite=lax`;
}
