"use client";

import * as React from "react";
import {
  Check,
  FileText,
  Filter,
  Loader2,
  Pencil,
  Plus,
  Trash2,
  X,
} from "lucide-react";
import {
  createTransaction,
  deleteTransaction,
  formatMoney,
  getDocumentSignedUrl,
  listDocuments,
  listTransactions,
  updateTransaction,
} from "@/lib/api";
import { createClient } from "@/lib/supabase/client";
import {
  EXPENSE_CATEGORIES,
  SALE_CATEGORIES,
  type Transaction,
  type TransactionType,
} from "@/types/database";
import {
  EmptyState,
  ErrorState,
  LoadingState,
  SuccessBanner,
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
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

interface FormState {
  transaction_type: TransactionType;
  amount: string;
  category: string;
  transaction_date: string;
  description: string;
}

function defaultFormState(today: string): FormState {
  return {
    transaction_type: "sale",
    amount: "",
    category: SALE_CATEGORIES[0],
    transaction_date: today,
    description: "",
  };
}

export function TransactionsClient({
  businessId,
  currency,
}: {
  businessId: string;
  currency: string;
}) {
  const [today] = React.useState(() => new Date().toISOString().slice(0, 10));
  const [transactions, setTransactions] = React.useState<Transaction[]>([]);
  const [receiptDocByTx, setReceiptDocByTx] = React.useState<Record<string, string>>({});
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);
  const [success, setSuccess] = React.useState<string | null>(null);

  // Filters
  const [typeFilter, setTypeFilter] = React.useState<TransactionType | "">("");
  const [startDate, setStartDate] = React.useState("");
  const [endDate, setEndDate] = React.useState("");

  // Create / Edit form
  const [showForm, setShowForm] = React.useState(false);
  const [editingId, setEditingId] = React.useState<string | null>(null);
  const [form, setForm] = React.useState<FormState>(() => defaultFormState(today));
  const [submitting, setSubmitting] = React.useState(false);
  const [deletingId, setDeletingId] = React.useState<string | null>(null);

  const getToken = React.useCallback(async (): Promise<string> => {
    const supabase = createClient();
    const {
      data: { session },
    } = await supabase.auth.getSession();
    if (!session?.access_token) {
      throw new Error("Your session expired. Please sign in again.");
    }
    return session.access_token;
  }, []);

  const loadTransactions = React.useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const token = await getToken();
      const [rows, docs] = await Promise.all([
        listTransactions(businessId, token, {
          transaction_type: typeFilter,
          start_date: startDate || undefined,
          end_date: endDate || undefined,
        }),
        listDocuments(businessId, token).catch(() => []),
      ]);
      const docMap: Record<string, string> = {};
      for (const doc of docs) {
        if (doc.transaction_id) {
          docMap[doc.transaction_id] = doc.id;
        }
      }
      setTransactions(rows);
      setReceiptDocByTx(docMap);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load transactions."
      );
    } finally {
      setLoading(false);
    }
  }, [businessId, endDate, getToken, startDate, typeFilter]);

  React.useEffect(() => {
    let active = true;

    async function fetchFiltered() {
      try {
        const token = await getToken();
        const [rows, docs] = await Promise.all([
          listTransactions(businessId, token, {
            transaction_type: typeFilter,
            start_date: startDate || undefined,
            end_date: endDate || undefined,
          }),
          listDocuments(businessId, token).catch(() => []),
        ]);
        if (active) {
          const docMap: Record<string, string> = {};
          for (const doc of docs) {
            if (doc.transaction_id) {
              docMap[doc.transaction_id] = doc.id;
            }
          }
          setTransactions(rows);
          setReceiptDocByTx(docMap);
          setError(null);
        }
      } catch (err) {
        if (active) {
          setError(
            err instanceof Error ? err.message : "Failed to load transactions."
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void fetchFiltered();
    return () => {
      active = false;
    };
  }, [businessId, endDate, getToken, startDate, typeFilter]);

  async function handleViewReceipt(docId: string) {
    setError(null);
    try {
      const token = await getToken();
      const res = await getDocumentSignedUrl(businessId, token, docId);
      window.open(res.signed_url, "_blank", "noopener,noreferrer");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to open linked receipt."
      );
    }
  }

  function openNewForm(type: TransactionType) {
    setEditingId(null);
    setForm({
      transaction_type: type,
      amount: "",
      category: type === "sale" ? SALE_CATEGORIES[0] : EXPENSE_CATEGORIES[0],
      transaction_date: today,
      description: "",
    });
    setShowForm(true);
    setError(null);
    setSuccess(null);
  }

  function openEditForm(tx: Transaction) {
    setEditingId(tx.id);
    setForm({
      transaction_type: tx.transaction_type,
      amount: tx.amount,
      category: tx.category,
      transaction_date: tx.transaction_date,
      description: tx.description,
    });
    setShowForm(true);
    setError(null);
    setSuccess(null);
  }

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    setSubmitting(true);

    try {
      const token = await getToken();
      if (editingId) {
        await updateTransaction(editingId, token, {
          transaction_type: form.transaction_type,
          amount: form.amount.trim(),
          category: form.category,
          transaction_date: form.transaction_date,
          description: form.description.trim(),
        });
        setSuccess("Transaction updated.");
      } else {
        await createTransaction(businessId, token, {
          transaction_type: form.transaction_type,
          amount: form.amount.trim(),
          category: form.category,
          transaction_date: form.transaction_date,
          description: form.description.trim(),
        });
        setSuccess("Transaction saved.");
      }
      setShowForm(false);
      setEditingId(null);
      await loadTransactions();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to save transaction."
      );
    } finally {
      setSubmitting(false);
    }
  }

  async function handleDelete(txId: string) {
    setError(null);
    setSuccess(null);
    setDeletingId(txId);
    try {
      const token = await getToken();
      await deleteTransaction(txId, token);
      setSuccess("Transaction deleted.");
      await loadTransactions();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to delete transaction."
      );
    } finally {
      setDeletingId(null);
    }
  }

  const categoryOptions =
    form.transaction_type === "sale" ? SALE_CATEGORIES : EXPENSE_CATEGORIES;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <Button size="sm" onClick={() => openNewForm("sale")}>
            <Plus className="h-4 w-4" />
            Add Sale
          </Button>
          <Button
            size="sm"
            variant="outline"
            onClick={() => openNewForm("expense")}
          >
            <Plus className="h-4 w-4" />
            Add Expense
          </Button>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center gap-1.5 text-xs text-neutral-500">
            <Filter className="h-3.5 w-3.5" />
            <span>Filter:</span>
          </div>
          <select
            aria-label="Filter by transaction type"
            value={typeFilter}
            onChange={(e) =>
              setTypeFilter(e.target.value as TransactionType | "")
            }
            className="h-9 rounded-lg border border-neutral-300 bg-white px-2.5 text-xs text-neutral-800"
          >
            <option value="">All types</option>
            <option value="sale">Sales</option>
            <option value="expense">Expenses</option>
          </select>
          <Input
            aria-label="Start date"
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="h-9 w-auto text-xs"
          />
          <Input
            aria-label="End date"
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="h-9 w-auto text-xs"
          />
          {typeFilter || startDate || endDate ? (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                setTypeFilter("");
                setStartDate("");
                setEndDate("");
              }}
            >
              Clear
            </Button>
          ) : null}
        </div>
      </div>

      {success ? <SuccessBanner message={success} /> : null}
      {error ? (
        <ErrorState message={error} onRetry={() => void loadTransactions()} />
      ) : null}

      {showForm ? (
        <Card>
          <CardHeader>
            <CardTitle>
              {editingId ? "Edit Transaction" : "New Transaction"}
            </CardTitle>
            <CardDescription>
              All monetary values are stored in {currency} with exact 2-decimal precision.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div className="space-y-1.5">
                  <Label htmlFor="txType">Type</Label>
                  <select
                    id="txType"
                    value={form.transaction_type}
                    onChange={(e) => {
                      const nextType = e.target.value as TransactionType;
                      setForm({
                        ...form,
                        transaction_type: nextType,
                        category:
                          nextType === "sale"
                            ? SALE_CATEGORIES[0]
                            : EXPENSE_CATEGORIES[0],
                      });
                    }}
                    className="flex h-10 w-full rounded-lg border border-neutral-300 bg-white px-3 py-2 text-sm"
                  >
                    <option value="sale">Sale</option>
                    <option value="expense">Expense</option>
                  </select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="txAmount">Amount ({currency})</Label>
                  <Input
                    id="txAmount"
                    type="number"
                    step="0.01"
                    min="0.01"
                    required
                    placeholder="0.00"
                    value={form.amount}
                    onChange={(e) =>
                      setForm({ ...form, amount: e.target.value })
                    }
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="txCategory">Category</Label>
                  <select
                    id="txCategory"
                    value={form.category}
                    onChange={(e) =>
                      setForm({ ...form, category: e.target.value })
                    }
                    className="flex h-10 w-full rounded-lg border border-neutral-300 bg-white px-3 py-2 text-sm"
                  >
                    {categoryOptions.map((cat) => (
                      <option key={cat} value={cat}>
                        {cat}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="txDate">Date</Label>
                  <Input
                    id="txDate"
                    type="date"
                    required
                    value={form.transaction_date}
                    onChange={(e) =>
                      setForm({ ...form, transaction_date: e.target.value })
                    }
                  />
                </div>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="txDescription">Description</Label>
                <Input
                  id="txDescription"
                  type="text"
                  required
                  placeholder="e.g., Morning retail grocery sales"
                  value={form.description}
                  onChange={(e) =>
                    setForm({ ...form, description: e.target.value })
                  }
                />
              </div>

              <div className="flex items-center gap-2">
                <Button type="submit" disabled={submitting}>
                  {submitting ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Saving...
                    </>
                  ) : (
                    <>
                      <Check className="h-4 w-4" />
                      {editingId ? "Update transaction" : "Save transaction"}
                    </>
                  )}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => {
                    setShowForm(false);
                    setEditingId(null);
                  }}
                >
                  <X className="h-4 w-4" />
                  Cancel
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      ) : null}

      <Card>
        <CardHeader>
          <CardTitle>Ledger Records</CardTitle>
          <CardDescription>
            {transactions.length} confirmed record{transactions.length === 1 ? "" : "s"}
          </CardDescription>
        </CardHeader>
        <CardContent>
          {loading ? (
            <LoadingState message="Loading confirmed transactions..." />
          ) : transactions.length === 0 ? (
            <EmptyState
              title="No matching transactions found"
              description="Add a sale or expense above, or clear active date/type filters."
              action={
                <Button size="sm" onClick={() => openNewForm("sale")}>
                  <Plus className="h-4 w-4" />
                  Record your first sale
                </Button>
              }
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-neutral-200 text-xs uppercase text-neutral-500">
                    <th className="py-3 pr-4 font-medium">Date</th>
                    <th className="py-3 pr-4 font-medium">Type</th>
                    <th className="py-3 pr-4 font-medium">Category</th>
                    <th className="py-3 pr-4 font-medium">Description</th>
                    <th className="py-3 pr-4 text-right font-medium">Amount</th>
                    <th className="py-3 text-right font-medium">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-neutral-100">
                  {transactions.map((tx) => (
                    <tr key={tx.id} className="hover:bg-neutral-50/70">
                      <td className="py-3 pr-4 whitespace-nowrap text-neutral-600">
                        {tx.transaction_date}
                      </td>
                      <td className="py-3 pr-4">
                        <Badge
                          variant={
                            tx.transaction_type === "sale" ? "default" : "neutral"
                          }
                        >
                          {tx.transaction_type === "sale" ? "Sale" : "Expense"}
                        </Badge>
                      </td>
                      <td className="py-3 pr-4 text-neutral-700">
                        {tx.category}
                      </td>
                      <td className="py-3 pr-4 text-neutral-900">
                        {tx.description}
                      </td>
                      <td
                        className={`py-3 pr-4 text-right font-mono font-medium whitespace-nowrap ${
                          tx.transaction_type === "sale"
                            ? "text-emerald-700"
                            : "text-neutral-900"
                        }`}
                      >
                        {tx.transaction_type === "sale" ? "+" : "-"}
                        {formatMoney(tx.amount, currency)}
                      </td>
                      <td className="py-3 text-right whitespace-nowrap">
                        <div className="inline-flex items-center gap-1">
                          {receiptDocByTx[tx.id] ? (
                            <Button
                              variant="ghost"
                              size="icon"
                              aria-label="View linked receipt"
                              title="View linked receipt"
                              onClick={() =>
                                void handleViewReceipt(receiptDocByTx[tx.id])
                              }
                            >
                              <FileText className="h-4 w-4 text-emerald-700" />
                            </Button>
                          ) : null}
                          <Button
                            variant="ghost"
                            size="icon"
                            aria-label="Edit transaction"
                            onClick={() => openEditForm(tx)}
                          >
                            <Pencil className="h-4 w-4" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            aria-label="Delete transaction"
                            disabled={deletingId === tx.id}
                            onClick={() => void handleDelete(tx.id)}
                          >
                            {deletingId === tx.id ? (
                              <Loader2 className="h-4 w-4 animate-spin" />
                            ) : (
                              <Trash2 className="h-4 w-4 text-red-600" />
                            )}
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
