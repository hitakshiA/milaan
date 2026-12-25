import { useSyncExternalStore } from "react";
import { REPLAY } from "../lib/api";

/** Milaan in a window of its own, with its icon on the desktop. Chrome and Edge offer this themselves; the offer is kept until somebody asks for it in the settings. */
interface Offer extends Event { prompt: () => Promise<void>; userChoice: Promise<{ outcome: "accepted" | "dismissed" }> }
let offer: Offer | null = null;
const ears = new Set<() => void>(), tell = () => ears.forEach((f) => f());
if (!REPLAY) {
  addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); offer = e as Offer; tell(); });
  addEventListener("appinstalled", () => { offer = null; tell(); });
}
const own = () => matchMedia("(display-mode: standalone)").matches;
/** "own": this is that window. "ready": one click makes it. "menu": only the menu of the browser can. */
export const useDesk = () => useSyncExternalStore((f) => { ears.add(f); return () => { ears.delete(f); }; }, () => (own() ? "own" : offer ? "ready" : "menu"));
export async function toDesk(): Promise<boolean> { if (!offer) return false; const o = offer; await o.prompt(); const { outcome } = await o.userChoice; if (outcome === "accepted") { offer = null; tell(); } return outcome === "accepted"; }
