import type {
  AiTransactionProposal,
  AssistantChatResponse,
  AssistantChatTurn,
  Business,
  BusinessCreateInput,
  BusinessDeleteResult,
  BusinessUpdateInput,
  DashboardSummary,
  DocumentRecord,
  DocumentSignedUrlResponse,
  ForgotPasswordResult,
  HealthResponse,
  Profile,
  ProfileUpdateInput,
  RegisterPayload,
  RegisterResult,
  ResendVerificationResult,
  Transaction,
  TransactionConfirmInput,
  TransactionConfirmResult,
  TransactionCreateInput,
  TransactionType,
  TransactionUpdateInput,
} from "@/types/database";

/** Return the configured FastAPI backend base URL without trailing slash. */
export function getApiBaseUrl(): string {
  const raw =
    process.env.NEXT_PUBLIC_API_BASE_URL?.trim() ?? "http://localhost:8000";
  return raw.replace(/\/+$/, "");
}

/** Format a 2-decimal monetary string for display without performing float arithmetic. */
export function formatMoney(amount: string, currency = "LKR"): string {
  const trimmed = amount.trim();
  const negative = trimmed.startsWith("-");
  const unsigned = negative ? trimmed.slice(1) : trimmed;
  const [wholePart = "0", fracPart = "00"] = unsigned.split(".");
  const groupedWhole = wholePart.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  const paddedFrac = `${fracPart}00`.slice(0, 2);
  return `${negative ? "-" : ""}${currency} ${groupedWhole}.${paddedFrac}`;
}

async function apiFetch<T>(
  path: string,
  options: RequestInit & { token?: string } = {}
): Promise<T> {
  const { token, headers, ...rest } = options;
  const mergedHeaders = new Headers(headers);
  if (
    !mergedHeaders.has("Content-Type") &&
    rest.body &&
    !(rest.body instanceof FormData)
  ) {
    mergedHeaders.set("Content-Type", "application/json");
  }
  if (token) {
    mergedHeaders.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    ...rest,
    headers: mergedHeaders,
    cache: "no-store",
  });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const errBody = (await response.json()) as {
        detail?: string;
        errors?: Array<{ msg?: string }>;
      };
      if (errBody.detail) {
        message = errBody.detail;
        if (errBody.errors?.[0]?.msg) {
          message = `${errBody.detail} (${errBody.errors[0].msg})`;
        }
      }
    } catch {
      // Ignore non-JSON error bodies.
    }
    throw new Error(message);
  }

  return (await response.json()) as T;
}

/** Verify backend connectivity via GET /health. */
export async function checkBackendHealth(): Promise<HealthResponse> {
  return apiFetch<HealthResponse>("/health", { method: "GET" });
}

