import { useSyncExternalStore } from "react";

export type Tab = "file" | "bill" | "questions" | "ask" | "site" | "send" | "record";
export interface Route { name: "home" | "quality" | "spot" | "welcome" | "project"; project?: string; tab: Tab; id?: string; sub?: string; page?: string }

export function parse(hash: string): Route {
  const p = hash.replace(/^#\/?/, "").split("/").filter(Boolean).map(decodeURIComponent);
  if (p[0] === "quality" || p[0] === "release") return { name: "quality", tab: "file" };
  if (p[0] === "welcome") return { name: "welcome", tab: "file" };
  if (p[0] === "spot") return { name: "spot", tab: "file" };
  if (p[0] !== "p" || !p[1]) return { name: "home", tab: "file" };
  const base: Route = { name: "project", project: p[1], tab: "file" };
  if (p[2] === "page") return { ...base, page: p[3] };
  const tab = (["file", "bill", "questions", "ask", "site", "send", "record"] as Tab[]).find((t) => t === p[2]) ?? "file";
  return { ...base, tab, id: p[3], sub: p[4] };
}
const listen = (f: () => void) => { addEventListener("hashchange", f); return () => removeEventListener("hashchange", f); };
export const useRoute = () => parse(useSyncExternalStore(listen, () => location.hash));
export const href = (...parts: string[]) => `#/${parts.map(encodeURIComponent).join("/")}`;
export const go = (...parts: string[]) => { location.hash = href(...parts); };
