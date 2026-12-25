import { useCallback, useEffect, useRef, useSyncExternalStore } from "react";
import { ApiError, MOCK, REPLAY, send } from "./api";
import { picture } from "../replay/picture";

interface Entry<T = unknown> { data?: T; error?: ApiError; busy: boolean; stale: boolean; run: number }
const cache = new Map<string, Entry>();
const watchers = new Set<() => void>();
const tell = () => watchers.forEach((f) => f());
const watch = (f: () => void) => { watchers.add(f); return () => { watchers.delete(f); }; };
const put = (key: string, e: Entry) => { cache.set(key, e); tell(); };

export interface Loaded<T> { data?: T; error?: ApiError; loading: boolean; reload: () => void }

/** Loads once per key, keeps the old data on screen while it refreshes. */
export function useLoad<T>(key: string | null, load: () => Promise<T>): Loaded<T> {
  const entry = useSyncExternalStore(watch, () => (key ? cache.get(key) : undefined)) as Entry<T> | undefined;
  const latest = useRef(load);
  latest.current = load;
  const start = useCallback(async () => {
    if (!key) return;
    const run = (cache.get(key)?.run ?? 0) + 1;
    put(key, { ...cache.get(key), busy: true, stale: false, run, error: undefined });
    try {
      const data = await latest.current();
      if (cache.get(key)?.run === run) put(key, { data, busy: false, stale: cache.get(key)!.stale, run });
    } catch (err) {
      const error = err instanceof ApiError ? err : new ApiError(String(err), "error", 0);
      if (cache.get(key)?.run === run) put(key, { data: cache.get(key)?.data, error, busy: false, stale: false, run });
    }
  }, [key]);
  useEffect(() => { if (key && (!entry || (entry.stale && !entry.busy))) void start(); }, [key, entry, start]);
  return { data: entry?.data, error: entry?.error, loading: !!key && !entry?.data && !entry?.error, reload: start };
}
export const peek = <T,>(key: string) => cache.get(key)?.data as T | undefined;
export function refresh(...prefixes: string[]) {
  for (const [k, v] of cache) if (prefixes.some((p) => k.startsWith(p))) cache.set(k, { ...v, stale: true });
  tell();
}
/** True when any call was refused because nobody is signed in. */
export const useRefused = () => useSyncExternalStore(watch, () => [...cache.values()].some((e) => e.error?.status === 401));
export const forget = () => { cache.clear(); tell(); };

/* Pictures need the X-Person header, so in real mode they are fetched and kept as blobs. */
const pictures = new Map<string, Promise<string>>();
const ready = new Map<string, string>();
export function usePicture(url: string | undefined): { src?: string; failed: boolean } {
  const key = url && !MOCK && !REPLAY ? `picture:${url}` : null;
  const got = useLoad(key, () => {
    if (!pictures.has(url!)) pictures.set(url!, send(url!.replace(/^\/api/, "")).then((r) => r.blob()).then((b) => { const s = URL.createObjectURL(b); ready.set(url!, s); return s; }).catch((e) => { pictures.delete(url!); throw e; }));
    return pictures.get(url!)!;
  });
  if (REPLAY) return { src: url && picture(url), failed: false };
  return MOCK ? { src: url, failed: false } : { src: got.data ?? (url ? ready.get(url) : undefined), failed: !!got.error };
}