/** Register an account via backend (verified via Resend unless DEBUG=true). */
export async function registerAccount(
  payload: RegisterPayload
): Promise<RegisterResult> {
  return apiFetch<RegisterResult>("/auth/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** Resend account verification email via backend Resend integration. */
export async function resendVerificationEmail(
  email: string
): Promise<ResendVerificationResult> {
  return apiFetch<ResendVerificationResult>("/auth/resend-verification", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

/** Request a password reset email via backend Resend integration. */
export async function requestPasswordReset(
  email: string
): Promise<ForgotPasswordResult> {
  return apiFetch<ForgotPasswordResult>("/auth/forgot-password", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

/** Update the authenticated owner's profile details. */
export async function updateMyProfile(
  token: string,
  payload: ProfileUpdateInput
): Promise<Profile> {
  return apiFetch<Profile>("/auth/profile", {
    method: "PATCH",
    token,
    body: JSON.stringify(payload),
  });
}

/** List all businesses owned by the authenticated user. */
export async function listBusinesses(token: string): Promise<Business[]> {
  return apiFetch<Business[]>("/businesses", {
    method: "GET",
    token,
  });
}

/** Create a new business owned by the authenticated user. */
export async function createBusiness(
  token: string,
  payload: BusinessCreateInput
): Promise<Business> {
  return apiFetch<Business>("/businesses", {
    method: "POST",
    token,
    body: JSON.stringify(payload),
  });
}

/** Update an existing business's settings (name, type, currency). */
export async function updateBusiness(
  businessId: string,
  token: string,
  payload: BusinessUpdateInput
): Promise<Business> {
  return apiFetch<Business>(`/businesses/${businessId}`, {
    method: "PATCH",
    token,
    body: JSON.stringify(payload),
  });
}

/** Delete a secondary business (only allowed when owner has more than one business). */
export async function deleteBusiness(
  businessId: string,
  token: string
): Promise<BusinessDeleteResult> {
  return apiFetch<BusinessDeleteResult>(`/businesses/${businessId}`, {
    method: "DELETE",
    token,
  });
}

export interface TransactionFilters {
  transaction_type?: TransactionType | "";
  category?: string;
  start_date?: string;
  end_date?: string;
}

/** List transactions for a business with optional type and date filters. */
export async function listTransactions(
  businessId: string,
  token: string,
  filters: TransactionFilters = {}
): Promise<Transaction[]> {
  const query = new URLSearchParams();
  if (filters.transaction_type) {
    query.set("transaction_type", filters.transaction_type);
  }
  if (filters.category) {
    query.set("category", filters.category);
  }
  if (filters.start_date) {
    query.set("start_date", filters.start_date);
  }
  if (filters.end_date) {
    query.set("end_date", filters.end_date);
  }
  const qs = query.toString();
  return apiFetch<Transaction[]>(
    `/businesses/${businessId}/transactions${qs ? `?${qs}` : ""}`,
    { method: "GET", token }
  );
}

/** Create a confirmed sale or expense transaction. */
export async function createTransaction(
  businessId: string,
  token: string,
  payload: TransactionCreateInput
): Promise<Transaction> {
  return apiFetch<Transaction>(`/businesses/${businessId}/transactions`, {
    method: "POST",
    token,
    body: JSON.stringify(payload),
  });
}

/** Update an existing transaction by ID. */
export async function updateTransaction(
  transactionId: string,
  token: string,
  payload: TransactionUpdateInput
): Promise<Transaction> {
  return apiFetch<Transaction>(`/transactions/${transactionId}`, {
    method: "PATCH",
    token,
    body: JSON.stringify(payload),
  });
}

/** Delete an existing transaction by ID. */
export async function deleteTransaction(
  transactionId: string,
  token: string
): Promise<{ deleted: boolean; id: string }> {
  return apiFetch<{ deleted: boolean; id: string }>(
    `/transactions/${transactionId}`,
    { method: "DELETE", token }
  );
}

/** Retrieve verified Decimal financial calculations for the dashboard. */
export async function getDashboardSummary(
  businessId: string,
  token: string
): Promise<DashboardSummary> {
  return apiFetch<DashboardSummary>(
    `/businesses/${businessId}/dashboard/summary`,
    { method: "GET", token }
  );
}

/** Upload a receipt image/PDF to private storage and extract a proposal via Gemini. */
export async function captureReceiptWithAi(
  businessId: string,
  token: string,
  file: File
): Promise<AiTransactionProposal> {
  const formData = new FormData();
  formData.append("file", file);
  return apiFetch<AiTransactionProposal>(
    `/businesses/${businessId}/ai/capture/receipt`,
    { method: "POST", token, body: formData }
  );
}

/** Interpret natural-language text via Gemini into an editable proposal. */
export async function captureTextWithAi(
  businessId: string,
  token: string,
  text: string
): Promise<AiTransactionProposal> {
  return apiFetch<AiTransactionProposal>(
    `/businesses/${businessId}/ai/capture/text`,
    {
      method: "POST",
      token,
      body: JSON.stringify({ text }),
    }
  );
}

/** Explicitly confirm a reviewed AI proposal and persist it in Supabase. */
export async function confirmAiProposal(
  businessId: string,
  token: string,
  payload: TransactionConfirmInput
): Promise<TransactionConfirmResult> {
  return apiFetch<TransactionConfirmResult>(
    `/businesses/${businessId}/ai/confirm`,
    {
      method: "POST",
      token,
      body: JSON.stringify(payload),
    }
  );
}

/** List uploaded documents for a business. */
export async function listDocuments(
  businessId: string,
  token: string
): Promise<DocumentRecord[]> {
  return apiFetch<DocumentRecord[]>(`/businesses/${businessId}/documents`, {
    method: "GET",
    token,
  });
}

/** Request a short-lived signed URL for viewing a private receipt document. */
export async function getDocumentSignedUrl(
  businessId: string,
  token: string,
  documentId: string
): Promise<DocumentSignedUrlResponse> {
  return apiFetch<DocumentSignedUrlResponse>(
    `/businesses/${businessId}/documents/${documentId}/url`,
    { method: "GET", token }
  );
}

/** Discard an unlinked receipt document when cancelling an AI proposal. */
export async function discardUnconfirmedDocument(
  businessId: string,
  token: string,
  documentId: string
): Promise<{ deleted: boolean; id: string }> {
  return apiFetch<{ deleted: boolean; id: string }>(
    `/businesses/${businessId}/documents/${documentId}`,
    { method: "DELETE", token }
  );
}

/** Ask BizMate AI Assistant a question backed by verified backend calculation tools. */
export async function askAssistant(
  businessId: string,
  token: string,
  question: string,
  history: AssistantChatTurn[]
): Promise<AssistantChatResponse> {
  return apiFetch<AssistantChatResponse>(
    `/businesses/${businessId}/assistant/chat`,
    {
      method: "POST",
      token,
      body: JSON.stringify({ question, history }),
    }
  );
}
