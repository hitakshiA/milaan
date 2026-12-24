import Threads from "../kit/react-bits/threads";
import { cn } from "../kit/cn";

/** The red and green file tape every works office ties its papers with, drawn by React Bits' Threads. Loose on one side, one knot on the other. */
export const Tape = ({ className, still = false }: { className?: string; still?: boolean }) => (
  <div className={cn("relative overflow-hidden bg-[#0b3a2a]", className)} aria-hidden="true"><Threads className="absolute inset-0 h-full w-full" color="#7fd6b0" accentColor="#ff7a5c" amplitude={1.3} distance={0.35} lineCount={26} thickness={1.4} enableMouseInteraction={!still} paused={still || matchMedia("(prefers-reduced-motion: reduce)").matches} /></div>
);
