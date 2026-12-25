// From cult-ui.com (MIT). See src/kit/NOTICE.md. Two layers, an edge and a face, as in the original. Colours, sizes and the link form are Milaan's.
import type { AnchorHTMLAttributes, ButtonHTMLAttributes, ReactNode, Ref } from "react";
import { cn } from "../cn";

const EDGE = {
  primary: "bg-linear-to-b from-[#2f9770] to-[#07402d] shadow-[0_1px_2px_rgb(0_0_0/0.18)]",
  danger: "bg-linear-to-b from-[#e56a4d] to-[#8f220d] shadow-[0_1px_2px_rgb(0_0_0/0.18)]",
  secondary: "bg-line-2 shadow-[0_1px_1.5px_rgb(0_0_0/0.05)]",
  quiet: "bg-transparent",
};
const FACE = {
  primary: "bg-linear-to-b from-[#187254] to-[#0d5a40] text-white group-hover/b:from-[#1b7c5b] group-hover/b:to-[#0f6448] group-active/b:from-[#0d5a40] group-active/b:to-[#0d5a40]",
  danger: "bg-linear-to-b from-[#cb3d1e] to-[#ad2c12] text-white group-hover/b:from-[#d54726] group-hover/b:to-[#b93317] group-active/b:from-[#ad2c12] group-active/b:to-[#ad2c12]",
  secondary: "bg-raised text-ink group-hover/b:bg-[color-mix(in_srgb,var(--raised)_94%,var(--ink))] group-active/b:bg-[color-mix(in_srgb,var(--raised)_88%,var(--ink))]",
  quiet: "text-ink-2 group-hover/b:bg-hover group-hover/b:text-ink group-active/b:bg-press",
};
const SIZE = { sm: ["rounded-[8px]", "h-[26px] rounded-[7px] px-2.5 text-[13px] touch:h-[42px] touch:px-3.5"], md: ["rounded-[10px]", "h-[32px] rounded-[9px] px-3.5 text-[13.5px] touch:h-[42px]"], lg: ["rounded-[12px]", "h-[42px] rounded-[11px] px-5 text-[15px] touch:h-[46px] narrow:px-3.5"] } as const;
export type Look = { variant?: keyof typeof EDGE; size?: keyof typeof SIZE; children: ReactNode; className?: string; face?: string };
type Props = Look & ({ href: string; ref?: Ref<HTMLAnchorElement> } & Omit<AnchorHTMLAttributes<HTMLAnchorElement>, "children" | "className"> | { href?: undefined; ref?: Ref<HTMLButtonElement> } & Omit<ButtonHTMLAttributes<HTMLButtonElement>, "children" | "className">);

export function TextureButton({ variant = "secondary", size = "md", children, className, face, ...rest }: Props) {
  const [outer, inner] = SIZE[size], c = cn("group/b inline-flex shrink-0 p-px font-medium select-none transition-opacity disabled:opacity-50 aria-disabled:opacity-50", EDGE[variant], outer, className);
  const body = <span className={cn("inline-flex w-full items-center justify-center gap-1.5 whitespace-nowrap transition-colors duration-150", FACE[variant], inner, face)}>{children}</span>;
  return rest.href !== undefined ? <a className={c} {...(rest as AnchorHTMLAttributes<HTMLAnchorElement>)}>{body}</a> : <button type="button" className={c} {...(rest as ButtonHTMLAttributes<HTMLButtonElement>)}>{body}</button>;
}
