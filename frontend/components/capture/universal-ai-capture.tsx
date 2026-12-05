"use client";

import * as React from "react";
import Link from "next/link";
import {
  AlertTriangle,
  Camera,
  Check,
  FileText,
  Loader2,
  Sparkles,
  Upload,
  X,
} from "lucide-react";
import {
  captureReceiptWithAi,
  captureTextWithAi,
  confirmAiProposal,
  discardUnconfirmedDocument,
  formatMoney,
} from "@/lib/api";
import { createClient } from "@/lib/supabase/client";
import {
  EXPENSE_CATEGORIES,
  SALE_CATEGORIES,
  type AiTransactionProposal,
  type TransactionType,
} from "@/types/database";
import { Alert } from "@/components/ui/alert";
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
import { SuccessBanner } from "@/components/shared/state-feedback";

interface EditableProposal {
  source: "receipt" | "text";
  document_id: string | null;
  document_type: string | null;
  merchant_name: string | null;
  is_readable: boolean;
  transaction_type: TransactionType | "";
  amount: string;
  tax_amount: string | null;
  currency: string;
  description: string;
  category: string;
  transaction_date: string;
  items: AiTransactionProposal["items"];
  missing_fields: string[];
  needs_clarification: boolean;
  clarification_question: string | null;
  duplicate_warning: string | null;
}

const MAX_FILE_BYTES = 5 * 1024 * 1024;
const ALLOWED_MIME_TYPES = new Set([
  "image/jpeg",
  "image/jpg",
  "image/png",
  "image/webp",
  "application/pdf",
]);

const SAMPLE_TEXT_PROMPTS = [
  "I sold groceries worth 12,500 rupees today.",
  "I spent 3,000 rupees buying products from my supplier.",
  "Paid 1,500 rupees for electricity.",
];

function toEditableProposal(
  raw: AiTransactionProposal,
  fallbackCurrency: string
): EditableProposal {
  return {
    source: raw.source,
    document_id: raw.document_id,
    document_type: raw.document_type,
    merchant_name: raw.merchant_name,
    is_readable: raw.is_readable,
    transaction_type: raw.transaction_type ?? "",
    amount: raw.amount ?? "",
    tax_amount: raw.tax_amount,
    currency: raw.currency || fallbackCurrency,
    description: raw.description ?? "",
    category: raw.category ?? "",
    transaction_date: raw.transaction_date ?? "",
    items: raw.items ?? [],
    missing_fields: raw.missing_fields ?? [],
    needs_clarification: raw.needs_clarification,
    clarification_question: raw.clarification_question,
    duplicate_warning: raw.duplicate_warning,
  };
}

