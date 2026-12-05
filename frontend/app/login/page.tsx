"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { ArrowRight, KeyRound, Loader2, Mail, X } from "lucide-react";
import { requestPasswordReset, resendVerificationEmail } from "@/lib/api";
import { BizMateLogo } from "@/components/shared/bizmate-logo";
import { ThemeToggle } from "@/components/shared/theme-toggle";
import { createClient } from "@/lib/supabase/client";
import { getSupabaseConfig } from "@/lib/supabase/config";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Alert } from "@/components/ui/alert";

function LoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const redirectTo = searchParams.get("redirectTo") || "/dashboard";
  const queryError = searchParams.get("error");
  const isVerified = searchParams.get("verified") === "1";
  const { isConfigured } = getSupabaseConfig();

  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [loading, setLoading] = React.useState(false);
  const [resending, setResending] = React.useState(false);
  const [error, setError] = React.useState<string | null>(queryError);
  const [notice, setNotice] = React.useState<string | null>(
    isVerified ? "Email verified! Sign in to continue." : null
  );
  const [showResend, setShowResend] = React.useState(false);

  // Forgot password modal state
  const [forgotOpen, setForgotOpen] = React.useState(false);
  const [resetEmail, setResetEmail] = React.useState("");
  const [sendingReset, setSendingReset] = React.useState(false);
  const [resetError, setResetError] = React.useState<string | null>(null);
  const [resetNotice, setResetNotice] = React.useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    setShowResend(false);

    if (!isConfigured) {
      setError("Supabase environment variables are not configured in frontend/.env.local.");
      return;
    }

    setLoading(true);
    try {
      const supabase = createClient();
      const { error: signInError } = await supabase.auth.signInWithPassword({
        email: email.trim(),
        password,
      });

      if (signInError) {
        setError(signInError.message);
        if (signInError.message.toLowerCase().includes("confirm")) {
          setShowResend(true);
        }
        return;
      }

      router.push(redirectTo);
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to sign in.");
    } finally {
      setLoading(false);
    }
  }

  async function handleResend() {
    const cleaned = email.trim().toLowerCase();
    if (!cleaned) {
      setError("Enter your email address first to resend the verification email.");
      return;
    }
    setResending(true);
    setError(null);
    setNotice(null);
    try {
      const res = await resendVerificationEmail(cleaned);
      setNotice(res.message);
      setShowResend(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to resend verification email.");
    } finally {
      setResending(false);
    }
  }

  async function handleForgotSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setResetError(null);
    setResetNotice(null);

    const cleaned = resetEmail.trim().toLowerCase();
    if (!cleaned) {
      setResetError("Please enter your email address.");
      return;
    }

    setSendingReset(true);
    try {
      const res = await requestPasswordReset(cleaned);
      setResetNotice(res.message);
    } catch (err) {
      setResetError(
        err instanceof Error ? err.message : "Unable to send password reset email."
      );
    } finally {
      setSendingReset(false);
    }
  }

  return (
    <>
      <Card className="w-full max-w-md">
        <CardHeader className="space-y-1">
          <div className="pb-2">
            <Link href="/">
              <BizMateLogo size="sm" />
            </Link>
          </div>
          <CardTitle className="text-xl">Sign in to your business</CardTitle>
          <CardDescription>
            Enter your email and password to access your ledger and AI tools.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {!isConfigured ? (
            <Alert variant="warning">
              Supabase credentials are not configured yet. Add{" "}
              <code className="font-mono text-xs">NEXT_PUBLIC_SUPABASE_URL</code> and{" "}
              <code className="font-mono text-xs">NEXT_PUBLIC_SUPABASE_ANON_KEY</code> to{" "}
              <code className="font-mono text-xs">frontend/.env.local</code>.
            </Alert>
          ) : null}

          {notice ? <Alert variant="success">{notice}</Alert> : null}
          {error ? <Alert variant="destructive">{error}</Alert> : null}
          {showResend ? (
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="w-full"
              disabled={resending}
              onClick={() => void handleResend()}
            >
              {resending ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Sending verification email...
                </>
              ) : (
                <>
                  <Mail className="h-4 w-4" />
                  Resend verification email
                </>
              )}
            </Button>
          ) : null}

          <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                autoComplete="email"
                required
                placeholder="owner@lankamart.lk"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <Label htmlFor="password">Password</Label>
                <button
                  type="button"
                  onClick={() => {
                    setResetEmail(email.trim());
                    setResetError(null);
                    setResetNotice(null);
                    setForgotOpen(true);
                  }}
                  className="text-xs font-medium text-emerald-700 hover:underline dark:text-emerald-400 cursor-pointer"
                >
                  Forgot password?
                </button>
              </div>
              <Input
                id="password"
                type="password"
                autoComplete="current-password"
                required
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>

            <Button type="submit" className="w-full" disabled={loading}>
              {loading ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Signing in...
                </>
              ) : (
                <>
                  Sign in
                  <ArrowRight className="h-4 w-4" />
                </>
              )}
            </Button>
          </form>

          <p className="text-center text-sm text-neutral-600 dark:text-neutral-400">
            New to BizMate AI?{" "}
            <Link
              href="/register"
              className="font-medium text-emerald-700 hover:underline dark:text-emerald-400"
            >
              Create an account
            </Link>
          </p>
        </CardContent>
      </Card>

      {/* Forgot Password Modal */}
      {forgotOpen ? (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs"
          role="dialog"
          aria-modal="true"
          aria-labelledby="forgot-password-title"
        >
          <Card className="w-full max-w-md shadow-xl">
            <CardHeader className="flex flex-row items-start justify-between space-y-0">
              <div className="space-y-1">
                <CardTitle id="forgot-password-title" className="flex items-center gap-2 text-lg">
                  <KeyRound className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
                  Reset your password
                </CardTitle>
                <CardDescription>
                  We&apos;ll send a password reset link to your email via Resend.
                </CardDescription>
              </div>
              <Button
                type="button"
                variant="ghost"
                size="icon"
                aria-label="Close modal"
                onClick={() => setForgotOpen(false)}
              >
                <X className="h-4 w-4" />
              </Button>
            </CardHeader>
            <CardContent className="space-y-4">
              {resetError ? <Alert variant="destructive">{resetError}</Alert> : null}
              {resetNotice ? <Alert variant="success">{resetNotice}</Alert> : null}

              <form onSubmit={(e) => void handleForgotSubmit(e)} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="resetEmail">Account email</Label>
                  <Input
                    id="resetEmail"
                    type="email"
                    required
                    placeholder="owner@lankamart.lk"
                    value={resetEmail}
                    onChange={(e) => setResetEmail(e.target.value)}
                  />
                </div>
                <div className="flex items-center justify-end gap-2">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => setForgotOpen(false)}
                  >
                    Cancel
                  </Button>
                  <Button type="submit" disabled={sendingReset}>
                    {sendingReset ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" />
                        Sending...
                      </>
                    ) : (
                      "Send reset link"
                    )}
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        </div>
      ) : null}
    </>
  );
}

export default function LoginPage() {
  return (
    <div className="relative flex min-h-screen items-center justify-center bg-neutral-50 px-4 py-12 dark:bg-neutral-950">
      <div className="absolute right-4 top-4">
        <ThemeToggle compact />
      </div>
      <React.Suspense fallback={<div className="text-sm text-neutral-500">Loading...</div>}>
        <LoginForm />
      </React.Suspense>
    </div>
  );
}
