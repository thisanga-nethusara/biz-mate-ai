"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  LayoutDashboard,
  Receipt,
  Sparkles,
  Bot,
  Settings,
  LogOut,
  Menu,
  X,
  Building2,
  Plus,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { setActiveBusinessCookie } from "@/lib/active-business";
import { BizMateLogo } from "@/components/shared/bizmate-logo";
import { ThemeToggle } from "@/components/shared/theme-toggle";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { createClient } from "@/lib/supabase/client";
import { getSupabaseConfig } from "@/lib/supabase/config";
import type { Business } from "@/types/database";

interface NavItem {
  href: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

const NAV_ITEMS: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/transactions", label: "Transactions", icon: Receipt },
  { href: "/capture", label: "AI Capture", icon: Sparkles },
  { href: "/assistant", label: "AI Assistant", icon: Bot },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function AppShell({
  businessName,
  currency = "LKR",
  activeBusinessId,
  businesses = [],
  children,
}: {
  businessName?: string;
  currency?: string;
  activeBusinessId?: string;
  businesses?: Business[];
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = React.useState(false);
  const [signingOut, setSigningOut] = React.useState(false);

  function handleBusinessSwitch(nextBusinessId: string) {
    if (!nextBusinessId || nextBusinessId === activeBusinessId) {
      return;
    }
    setActiveBusinessCookie(nextBusinessId);
    setMobileOpen(false);
    router.refresh();
  }

  async function handleSignOut() {
    setSigningOut(true);
    try {
      const { isConfigured } = getSupabaseConfig();
      if (isConfigured) {
        const supabase = createClient();
        await supabase.auth.signOut();
      }
      router.push("/login");
      router.refresh();
    } finally {
      setSigningOut(false);
    }
  }

  return (
    <div className="min-h-screen bg-neutral-50 text-neutral-900 dark:bg-neutral-950 dark:text-neutral-100 lg:flex">
      {/* Mobile Header */}
      <header className="sticky top-0 z-30 flex items-center justify-between border-b border-neutral-200 bg-white px-4 py-3 dark:border-neutral-800 dark:bg-neutral-900 lg:hidden">
        <Link href="/dashboard" className="flex items-center">
          <BizMateLogo size="sm" />
        </Link>
        <div className="flex items-center gap-1">
          <ThemeToggle compact />
          <Button
            variant="ghost"
            size="icon"
            aria-label="Toggle navigation menu"
            onClick={() => setMobileOpen((prev) => !prev)}
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </Button>
        </div>
      </header>

      {/* Sidebar */}
      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-neutral-200 bg-white transition-transform dark:border-neutral-800 dark:bg-neutral-900 lg:static lg:translate-x-0",
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        )}
      >
        <div className="flex h-16 items-center border-b border-neutral-200 px-5 dark:border-neutral-800">
          <Link href="/dashboard">
            <BizMateLogo size="md" showSubtitle />
          </Link>
        </div>

        <div className="space-y-2 border-b border-neutral-100 px-4 py-3 dark:border-neutral-800">
          <div className="flex items-center justify-between gap-2 rounded-lg bg-neutral-50 px-3 py-2 dark:bg-neutral-800/70">
            <div className="flex min-w-0 flex-1 items-center gap-2">
              <Building2 className="h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" />
              {businesses.length > 1 ? (
                <select
                  aria-label="Switch active business"
                  value={activeBusinessId ?? businesses[0]?.id ?? ""}
                  onChange={(e) => handleBusinessSwitch(e.target.value)}
                  className="w-full min-w-0 cursor-pointer truncate bg-transparent text-xs font-medium text-neutral-800 focus:outline-none dark:text-neutral-100"
                >
                  {businesses.map((biz) => (
                    <option key={biz.id} value={biz.id}>
                      {biz.business_name} ({biz.currency})
                    </option>
                  ))}
                </select>
              ) : (
                <span className="truncate text-xs font-medium text-neutral-800 dark:text-neutral-100">
                  {businessName || "My Business"}
                </span>
              )}
            </div>
            <Badge variant="default">{currency}</Badge>
          </div>
          <Link
            href="/onboarding?new=1"
            onClick={() => setMobileOpen(false)}
            className="flex items-center gap-1.5 px-1 text-xs font-medium text-emerald-700 hover:text-emerald-800 dark:text-emerald-400 dark:hover:text-emerald-300"
          >
            <Plus className="h-3.5 w-3.5" />
            <span>Add another business</span>
          </Link>
        </div>

        <nav className="flex-1 space-y-1 p-3" aria-label="Main navigation">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className={cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors",
                  active
                    ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300"
                    : "text-neutral-600 hover:bg-neutral-100 hover:text-neutral-900 dark:text-neutral-400 dark:hover:bg-neutral-800 dark:hover:text-neutral-100"
                )}
              >
                <Icon
                  className={cn(
                    "h-4 w-4 shrink-0",
                    active
                      ? "text-emerald-600 dark:text-emerald-400"
                      : "text-neutral-500 dark:text-neutral-400"
                  )}
                />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="space-y-1 border-t border-neutral-200 p-3 dark:border-neutral-800">
          <ThemeToggle />
          <Button
            variant="ghost"
            className="w-full justify-start text-neutral-600 hover:text-red-600 dark:text-neutral-400 dark:hover:text-red-400"
            onClick={() => void handleSignOut()}
            disabled={signingOut}
          >
            <LogOut className="h-4 w-4" />
            <span>{signingOut ? "Signing out..." : "Sign out"}</span>
          </Button>
        </div>
      </aside>

      {/* Mobile backdrop */}
      {mobileOpen ? (
        <div
          className="fixed inset-0 z-30 bg-black/40 lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      ) : null}

      {/* Main Content */}
      <main className="min-w-0 flex-1 p-4 sm:p-6 lg:p-8">
        <div className="mx-auto max-w-6xl space-y-6">{children}</div>
      </main>
    </div>
  );
}
