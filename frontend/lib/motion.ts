/**
 * Shared spring presets for the `motion` library.
 *
 * Springs, not fixed-duration tweens, for anything the user can touch: they
 * start from the current on-screen value, carry velocity, and can be grabbed
 * and reversed mid-flight. `bounce: 0` is critically damped (no overshoot) and
 * is the default; use `momentum` only after a flick or throw.
 */
export const spring = {
  /** Default for taps, toggles, and repositioning. */
  settle: { type: "spring", bounce: 0, duration: 0.4 },
  /** Sheets and drawers that are dragged. */
  sheet: { type: "spring", bounce: 0.15, duration: 0.35 },
  /** Only after a gesture that carried momentum (a flick, a throw). */
  momentum: { type: "spring", bounce: 0.2, duration: 0.4 },
} as const;

/** Apple's projection: where a flick will come to rest (px), given release velocity (px/s). */
export function project(velocity: number, decelerationRate = 0.998): number {
  return ((velocity / 1000) * decelerationRate) / (1 - decelerationRate);
}

/** Progressive resistance past an edge, so boundaries feel soft instead of frozen. */
export function rubberband(overshoot: number, dimension: number, constant = 0.55): number {
  return (
    (overshoot * dimension * constant) /
    (dimension + constant * Math.abs(overshoot))
  );
}
