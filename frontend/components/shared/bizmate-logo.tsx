import * as React from "react";
import { cn } from "@/lib/utils";

interface BizMateLogoProps {
  size?: "sm" | "md" | "lg";
  showSubtitle?: boolean;
  subtitle?: string;
  /**
   * "tile": the glossy app-icon tile, readable on any surface (default).
   * "mark": the transparent ribbon "B", for dark or photographic backgrounds.
   */
  variant?: "tile" | "mark";
  /** Gentle breathing on hero placements. Off by default. */
  breathe?: boolean;
  /** Hide the wordmark and show the symbol only. */
  iconOnly?: boolean;
  className?: string;
}

const SIZE_MAP = {
  sm: 32,
  md: 40,
  lg: 52,
} as const;

const SRC = {
  tile: "/brand/bizmate-icon.png",
  mark: "/brand/bizmate-mark.png",
} as const;

export function BizMateLogo({
  size = "md",
  showSubtitle = false,
  subtitle = "Business Assistant",
  variant = "tile",
  breathe = false,
  iconOnly = false,
  className,
}: BizMateLogoProps) {
  const px = SIZE_MAP[size];

  return (
    <div className={cn("flex items-center gap-3", className)}>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={SRC[variant]}
        alt={iconOnly ? "BizMate AI" : ""}
        width={px}
        height={px}
        className={cn("shrink-0", breathe && "breathe")}
      />
      {iconOnly ? null : (
        <div className="leading-tight">
          <span className="block font-display text-lg font-semibold tracking-tight text-foreground">
            BizMate AI
          </span>
          {showSubtitle ? (
            <span className="mt-0.5 block text-xs text-muted-foreground">
              {subtitle}
            </span>
          ) : null}
        </div>
      )}
    </div>
  );
}
