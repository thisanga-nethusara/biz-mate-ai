"use client";

import { MotionConfig } from "motion/react";

/**
 * Honours the visitor's reduced-motion setting for every `motion` component:
 * transform and layout animations are dropped, opacity and colour changes stay.
 */
export function MotionProvider({ children }: { children: React.ReactNode }) {
  return <MotionConfig reducedMotion="user">{children}</MotionConfig>;
}
