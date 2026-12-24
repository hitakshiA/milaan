import { createContext, createElement, useCallback, useContext, useState, type Context, type ReactNode } from "react";

/** The two small helpers the Animate UI primitives expect. */
export function getStrictContext<T>(name: string): readonly [(p: { value: T; children?: ReactNode }) => ReactNode, () => T] {
  const C = createContext<T | undefined>(undefined) as Context<T | undefined>;
  return [({ value, children }) => createElement(C.Provider, { value }, children), () => { const v = useContext(C); if (v === undefined) throw new Error(`${name} is missing`); return v; }];
}
export function useControlledState<T, A extends unknown[]>({ value, defaultValue, onChange }: { value?: T; defaultValue?: T; onChange?: (v: T, ...a: A) => void }) {
  const [inner, set] = useState(defaultValue as T);
  return [value !== undefined ? value : inner, useCallback((v: T, ...a: A) => { set(v); onChange?.(v, ...a); }, [onChange])] as const;
}
