"use client";

import { useCallback, useEffect, useState } from "react";
import { Activity, RefreshCw } from "lucide-react";
import { checkBackendHealth } from "@/lib/api";
import type { HealthResponse } from "@/types/database";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

export function BackendHealthBadge() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  const verify = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await checkBackendHealth();
      setHealth(data);
    } catch (err) {
      setHealth(null);
      setError(
        err instanceof Error ? err.message : "Unable to reach FastAPI backend"
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;

    async function runInitialCheck() {
      try {
        const data = await checkBackendHealth();
        if (active) {
          setHealth(data);
          setError(null);
        }
      } catch (err) {
        if (active) {
          setHealth(null);
          setError(
            err instanceof Error ? err.message : "Unable to reach FastAPI backend"
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void runInitialCheck();
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-border bg-card px-4 py-3">
      <div className="flex items-center gap-2.5 text-sm">
        <Activity className="h-4 w-4 text-primary" />
        <span className="font-medium text-foreground">Backend API:</span>
        {loading ? (
          <Badge variant="neutral">Checking /health...</Badge>
        ) : health ? (
          <Badge variant="default">
            Connected ({health.status} · {health.environment})
          </Badge>
        ) : (
          <Badge variant="destructive">Offline</Badge>
        )}
        {error ? (
          <span className="text-xs text-destructive">{error}</span>
        ) : null}
      </div>
      <Button
        variant="outline"
        size="sm"
        onClick={() => void verify()}
        disabled={loading}
      >
        <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
        Check
      </Button>
    </div>
  );
}
