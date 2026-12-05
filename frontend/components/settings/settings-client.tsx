"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import {
  AlertTriangle,
  Building2,
  Check,
  Loader2,
  Plus,
  Save,
  Trash2,
  User,
} from "lucide-react";
import {
  createBusiness,
  deleteBusiness,
  updateBusiness,
  updateMyProfile,
} from "@/lib/api";
import { setActiveBusinessCookie } from "@/lib/active-business";
import { BUSINESS_TYPES, SUPPORTED_CURRENCIES } from "@/lib/constants";
import { createClient } from "@/lib/supabase/client";
import type { Business } from "@/types/database";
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

interface SettingsClientProps {
  activeBusiness: Business;
  businesses: Business[];
  email: string;
  initialFullName: string;
}

const CUSTOM_TYPE_VALUE = "__custom__";

function resolveInitialTypeState(rawType: string): {
  selected: string;
  custom: string;
} {
  if ((BUSINESS_TYPES as readonly string[]).includes(rawType)) {
    return { selected: rawType, custom: "" };
  }
  return { selected: CUSTOM_TYPE_VALUE, custom: rawType };
}

export function SettingsClient({
  activeBusiness,
  businesses,
  email,
  initialFullName,
}: SettingsClientProps) {
  const router = useRouter();
  const initialType = resolveInitialTypeState(activeBusiness.business_type);

  // Active business form state
  const [businessName, setBusinessName] = React.useState(activeBusiness.business_name);
  const [selectedType, setSelectedType] = React.useState(initialType.selected);
  const [customType, setCustomType] = React.useState(initialType.custom);
  const [currency, setCurrency] = React.useState(activeBusiness.currency);
  const [savingBusiness, setSavingBusiness] = React.useState(false);
  const [businessError, setBusinessError] = React.useState<string | null>(null);
  const [businessSuccess, setBusinessSuccess] = React.useState<string | null>(null);

  // Owner profile form state
  const [fullName, setFullName] = React.useState(initialFullName);
  const [savingProfile, setSavingProfile] = React.useState(false);
  const [profileError, setProfileError] = React.useState<string | null>(null);
  const [profileSuccess, setProfileSuccess] = React.useState<string | null>(null);

  // Create new business inline state
  const [showNewForm, setShowNewForm] = React.useState(false);
  const [newBusinessName, setNewBusinessName] = React.useState("");
  const [newBusinessType, setNewBusinessType] = React.useState<string>(BUSINESS_TYPES[0]);
  const [newCustomType, setNewCustomType] = React.useState("");
  const [newCurrency, setNewCurrency] = React.useState("LKR");
  const [creatingBusiness, setCreatingBusiness] = React.useState(false);
  const [createError, setCreateError] = React.useState<string | null>(null);

  // Delete business confirmation state
  const [showDeleteConfirm, setShowDeleteConfirm] = React.useState(false);
  const [deleteConfirmText, setDeleteConfirmText] = React.useState("");
  const [deletingBusiness, setDeletingBusiness] = React.useState(false);
  const [deleteError, setDeleteError] = React.useState<string | null>(null);

  const canDeleteBusiness = businesses.length > 1;
  const deleteNameMatches =
    deleteConfirmText.trim() === activeBusiness.business_name.trim();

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

  async function handleSaveBusiness(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusinessError(null);
    setBusinessSuccess(null);

    const trimmedName = businessName.trim();
    const resolvedType =
      selectedType === CUSTOM_TYPE_VALUE ? customType.trim() : selectedType.trim();

    if (!trimmedName) {
      setBusinessError("Business name cannot be blank.");
      return;
    }
    if (!resolvedType) {
      setBusinessError("Please enter a business type.");
      return;
    }

    setSavingBusiness(true);
    try {
      const token = await getAccessToken();
      await updateBusiness(activeBusiness.id, token, {
        business_name: trimmedName,
        business_type: resolvedType,
        currency,
      });
      setBusinessSuccess("Business settings saved.");
      router.refresh();
    } catch (err) {
      setBusinessError(
        err instanceof Error ? err.message : "Failed to update business settings."
      );
    } finally {
      setSavingBusiness(false);
    }
  }

  async function handleSaveProfile(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setProfileError(null);
    setProfileSuccess(null);

    const trimmedFullName = fullName.trim();
    if (!trimmedFullName) {
      setProfileError("Full name cannot be blank.");
      return;
    }

    setSavingProfile(true);
    try {
      const token = await getAccessToken();
      await updateMyProfile(token, { full_name: trimmedFullName });
      setProfileSuccess("Owner profile updated.");
      router.refresh();
    } catch (err) {
      setProfileError(
        err instanceof Error ? err.message : "Failed to update owner profile."
      );
    } finally {
      setSavingProfile(false);
    }
  }

  async function handleCreateBusiness(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setCreateError(null);

    const trimmedName = newBusinessName.trim();
    const resolvedType =
      newBusinessType === CUSTOM_TYPE_VALUE
        ? newCustomType.trim()
        : newBusinessType.trim();

    if (!trimmedName) {
      setCreateError("Please enter a business name.");
      return;
    }
    if (!resolvedType) {
      setCreateError("Please enter a business type.");
      return;
    }

    setCreatingBusiness(true);
    try {
      const token = await getAccessToken();
      const created = await createBusiness(token, {
        business_name: trimmedName,
        business_type: resolvedType,
        currency: newCurrency,
      });
      setActiveBusinessCookie(created.id);
      setNewBusinessName("");
      setNewCustomType("");
      setShowNewForm(false);
      router.refresh();
    } catch (err) {
      setCreateError(
        err instanceof Error ? err.message : "Unable to create business."
      );
    } finally {
      setCreatingBusiness(false);
    }
  }

  function handleSwitchBusiness(businessId: string) {
    if (businessId === activeBusiness.id) return;
    setActiveBusinessCookie(businessId);
    router.refresh();
  }

  async function handleDeleteBusiness() {
    if (!canDeleteBusiness || !deleteNameMatches) return;
    setDeleteError(null);
    setDeletingBusiness(true);
    try {
      const token = await getAccessToken();
      await deleteBusiness(activeBusiness.id, token);
      const fallback = businesses.find((b) => b.id !== activeBusiness.id);
      if (fallback) {
        setActiveBusinessCookie(fallback.id);
      }
      setShowDeleteConfirm(false);
      setDeleteConfirmText("");
      router.refresh();
    } catch (err) {
      setDeleteError(
        err instanceof Error ? err.message : "Unable to delete business."
      );
    } finally {
      setDeletingBusiness(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="grid gap-6 md:grid-cols-2">
        {/* Editable Active Business Details */}
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Building2 className="h-5 w-5 text-emerald-600" />
              <CardTitle>Active Business Details</CardTitle>
            </div>
            <CardDescription>
              Customize your business name, category, and display currency.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={(e) => void handleSaveBusiness(e)} className="space-y-4">
              {businessError ? <Alert variant="destructive">{businessError}</Alert> : null}
              {businessSuccess ? <Alert variant="success">{businessSuccess}</Alert> : null}

              <div className="space-y-2">
                <Label htmlFor="settingsBusinessName">Business Name</Label>
                <Input
                  id="settingsBusinessName"
                  value={businessName}
                  onChange={(e) => setBusinessName(e.target.value)}
                  maxLength={120}
                  required
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="settingsBusinessType">Business Type</Label>
                <select
                  id="settingsBusinessType"
                  value={selectedType}
                  onChange={(e) => setSelectedType(e.target.value)}
                  className="flex h-10 w-full rounded-lg border border-neutral-300 bg-white px-3 py-2 text-sm text-neutral-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-600"
                >
                  {BUSINESS_TYPES.map((type) => (
                    <option key={type} value={type}>
                      {type}
                    </option>
                  ))}
                  <option value={CUSTOM_TYPE_VALUE}>Custom business type...</option>
                </select>
              </div>

              {selectedType === CUSTOM_TYPE_VALUE ? (
                <div className="space-y-2">
                  <Label htmlFor="settingsCustomType">Custom Business Type</Label>
                  <Input
                    id="settingsCustomType"
                    value={customType}
                    onChange={(e) => setCustomType(e.target.value)}
                    placeholder="e.g., Bakery & Pastry Shop"
                    maxLength={80}
                    required
                  />
                </div>
              ) : null}

              <div className="space-y-2">
                <Label htmlFor="settingsCurrency">Currency</Label>
                <select
                  id="settingsCurrency"
                  value={currency}
                  onChange={(e) => setCurrency(e.target.value)}
                  className="flex h-10 w-full rounded-lg border border-neutral-300 bg-white px-3 py-2 text-sm text-neutral-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-600"
                >
                  {SUPPORTED_CURRENCIES.map((item) => (
                    <option key={item.code} value={item.code}>
                      {item.label}
                    </option>
                  ))}
                  {!SUPPORTED_CURRENCIES.some((c) => c.code === currency) ? (
                    <option value={currency}>{currency}</option>
                  ) : null}
                </select>
                <p className="text-xs text-neutral-500">
                  Changing currency updates display labels without converting existing recorded amounts.
                </p>
              </div>

              <Button type="submit" disabled={savingBusiness}>
                {savingBusiness ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Saving...
                  </>
                ) : (
                  <>
                    <Save className="h-4 w-4" />
                    Save Business Settings
                  </>
                )}
              </Button>
            </form>
          </CardContent>
        </Card>

        {/* Editable Owner Account */}
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <User className="h-5 w-5 text-emerald-600" />
              <CardTitle>Owner Account</CardTitle>
            </div>
            <CardDescription>
              All businesses below are managed under your owner account.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={(e) => void handleSaveProfile(e)} className="space-y-4">
              {profileError ? <Alert variant="destructive">{profileError}</Alert> : null}
              {profileSuccess ? <Alert variant="success">{profileSuccess}</Alert> : null}

              <div className="space-y-2">
                <Label htmlFor="ownerFullName">Owner Full Name</Label>
                <Input
                  id="ownerFullName"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Kasun Perera"
                  maxLength={120}
                  required
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="ownerEmail">Email Address</Label>
                <Input id="ownerEmail" value={email} disabled />
              </div>

              <Button type="submit" variant="outline" disabled={savingProfile}>
                {savingProfile ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Updating...
                  </>
                ) : (
                  <>
                    <Save className="h-4 w-4" />
                    Save Owner Name
                  </>
                )}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>

      {/* Multi-Business Management */}
      <Card>
        <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <CardTitle>Your Businesses ({businesses.length})</CardTitle>
            <CardDescription>
              Switch between your businesses or add a new business under the same owner account.
            </CardDescription>
          </div>
          <Button
            type="button"
            variant={showNewForm ? "outline" : "default"}
            size="sm"
            onClick={() => {
              setShowNewForm((prev) => !prev);
              setCreateError(null);
            }}
          >
            <Plus className="h-4 w-4" />
            {showNewForm ? "Cancel" : "Add New Business"}
          </Button>
        </CardHeader>

        <CardContent className="space-y-4">
          {showNewForm ? (
            <form
              onSubmit={(e) => void handleCreateBusiness(e)}
              className="space-y-4 rounded-xl border border-emerald-200 bg-emerald-50/40 p-4"
            >
              <p className="text-sm font-semibold text-neutral-900">
                Create a new business
              </p>
              {createError ? <Alert variant="destructive">{createError}</Alert> : null}

              <div className="grid gap-4 sm:grid-cols-3">
                <div className="space-y-1.5">
                  <Label htmlFor="newBizName">Business Name</Label>
                  <Input
                    id="newBizName"
                    value={newBusinessName}
                    onChange={(e) => setNewBusinessName(e.target.value)}
                    placeholder="e.g., Lanka Bakery"
                    maxLength={120}
                    required
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="newBizType">Business Type</Label>
                  <select
                    id="newBizType"
                    value={newBusinessType}
                    onChange={(e) => setNewBusinessType(e.target.value)}
                    className="flex h-10 w-full rounded-lg border border-neutral-300 bg-white px-3 py-2 text-sm text-neutral-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-600"
                  >
                    {BUSINESS_TYPES.map((type) => (
                      <option key={type} value={type}>
                        {type}
                      </option>
                    ))}
                    <option value={CUSTOM_TYPE_VALUE}>Custom business type...</option>
                  </select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="newBizCurrency">Currency</Label>
                  <select
                    id="newBizCurrency"
                    value={newCurrency}
                    onChange={(e) => setNewCurrency(e.target.value)}
                    className="flex h-10 w-full rounded-lg border border-neutral-300 bg-white px-3 py-2 text-sm text-neutral-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-600"
                  >
                    {SUPPORTED_CURRENCIES.map((item) => (
                      <option key={item.code} value={item.code}>
                        {item.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              {newBusinessType === CUSTOM_TYPE_VALUE ? (
                <div className="space-y-1.5">
                  <Label htmlFor="newBizCustomType">Custom Business Type</Label>
                  <Input
                    id="newBizCustomType"
                    value={newCustomType}
                    onChange={(e) => setNewCustomType(e.target.value)}
                    placeholder="e.g., Spice Wholesale"
                    maxLength={80}
                    required
                  />
                </div>
              ) : null}

              <Button type="submit" disabled={creatingBusiness}>
                {creatingBusiness ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Creating...
                  </>
                ) : (
                  "Create & Switch to Business"
                )}
              </Button>
            </form>
          ) : null}

          <div className="divide-y divide-neutral-200 rounded-xl border border-neutral-200 bg-white">
            {businesses.map((biz) => {
              const isActive = biz.id === activeBusiness.id;
              return (
                <div
                  key={biz.id}
                  className="flex flex-wrap items-center justify-between gap-3 px-4 py-3"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-neutral-900 truncate">
                        {biz.business_name}
                      </span>
                      <Badge variant="neutral">{biz.currency}</Badge>
                      {isActive ? <Badge variant="default">Active</Badge> : null}
                    </div>
                    <p className="text-xs text-neutral-500">{biz.business_type}</p>
                  </div>

                  {isActive ? (
                    <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-700">
                      <Check className="h-4 w-4" />
                      Selected
                    </span>
                  ) : (
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => handleSwitchBusiness(biz.id)}
                    >
                      Switch
                    </Button>
                  )}
                </div>
              );
            })}
          </div>
        </CardContent>
      </Card>

      {/* Danger Zone — Delete Business */}
      <Card className="border-red-200">
        <CardHeader>
          <div className="flex items-center gap-2 text-red-700">
            <AlertTriangle className="h-5 w-5" />
            <CardTitle className="text-red-700">Danger Zone</CardTitle>
          </div>
          <CardDescription>
            Permanently delete the active business and all of its transactions and receipts.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {deleteError ? <Alert variant="destructive">{deleteError}</Alert> : null}

          {!canDeleteBusiness ? (
            <p className="text-sm text-neutral-600">
              You must keep at least one business on your account. Add another business before
              deleting <span className="font-medium">{activeBusiness.business_name}</span>.
            </p>
          ) : !showDeleteConfirm ? (
            <div className="flex flex-wrap items-center justify-between gap-4">
              <p className="text-sm text-neutral-600">
                Delete <span className="font-semibold text-neutral-900">{activeBusiness.business_name}</span>{" "}
                permanently. This action cannot be undone.
              </p>
              <Button
                type="button"
                variant="destructive"
                onClick={() => {
                  setShowDeleteConfirm(true);
                  setDeleteConfirmText("");
                  setDeleteError(null);
                }}
              >
                <Trash2 className="h-4 w-4" />
                Delete business
              </Button>
            </div>
          ) : (
            <div className="space-y-3 rounded-xl border border-red-200 bg-red-50/50 p-4">
              <p className="text-sm text-red-900">
                To confirm deletion of{" "}
                <span className="font-semibold">{activeBusiness.business_name}</span> and all its
                financial records, type its exact name below:
              </p>
              <Input
                aria-label="Confirm business name for deletion"
                placeholder={activeBusiness.business_name}
                value={deleteConfirmText}
                onChange={(e) => setDeleteConfirmText(e.target.value)}
              />
              <div className="flex flex-wrap items-center gap-2">
                <Button
                  type="button"
                  variant="destructive"
                  disabled={!deleteNameMatches || deletingBusiness}
                  onClick={() => void handleDeleteBusiness()}
                >
                  {deletingBusiness ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Deleting...
                    </>
                  ) : (
                    <>
                      <Trash2 className="h-4 w-4" />
                      Permanently delete business
                    </>
                  )}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  disabled={deletingBusiness}
                  onClick={() => {
                    setShowDeleteConfirm(false);
                    setDeleteConfirmText("");
                  }}
                >
                  Cancel
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
