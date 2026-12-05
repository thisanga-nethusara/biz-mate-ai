"use client";

import * as React from "react";
import { Moon, Sun } from "lucide-react";
import { Button } from "@/components/ui/button";

export type ThemeMode = "light" | "dark";

const THEME_STORAGE_KEY = "bizmate_theme";
const THEME_EVENT = "bizmate-theme-change";

function subscribeTheme(callback: () => void): () => void {
  if (typeof window === "undefined") {
    return () => undefined;
  }
  window.addEventListener(THEME_EVENT, callback);
  window.addEventListener("storage", callback);
  return () => {
    window.removeEventListener(THEME_EVENT, callback);
    window.removeEventListener("storage", callback);
  };
}

function getClientTheme(): ThemeMode {
  if (typeof document === "undefined") {
    return "light";
  }
  return document.documentElement.classList.contains("dark") ? "dark" : "light";
}

function getServerTheme(): ThemeMode {
  return "light";
}

export function applyTheme(mode: ThemeMode): void {
  if (typeof document === "undefined") {
    return;
  }
  document.documentElement.classList.toggle("dark", mode === "dark");
  try {
    window.localStorage.setItem(THEME_STORAGE_KEY, mode);
  } catch {
    // Ignore storage quota / privacy mode restrictions.
  }
  window.dispatchEvent(new Event(THEME_EVENT));
}

export function ThemeToggle({ compact = false }: { compact?: boolean }) {
  const theme = React.useSyncExternalStore(
    subscribeTheme,
    getClientTheme,
    getServerTheme
  );

  function handleToggle() {
    applyTheme(theme === "dark" ? "light" : "dark");
  }

  return (
    <Button
      type="button"
      variant="ghost"
      size={compact ? "icon" : "sm"}
      aria-label={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
      onClick={handleToggle}
      className={compact ? "" : "w-full justify-start"}
    >
      {theme === "dark" ? (
        <>
          <Sun className="h-4 w-4 text-amber-400" />
          {compact ? null : <span>Light theme</span>}
        </>
      ) : (
        <>
          <Moon className="h-4 w-4 text-neutral-600" />
          {compact ? null : <span>Dark theme</span>}
        </>
      )}
    </Button>
  );
}