export function UniversalAiCapture({
  businessId,
  currency = "LKR",
}: {
  businessId: string;
  currency?: string;
}) {
  const [mode, setMode] = React.useState<"receipt" | "text">("receipt");
  const [selectedFile, setSelectedFile] = React.useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = React.useState<string | null>(null);
  const [textInput, setTextInput] = React.useState("");
  const [processing, setProcessing] = React.useState(false);
  const [saving, setSaving] = React.useState(false);
  const [pendingProposals, setPendingProposals] = React.useState<EditableProposal[]>([]);
  const [savedNotice, setSavedNotice] = React.useState<string | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const fileInputRef = React.useRef<HTMLInputElement | null>(null);

  const proposal = pendingProposals[0] ?? null;

  function setProposal(
    next:
      | EditableProposal
      | null
      | ((prev: EditableProposal | null) => EditableProposal | null)
  ) {
    setPendingProposals((prevList) => {
      const current = prevList[0] ?? null;
      const resolved = typeof next === "function" ? next(current) : next;
      if (resolved === null) {
        return prevList.slice(1);
      }
      if (prevList.length === 0) {
        return [resolved];
      }
      return [resolved, ...prevList.slice(1)];
    });
  }

  React.useEffect(() => {
    return () => {
      if (previewUrl) {
        URL.revokeObjectURL(previewUrl);
      }
    };
  }, [previewUrl]);

  async function getAccessToken(): Promise<string> {
    const supabase = createClient();
    const {
      data: { session },
    } = await supabase.auth.getSession();
    if (!session?.access_token) {
      throw new Error("Your session expired. Please sign in again.");
    }
    return session.access_token;
  }

  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    setError(null);
    setSavedNotice(null);
    const file = e.target.files?.[0] ?? null;
    if (!file) return;

    if (!ALLOWED_MIME_TYPES.has(file.type.toLowerCase())) {
      setError(
        "Unsupported file format. Upload a PNG, JPG, WebP image or PDF receipt."
      );
      return;
    }

    if (file.size === 0) {
      setError("The selected file is empty.");
      return;
    }

    if (file.size > MAX_FILE_BYTES) {
      setError("Receipt file exceeds the 5 MB limit.");
      return;
    }

    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
    }

    setSelectedFile(file);
    setPreviewUrl(
      file.type.startsWith("image/") ? URL.createObjectURL(file) : null
    );
  }

  async function handleExtract() {
    setError(null);
    setSavedNotice(null);

    if (mode === "receipt" && !selectedFile) {
      setError("Please select a receipt image or PDF first.");
      return;
    }
    if (mode === "text" && textInput.trim().length < 2) {
      setError("Please enter a transaction description first.");
      return;
    }

    setProcessing(true);
    try {
      const token = await getAccessToken();

      // If replacing a previous unconfirmed receipt proposal, discard it cleanly
      if (proposal?.document_id) {
        await discardUnconfirmedDocument(
          businessId,
          token,
          proposal.document_id
        ).catch(() => undefined);
      }

      const extracted =
        mode === "receipt"
          ? await captureReceiptWithAi(businessId, token, selectedFile!)
          : await captureTextWithAi(businessId, token, textInput.trim());

      const allProposals = [
        extracted,
        ...(extracted.additional_proposals ?? []),
      ].map((item) => toEditableProposal(item, currency));
      setPendingProposals(allProposals);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "AI extraction failed. Please retry or enter the transaction manually."
      );
    } finally {
      setProcessing(false);
    }
  }

  function handleManualFallback() {
    setError(null);
    setSavedNotice(null);
    setProposal({
      source: mode,
      document_id: proposal?.document_id ?? null,
      document_type: mode === "receipt" ? "receipt" : null,
      merchant_name: null,
      is_readable: true,
      transaction_type: "expense",
      amount: "",
      tax_amount: null,
      currency,
      description: mode === "text" ? textInput.trim() : "",
      category: EXPENSE_CATEGORIES[0],
      transaction_date: new Date().toISOString().slice(0, 10),
      items: [],
      missing_fields: [],
      needs_clarification: false,
      clarification_question: null,
      duplicate_warning: null,
    });
  }

  async function handleConfirmProposal(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    if (!proposal) return;

    if (!proposal.transaction_type) {
      setError("Please choose whether this transaction is a Sale or an Expense.");
      return;
    }

    const numeric = Number(proposal.amount);
    if (!proposal.amount.trim() || Number.isNaN(numeric) || numeric <= 0) {
      setError("Please enter a valid positive amount before confirming.");
      return;
    }

    if (!proposal.category) {
      setError("Please select a transaction category.");
      return;
    }

    if (!proposal.transaction_date) {
      setError("Please select the transaction date.");
      return;
    }

    if (!proposal.description.trim()) {
      setError("Please enter a short description.");
      return;
    }

    setSaving(true);
    try {
      const token = await getAccessToken();
      const result = await confirmAiProposal(businessId, token, {
        transaction_type: proposal.transaction_type,
        amount: proposal.amount.trim(),
        description: proposal.description.trim(),
        category: proposal.category,
        transaction_date: proposal.transaction_date,
        document_id: proposal.document_id,
      });

      const remainingCount = Math.max(pendingProposals.length - 1, 0);
      setSavedNotice(
        `Saved ${result.transaction.transaction_type} of ${formatMoney(
          result.transaction.amount,
          currency
        )} (${result.transaction.category})${
          result.linked_document_id ? " with linked receipt" : ""
        }.${
          remainingCount > 0
            ? ` ${remainingCount} more extracted transaction${
                remainingCount === 1 ? "" : "s"
              } ready to review below.`
            : ""
        }`
      );
      setProposal(null);
      if (remainingCount === 0) {
        setTextInput("");
        setSelectedFile(null);
        if (previewUrl) {
          URL.revokeObjectURL(previewUrl);
          setPreviewUrl(null);
        }
        if (fileInputRef.current) {
          fileInputRef.current.value = "";
        }
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to save confirmed transaction."
      );
    } finally {
      setSaving(false);
    }
  }

  async function handleCancelProposal() {
    setError(null);
    const docId = proposal?.document_id;
    setProposal(null);

    if (docId) {
      try {
        const token = await getAccessToken();
        await discardUnconfirmedDocument(businessId, token, docId);
      } catch {
        // Non-blocking cleanup
      }
    }

    setSavedNotice("Proposal discarded. No transaction was saved.");
  }

  const categories =
    proposal?.transaction_type === "sale"
      ? SALE_CATEGORIES
      : proposal?.transaction_type === "expense"
        ? EXPENSE_CATEGORIES
        : [];

  const isMissing = (field: string) =>
    proposal?.missing_fields.includes(field) ?? false;

  return (
    <div className="space-y-6">
      <Alert variant="default">
        <span className="font-medium">Human-in-the-loop safety:</span>{" "}
        Gemini only proposes transactions. Nothing is saved to your books until you
        review and click <strong>Confirm &amp; save</strong>.
      </Alert>

      {savedNotice ? (
        <div className="space-y-2">
          <SuccessBanner message={savedNotice} />
          <div className="flex flex-wrap gap-2">
            <Link href="/dashboard">
              <Button variant="outline" size="sm">
                View updated dashboard
              </Button>
            </Link>
            <Link href="/transactions">
              <Button variant="outline" size="sm">
                View in transactions
              </Button>
            </Link>
          </div>
        </div>
      ) : null}

      {error ? (
        <Alert variant="destructive" className="flex flex-wrap items-center justify-between gap-3">
          <span>{error}</span>
          {!proposal ? (
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={handleManualFallback}
            >
              Enter manually
            </Button>
          ) : null}
        </Alert>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Left: Input Capture */}
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between gap-2">
              <CardTitle>1. Capture Input</CardTitle>
              <Badge variant="default">Gemini AI</Badge>
            </div>
            <CardDescription>
              Upload a receipt photo or describe your sale or expense in plain language.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-2 gap-2 rounded-lg bg-neutral-100 p-1">
              <button
                type="button"
                onClick={() => {
                  setMode("receipt");
                  setError(null);
                }}
                className={`flex items-center justify-center gap-2 rounded-md px-3 py-2 text-sm font-medium transition-colors cursor-pointer ${
                  mode === "receipt"
                    ? "bg-white text-emerald-700 shadow-xs"
                    : "text-neutral-600 hover:text-neutral-900"
                }`}
              >
                <Camera className="h-4 w-4" />
                Receipt Photo
              </button>
              <button
                type="button"
                onClick={() => {
                  setMode("text");
                  setError(null);
                }}
                className={`flex items-center justify-center gap-2 rounded-md px-3 py-2 text-sm font-medium transition-colors cursor-pointer ${
                  mode === "text"
                    ? "bg-white text-emerald-700 shadow-xs"
                    : "text-neutral-600 hover:text-neutral-900"
                }`}
              >
                <FileText className="h-4 w-4" />
                Text Input
              </button>
            </div>

            {mode === "receipt" ? (
              <div className="space-y-4">
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="image/png,image/jpeg,image/webp,application/pdf"
                  className="hidden"
                  onChange={handleFileChange}
                />
                <div className="flex flex-col items-center justify-center gap-3 rounded-xl border-2 border-dashed border-neutral-300 bg-neutral-50 p-6 text-center">
                  <Upload className="h-6 w-6 text-emerald-600" />
                  <div className="space-y-1">
                    <p className="text-sm font-medium text-neutral-800">
                      {selectedFile
                        ? selectedFile.name
                        : "Upload supplier or shop receipt"}
                    </p>
                    <p className="text-xs text-neutral-500">
                      PNG, JPG, WebP, or PDF up to 5 MB (stored privately)
                    </p>
                  </div>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => fileInputRef.current?.click()}
                  >
                    Choose receipt file
                  </Button>
                </div>

                {previewUrl ? (
                  <div className="overflow-hidden rounded-lg border border-neutral-200 bg-white p-2">
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img
                      src={previewUrl}
                      alt="Uploaded receipt preview"
                      className="max-h-56 w-full rounded object-contain"
                    />
                  </div>
                ) : null}
              </div>
            ) : (
              <div className="space-y-3">
                <Label htmlFor="nlTransaction">Describe your transaction</Label>
                <textarea
                  id="nlTransaction"
                  rows={4}
                  value={textInput}
                  onChange={(e) => setTextInput(e.target.value)}
                  placeholder="e.g., I sold groceries worth 12,500 rupees today."
                  className="w-full rounded-lg border border-neutral-300 bg-white px-3 py-2 text-sm text-neutral-900 placeholder:text-neutral-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-600"
                />
                <div className="flex flex-wrap gap-1.5">
                  {SAMPLE_TEXT_PROMPTS.map((sample) => (
                    <button
                      key={sample}
                      type="button"
                      onClick={() => setTextInput(sample)}
                      className="rounded-full border border-neutral-200 bg-neutral-50 px-2.5 py-1 text-xs text-neutral-600 hover:border-emerald-300 hover:bg-emerald-50 hover:text-emerald-800 cursor-pointer"
                    >
                      {sample}
                    </button>
                  ))}
                </div>
              </div>
            )}

            <Button
              type="button"
              className="w-full"
              onClick={() => void handleExtract()}
              disabled={processing || saving}
            >
              {processing ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Extracting with Gemini...
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" />
                  Extract transaction proposal
                </>
              )}
            </Button>
          </CardContent>
        </Card>

        {/* Right: Editable Proposal */}
        <Card>
          <CardHeader>
            <CardTitle>2. Review &amp; Confirm Proposal</CardTitle>
            <CardDescription>
              Verify extracted values, fill any highlighted fields, and confirm to save.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {processing ? (
              <div className="flex flex-col items-center justify-center gap-3 py-12 text-center">
                <Loader2 className="h-6 w-6 animate-spin text-emerald-600" />
                <p className="text-sm text-neutral-600">
                  Gemini is analyzing your {mode === "receipt" ? "receipt" : "message"}...
                </p>
              </div>
            ) : !proposal ? (
              <div className="rounded-xl border border-dashed border-neutral-300 bg-neutral-50 p-8 text-center">
                <p className="text-sm font-medium text-neutral-700">
                  No active proposal yet
                </p>
                <p className="mt-1 text-xs text-neutral-500">
                  Upload a receipt or enter text on the left to extract an editable proposal.
                </p>
              </div>
            ) : (
              <form
                onSubmit={(e) => void handleConfirmProposal(e)}
                className="space-y-4"
              >
                {pendingProposals.length > 1 ? (
                  <Alert variant="success">
                    <strong>{pendingProposals.length} transactions detected</strong> — review
                    and confirm each proposal one by one below.
                  </Alert>
                ) : null}

                {proposal.duplicate_warning ? (
                  <Alert variant="warning" className="flex items-start gap-2.5">
                    <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                    <span>{proposal.duplicate_warning}</span>
                  </Alert>
                ) : null}

                {proposal.clarification_question ? (
                  <Alert
                    variant={proposal.is_readable ? "warning" : "destructive"}
                  >
                    {proposal.clarification_question}
                  </Alert>
                ) : null}

                {(proposal.merchant_name ||
                  proposal.tax_amount ||
                  proposal.document_id) ? (
                  <div className="rounded-lg border border-neutral-200 bg-neutral-50 px-3 py-2 text-xs text-neutral-600 space-y-1">
                    {proposal.merchant_name ? (
                      <p>
                        <strong>Merchant:</strong> {proposal.merchant_name}
                      </p>
                    ) : null}
                    {proposal.tax_amount ? (
                      <p>
                        <strong>Extracted Tax:</strong>{" "}
                        {formatMoney(proposal.tax_amount, proposal.currency)}
                      </p>
                    ) : null}
                    {proposal.document_id ? (
                      <p className="text-emerald-700">
                        Receipt uploaded privately and ready to link upon confirmation.
                      </p>
                    ) : null}
                  </div>
                ) : null}

                {proposal.items.length > 0 ? (
                  <div className="rounded-lg border border-neutral-200 p-3 text-xs">
                    <p className="mb-1.5 font-medium text-neutral-700">
                      Detected Receipt Items
                    </p>
                    <ul className="space-y-1 text-neutral-600">
                      {proposal.items.slice(0, 6).map((item, idx) => (
                        <li key={`${item.name}-${idx}`} className="flex justify-between gap-2">
                          <span>
                            {item.name}
                            {item.quantity ? ` (${item.quantity})` : ""}
                          </span>
                          {item.amount ? (
                            <span className="font-mono">{item.amount}</span>
                          ) : null}
                        </li>
                      ))}
                    </ul>
                  </div>
                ) : null}

                <div className="grid grid-cols-2 gap-3">
                  <div className="space-y-1.5">
                    <Label htmlFor="proposalType">Type *</Label>
                    <select
                      id="proposalType"
                      required
                      value={proposal.transaction_type}
                      onChange={(e) => {
                        const nextType = e.target.value as TransactionType | "";
                        setProposal({
                          ...proposal,
                          transaction_type: nextType,
                          category:
                            nextType === "sale"
                              ? SALE_CATEGORIES[0]
                              : nextType === "expense"
                                ? EXPENSE_CATEGORIES[0]
                                : "",
                        });
                      }}
                      className={`flex h-10 w-full rounded-lg border px-3 py-2 text-sm ${
                        isMissing("transaction_type") || !proposal.transaction_type
                          ? "border-amber-400 bg-amber-50/40"
                          : "border-neutral-300 bg-white"
                      }`}
                    >
                      <option value="">Select type...</option>
                      <option value="sale">Sale</option>
                      <option value="expense">Expense</option>
                    </select>
                  </div>

                  <div className="space-y-1.5">
                    <Label htmlFor="proposalAmount">
                      Amount ({proposal.currency}) *
                    </Label>
                    <Input
                      id="proposalAmount"
                      type="number"
                      step="0.01"
                      min="0.01"
                      required
                      placeholder="Enter exact amount"
                      value={proposal.amount}
                      onChange={(e) =>
                        setProposal({ ...proposal, amount: e.target.value })
                      }
                      className={
                        isMissing("amount") || !proposal.amount
                          ? "border-amber-400 bg-amber-50/40"
                          : ""
                      }
                    />
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div className="space-y-1.5">
                    <Label htmlFor="proposalCategory">Category *</Label>
                    <select
                      id="proposalCategory"
                      required
                      disabled={!proposal.transaction_type}
                      value={proposal.category}
                      onChange={(e) =>
                        setProposal({ ...proposal, category: e.target.value })
                      }
                      className={`flex h-10 w-full rounded-lg border px-3 py-2 text-sm ${
                        isMissing("category") || !proposal.category
                          ? "border-amber-400 bg-amber-50/40"
                          : "border-neutral-300 bg-white"
                      }`}
                    >
                      <option value="">Select category...</option>
                      {categories.map((cat) => (
                        <option key={cat} value={cat}>
                          {cat}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="space-y-1.5">
                    <Label htmlFor="proposalDate">Date *</Label>
                    <Input
                      id="proposalDate"
                      type="date"
                      required
                      value={proposal.transaction_date}
                      onChange={(e) =>
                        setProposal({
                          ...proposal,
                          transaction_date: e.target.value,
                        })
                      }
                      className={
                        isMissing("transaction_date") || !proposal.transaction_date
                          ? "border-amber-400 bg-amber-50/40"
                          : ""
                      }
                    />
                  </div>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="proposalDescription">Description *</Label>
                  <Input
                    id="proposalDescription"
                    type="text"
                    required
                    placeholder="Short description of sale or expense"
                    value={proposal.description}
                    onChange={(e) =>
                      setProposal({ ...proposal, description: e.target.value })
                    }
                    className={
                      isMissing("description") || !proposal.description
                        ? "border-amber-400 bg-amber-50/40"
                        : ""
                    }
                  />
                </div>

                <div className="flex items-center gap-3 pt-2">
                  <Button type="submit" className="flex-1" disabled={saving}>
                    {saving ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" />
                        Saving...
                      </>
                    ) : (
                      <>
                        <Check className="h-4 w-4" />
                        Confirm &amp; save
                      </>
                    )}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    disabled={saving}
                    onClick={() => void handleCancelProposal()}
                  >
                    <X className="h-4 w-4" />
                    Cancel
                  </Button>
                </div>
              </form>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
