import { flushSync } from "react-dom";

type MitUebergang = Document & { startViewTransition?: (ablauf: () => void) => unknown };

/** Wechselt die Ansicht mit einem weichen Übergang, wo der Browser das kann. */
export function uebergang(aenderung: () => void): void {
  const dokument = document as MitUebergang;
  const ruhig = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  if (!dokument.startViewTransition || ruhig) return aenderung();
  dokument.startViewTransition(() => flushSync(aenderung));
}

/** Kurzes Antippen spürbar machen, wo das Gerät es kann. */
export function tippgefuehl(): void {
  try {
    navigator.vibrate?.(12);
  } catch {
    /* nicht jedes Gerät vibriert */
  }
}
