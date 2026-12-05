"use client";

import * as React from "react";
import Link from "next/link";
import {
  ArrowUpRight,
  Receipt,
  Sparkles,
  TrendingUp,
  Wallet,
} from "lucide-react";
import { formatMoney, getDashboardSummary } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";
import type { DashboardSummary } from "@/types/database";
import {
  EmptyState,
  ErrorState,
  LoadingState,
} from "@/components/shared/state-feedback";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

export function DashboardClient({
  businessId,
  currency,
}: {
  businessId: string;
  currency: string;
}) {
  const [summary, setSummary] = React.useState<DashboardSummary | null>(null);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  const loadSummary = React.useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const supabase = createClient();
      const {
        data: { session },
      } = await supabase.auth.getSession();

      if (!session?.access_token) {
        throw new Error("Your session expired. Please sign in again.");
      }

      const data = await getDashboardSummary(businessId, session.access_token);
      setSummary(data);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load dashboard metrics."
      );
    } finally {
      setLoading(false);
    }
  }, [businessId]);

  React.useEffect(() => {
    let active = true;

    async function fetchInitial() {
      try {
        const supabase = createClient();
        const {
          data: { session },
        } = await supabase.auth.getSession();

        if (!session?.access_token) {
          throw new Error("Your session expired. Please sign in again.");
        }

        const data = await getDashboardSummary(businessId, session.access_token);
        if (active) {
          setSummary(data);
          setError(null);
        }
      } catch (err) {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : "Failed to load dashboard metrics."
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void fetchInitial();
    return () => {
      active = false;
    };
  }, [businessId]);

  if (loading) {
    return <LoadingState message="Calculating financial summary from database..." />;
  }

  if (error || !summary) {
    return (
      <ErrorState
        title="Unable to load dashboard summary"
        message={error ?? "Unknown error"}
        onRetry={() => void loadSummary()}
      />
    );
  }

  const series = summary.daily_series.slice(-10);
  const maxSeriesValue = series.reduce((max, pt) => {
    const s = Number(pt.sales);
    const e = Number(pt.expenses);
    return Math.max(max, s, e);
  }, 0);

  const isNegativeOperatingResult = summary.operating_result.startsWith("-");

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-neutral-600">
              Recorded Sales
            </CardTitle>
            <TrendingUp className="h-4 w-4 text-emerald-600" />
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold text-neutral-900">
              {formatMoney(summary.total_sales, currency)}
            </p>
            <p className="mt-1 text-xs text-neutral-500">
              Confirmed sales revenue
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-neutral-600">
              Recorded Expenses
            </CardTitle>
            <Wallet className="h-4 w-4 text-neutral-500" />
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold text-neutral-900">
              {formatMoney(summary.total_expenses, currency)}
            </p>
            <p className="mt-1 text-xs text-neutral-500">
              Confirmed operating expenses
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-neutral-600">
              Operating Result
            </CardTitle>
            <ArrowUpRight
              className={`h-4 w-4 ${
                isNegativeOperatingResult ? "text-red-600" : "text-emerald-600"
              }`}
            />
          </CardHeader>
          <CardContent>
            <p
              className={`text-2xl font-bold ${
                isNegativeOperatingResult ? "text-red-600" : "text-emerald-700"
              }`}
            >
              {formatMoney(summary.operating_result, currency)}
            </p>
            <p className="mt-1 text-xs text-neutral-500">
              {summary.operating_result_note}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-neutral-600">
              Transactions
            </CardTitle>
            <Receipt className="h-4 w-4 text-neutral-500" />
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold text-neutral-900">
              {summary.transaction_count}
            </p>
            <p className="mt-1 text-xs text-neutral-500">
              Verified records in database
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Sales & Expenses Chart */}
      <Card>
        <CardHeader>
          <CardTitle>Daily Sales vs. Expenses</CardTitle>
          <CardDescription>
            Calculated from confirmed records in Supabase (latest {series.length} active days).
          </CardDescription>
        </CardHeader>
        <CardContent>
          {series.length === 0 ? (
            <EmptyState
              title="No chart data yet"
              description="Record a sale or expense in Transactions to visualize daily sales and expenses."
              action={
                <Link href="/transactions">
                  <Button size="sm">Add transaction</Button>
                </Link>
              }
            />
          ) : (
            <div className="space-y-4">
              <div className="flex items-center gap-4 text-xs text-neutral-600">
                <span className="flex items-center gap-1.5">
                  <span className="h-2.5 w-2.5 rounded-xs bg-emerald-600" />
                  Sales
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="h-2.5 w-2.5 rounded-xs bg-neutral-400" />
                  Expenses
                </span>
              </div>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-5 lg:grid-cols-10 items-end h-48 pt-4 border-b border-neutral-200 pb-2">
                {series.map((point) => {
                  const saleHeight =
                    maxSeriesValue > 0
                      ? Math.max((Number(point.sales) / maxSeriesValue) * 100, Number(point.sales) > 0 ? 6 : 0)
                      : 0;
                  const expHeight =
                    maxSeriesValue > 0
                      ? Math.max((Number(point.expenses) / maxSeriesValue) * 100, Number(point.expenses) > 0 ? 6 : 0)
                      : 0;
                  return (
                    <div
                      key={point.date}
                      className="flex h-full flex-col items-center justify-end gap-1.5"
                      title={`${point.date} — Sales: ${formatMoney(point.sales, currency)}, Expenses: ${formatMoney(point.expenses, currency)}`}
                    >
                      <div className="flex h-36 w-full items-end justify-center gap-1">
                        <div
                          className="w-3 rounded-t bg-emerald-600 transition-all"
                          style={{ height: `${saleHeight}%` }}
                        />
                        <div
                          className="w-3 rounded-t bg-neutral-400 transition-all"
                          style={{ height: `${expHeight}%` }}
                        />
                      </div>
                      <span className="text-[11px] text-neutral-500">
                        {point.date.slice(5)}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Recent Transactions</CardTitle>
              <CardDescription>
                Latest confirmed sales and expenses.
              </CardDescription>
            </div>
            <Link href="/transactions">
              <Button variant="outline" size="sm">
                View all
              </Button>
            </Link>
          </CardHeader>
          <CardContent>
            {summary.recent_transactions.length === 0 ? (
              <EmptyState
                title="No transactions recorded yet"
                description="Add a transaction manually or use Universal AI Capture."
                action={
                  <Link href="/capture">
                    <Button size="sm">
                      <Sparkles className="h-4 w-4" />
                      Open AI Capture
                    </Button>
                  </Link>
                }
              />
            ) : (
              <div className="divide-y divide-neutral-100">
                {summary.recent_transactions.map((tx) => (
                  <div
                    key={tx.id}
                    className="flex items-center justify-between gap-3 py-3 text-sm"
                  >
                    <div className="min-w-0">
                      <p className="truncate font-medium text-neutral-900">
                        {tx.description}
                      </p>
                      <div className="mt-0.5 flex items-center gap-2 text-xs text-neutral-500">
                        <span>{tx.transaction_date}</span>
                        <span>·</span>
                        <span>{tx.category}</span>
                      </div>
                    </div>
                    <div className="text-right shrink-0">
                      <p
                        className={`font-mono font-medium ${
                          tx.transaction_type === "sale"
                            ? "text-emerald-700"
                            : "text-neutral-900"
                        }`}
                      >
                        {tx.transaction_type === "sale" ? "+" : "-"}
                        {formatMoney(tx.amount, currency)}
                      </p>
                      <Badge
                        variant={
                          tx.transaction_type === "sale" ? "default" : "neutral"
                        }
                        className="mt-1"
                      >
                        {tx.transaction_type}
                      </Badge>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Expense Breakdown</CardTitle>
            <CardDescription>
              Category share based on confirmed expense records.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {summary.expense_breakdown.length === 0 ? (
              <EmptyState
                title="No expense data to chart"
                description="Confirmed expenses will be grouped here by category."
              />
            ) : (
              <div className="space-y-4">
                {summary.expense_breakdown.map((item) => (
                  <div key={item.category} className="space-y-1.5">
                    <div className="flex items-center justify-between text-sm">
                      <span className="font-medium text-neutral-800">
                        {item.category}{" "}
                        <span className="text-xs text-neutral-400">
                          ({item.count})
                        </span>
                      </span>
                      <span className="font-mono text-neutral-700">
                        {formatMoney(item.total, currency)} ({item.percentage}%)
                      </span>
                    </div>
                    <div className="h-2 w-full overflow-hidden rounded-full bg-neutral-100">
                      <div
                        className="h-full rounded-full bg-emerald-600"
                        style={{
                          width: `${Math.min(Number(item.percentage), 100)}%`,
                        }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
