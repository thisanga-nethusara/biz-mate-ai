import Link from "next/link";
import {
  ArrowRight,
  Bot,
  Camera,
  CheckCircle2,
  MessageSquareText,
  Receipt,
  ShieldCheck,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import { BizMateLogo } from "@/components/shared/bizmate-logo";
import { ThemeToggle } from "@/components/shared/theme-toggle";
import { BackendHealthBadge } from "@/components/shared/backend-health-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

export default function HomePage() {
  return (
    <div className="min-h-screen bg-neutral-50 text-neutral-900 dark:bg-neutral-950 dark:text-neutral-100">
      {/* Sticky Navbar */}
      <header className="sticky top-0 z-30 border-b border-neutral-200/80 bg-white/85 backdrop-blur-md dark:border-neutral-800/80 dark:bg-neutral-950/85">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <BizMateLogo size="md" />
            <Badge variant="default" className="hidden sm:inline-flex">
              LKR Ready
            </Badge>
          </div>
          <div className="flex items-center gap-2">
            <ThemeToggle compact />
            <Link href="/login">
              <Button variant="ghost" size="sm">
                Sign in
              </Button>
            </Link>
            <Link href="/register">
              <Button size="sm">Get started</Button>
            </Link>
          </div>
        </div>
      </header>

      <main className="relative overflow-hidden">
        {/* Subtle Hero Glow */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-x-0 top-0 -z-0 h-[440px] bg-[radial-gradient(ellipse_at_top,rgba(16,185,129,0.14),transparent_65%)] dark:bg-[radial-gradient(ellipse_at_top,rgba(16,185,129,0.18),transparent_65%)]"
        />

        <div className="relative z-10 mx-auto max-w-6xl space-y-16 px-4 py-12 sm:px-6 lg:py-16">
          {/* Hero Grid */}
          <section className="grid items-center gap-10 lg:grid-cols-12">
            <div className="space-y-6 lg:col-span-7">
              <div className="inline-flex items-center gap-2 rounded-full border border-emerald-200 bg-emerald-50/90 px-3 py-1 text-xs font-medium text-emerald-800 dark:border-emerald-800/80 dark:bg-emerald-950/60 dark:text-emerald-300">
                <Sparkles className="h-3.5 w-3.5" />
                <span>Built for Sri Lankan Small Businesses</span>
              </div>

              <h1 className="text-4xl font-bold tracking-tight text-neutral-900 dark:text-white sm:text-5xl sm:leading-[1.12]">
                Turn everyday receipts and notes into{" "}
                <span className="bg-gradient-to-r from-emerald-600 to-teal-500 bg-clip-text text-transparent dark:from-emerald-400 dark:to-teal-300">
                  verified business records.
                </span>
              </h1>

              <p className="max-w-xl text-base leading-relaxed text-neutral-600 dark:text-neutral-300 sm:text-lg">
                Snap a supplier bill or type a quick note in plain English. BizMate AI extracts
                the numbers into an editable proposal—so nothing touches your books until you
                confirm.
              </p>

              <div className="flex flex-wrap items-center gap-3 pt-1">
                <Link href="/register">
                  <Button size="lg" className="shadow-sm">
                    Start free for your shop
                    <ArrowRight className="h-4 w-4" />
                  </Button>
                </Link>
                <Link href="/login">
                  <Button variant="outline" size="lg">
                    Sign in to dashboard
                  </Button>
                </Link>
              </div>

              <div className="flex flex-wrap items-center gap-x-6 gap-y-2 pt-2 text-xs font-medium text-neutral-600 dark:text-neutral-400">
                <span className="flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
                  Exact Decimal LKR math
                </span>
                <span className="flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
                  Multi-business support
                </span>
                <span className="flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
                  Human-confirmed ledger
                </span>
              </div>
            </div>

            {/* Product Preview Showcase */}
            <div className="lg:col-span-5">
              <div className="rounded-2xl border border-neutral-200 bg-white p-5 shadow-xl shadow-emerald-950/5 dark:border-neutral-800 dark:bg-neutral-900 dark:shadow-black/40">
                <div className="flex items-center justify-between border-b border-neutral-100 pb-3 dark:border-neutral-800">
                  <div className="flex items-center gap-2">
                    <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" />
                    <span className="text-xs font-semibold text-neutral-800 dark:text-neutral-200">
                      Lanka Mart · Live Overview
                    </span>
                  </div>
                  <Badge variant="default">LKR</Badge>
                </div>

                <div className="mt-4 grid grid-cols-3 gap-2.5">
                  <div className="rounded-xl bg-emerald-50/70 p-3 dark:bg-emerald-950/40">
                    <p className="text-[11px] font-medium text-emerald-800 dark:text-emerald-300">
                      Sales
                    </p>
                    <p className="mt-1 text-sm font-bold text-neutral-900 dark:text-white">
                      148,500
                    </p>
                  </div>
                  <div className="rounded-xl bg-neutral-100 p-3 dark:bg-neutral-800/80">
                    <p className="text-[11px] font-medium text-neutral-600 dark:text-neutral-400">
                      Expenses
                    </p>
                    <p className="mt-1 text-sm font-bold text-neutral-900 dark:text-white">
                      62,300
                    </p>
                  </div>
                  <div className="rounded-xl bg-teal-50/80 p-3 dark:bg-teal-950/40">
                    <p className="text-[11px] font-medium text-teal-800 dark:text-teal-300">
                      Operating
                    </p>
                    <p className="mt-1 text-sm font-bold text-emerald-700 dark:text-emerald-400">
                      +86,200
                    </p>
                  </div>
                </div>

                <div className="mt-4 rounded-xl border border-emerald-200/80 bg-neutral-50 p-3.5 dark:border-emerald-900/60 dark:bg-neutral-800/50">
                  <div className="flex items-center justify-between text-xs">
                    <span className="inline-flex items-center gap-1.5 font-semibold text-emerald-700 dark:text-emerald-400">
                      <Sparkles className="h-3.5 w-3.5" />
                      AI Capture Proposal
                    </span>
                    <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-medium text-amber-800 dark:bg-amber-950/70 dark:text-amber-300">
                      Awaiting confirmation
                    </span>
                  </div>
                  <p className="mt-2 text-xs text-neutral-600 dark:text-neutral-300">
                    &ldquo;Sold groceries worth 12,500 rupees today and paid 2,000 for electricity&rdquo;
                  </p>
                  <div className="mt-2.5 flex items-center justify-between rounded-lg bg-white px-3 py-2 text-xs dark:bg-neutral-900">
                    <span className="font-medium text-neutral-800 dark:text-neutral-200">
                      2 transactions ready
                    </span>
                    <span className="font-semibold text-emerald-600 dark:text-emerald-400">
                      Review &amp; Confirm →
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </section>

          <BackendHealthBadge />

          {/* 3-Step Workflow */}
          <section className="space-y-6">
            <div className="text-center">
              <h2 className="text-2xl font-bold tracking-tight text-neutral-900 dark:text-white">
                How BizMate AI works
              </h2>
              <p className="mt-1 text-sm text-neutral-600 dark:text-neutral-400">
                Simple, accurate bookkeeping in three quick steps.
              </p>
            </div>

            <div className="grid gap-4 md:grid-cols-3">
              <Card className="border-neutral-200/90 transition-shadow hover:shadow-md dark:border-neutral-800">
                <CardHeader>
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600 dark:bg-emerald-950/70 dark:text-emerald-400">
                    <Camera className="h-5 w-5" />
                  </div>
                  <CardTitle className="pt-2">1. Snap or Type</CardTitle>
                  <CardDescription>
                    Upload a supplier receipt photo/PDF or describe multiple sales and expenses in
                    one sentence.
                  </CardDescription>
                </CardHeader>
                <CardContent className="flex items-center gap-2 text-xs text-neutral-600 dark:text-neutral-400">
                  <MessageSquareText className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
                  <span>Powered by Gemini structured extraction</span>
                </CardContent>
              </Card>

              <Card className="border-neutral-200/90 transition-shadow hover:shadow-md dark:border-neutral-800">
                <CardHeader>
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600 dark:bg-emerald-950/70 dark:text-emerald-400">
                    <Receipt className="h-5 w-5" />
                  </div>
                  <CardTitle className="pt-2">2. Review &amp; Confirm</CardTitle>
                  <CardDescription>
                    Edit amounts, categories, or dates before anything is saved to your PostgreSQL
                    ledger.
                  </CardDescription>
                </CardHeader>
                <CardContent className="flex items-center gap-2 text-xs text-neutral-600 dark:text-neutral-400">
                  <ShieldCheck className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
                  <span>Zero unapproved AI writes</span>
                </CardContent>
              </Card>

              <Card className="border-neutral-200/90 transition-shadow hover:shadow-md dark:border-neutral-800">
                <CardHeader>
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600 dark:bg-emerald-950/70 dark:text-emerald-400">
                    <Bot className="h-5 w-5" />
                  </div>
                  <CardTitle className="pt-2">3. Ask Business Brain</CardTitle>
                  <CardDescription>
                    Track LKR sales, expenses, and operating results and ask questions backed by
                    verified calculations.
                  </CardDescription>
                </CardHeader>
                <CardContent className="flex items-center gap-2 text-xs text-neutral-600 dark:text-neutral-400">
                  <TrendingUp className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
                  <span>Decimal-exact financial summaries</span>
                </CardContent>
              </Card>
            </div>
          </section>
        </div>
      </main>
    </div>
  );
}
