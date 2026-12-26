import { useEffect, useState, type RefObject } from "react";
import { motion, type HTMLMotionProps } from "motion/react";
import made from "../../assets/story/tiny.json";
import { picture } from "./story";

const files = import.meta.glob<string>("../../assets/story/small/*.avif", { eager: true, query: "?url", import: "default" });
type Made = Record<string, { w: number; h: number; at: number[]; tiny: string }>;
const light = (name: string, w: number) => files[`../../assets/story/small/${name}-${w}.avif`]!;
/** The light copy of a picture for a place that is `wide` pixels of the screen. */
export const lightest = (name: string, wide: number) => { const at = (made as Made)[name]!.at; return light(name, at.find((w) => w >= wide) ?? at.at(-1)!); };

interface Pic extends Omit<HTMLMotionProps<"img">, "src" | "width" | "height" | "sizes" | "ref"> { name: string; alt: string; sizes: string; first?: boolean; hold?: "top" | "center" }
/** A picture of this page. scripts/site-assets.py makes it in light copies, and 48 pixels of it that come with the page: they fill its place until it is there, so no place is ever empty. `first` belongs to the first screen. */
export function Pic({ name, alt, sizes, first = false, hold = "center", style, ...rest }: Pic) {
  const { w, h, at, tiny } = (made as Made)[name]!;
  return <picture className="contents"><source type="image/avif" srcSet={at.map((k) => `${light(name, k)} ${k}w`).join(", ")} sizes={sizes} />
    <motion.img src={picture(`${name}.webp`)} width={w} height={h} alt={alt} decoding="async" {...(first ? { fetchPriority: "high" as const } : { loading: "lazy" as const })} {...rest} style={{ ...(tiny && { backgroundImage: `url(${tiny})`, backgroundSize: "cover", backgroundPosition: hold }), ...style }} /></picture>;
}

/** Left alone, the browser asks for a picture when it comes into view, and for one that waits behind another only when it is pushed forward. So once the first screen stands, the rest of the page is fetched ahead of the reader, three pictures at a time, the nearest first. Says when the first screen stands. */
export function useAhead(at: RefObject<HTMLElement | null>): boolean {
  const [stands, setStands] = useState(false);
  useEffect(() => {
    const page = at.current; if (!page) return; let on = true;
    const far = (i: HTMLImageElement) => { const r = i.getBoundingClientRect(); return r.bottom < 0 ? innerHeight - r.bottom * 2 : Math.max(0, r.top); };
    const next = () => { if (!on) return; let best: HTMLImageElement | null = null, least = Infinity; for (const i of page.querySelectorAll<HTMLImageElement>('img[loading="lazy"]')) { const d = far(i); if (d < least) { least = d; best = i; } } if (!best) return; best.loading = "eager"; void best.decode().catch(() => null).then(next); };
    const thrifty = (navigator as Navigator & { connection?: { saveData?: boolean } }).connection?.saveData;
    void Promise.all([...page.querySelectorAll<HTMLImageElement>('img[fetchpriority="high"]')].map((i) => i.decode().catch(() => null))).then(() => { if (!on) return; setStands(true); if (!thrifty) for (let k = 0; k < 3; k++) next(); });
    return () => { on = false; };
  }, [at]);
  return stands;
}
