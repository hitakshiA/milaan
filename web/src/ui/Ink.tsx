import { cn } from "../kit/cn";
import { Lens } from "../kit/aceternity/lens";
import { usePicture } from "../lib/store";

/** The cut-out ink, as large as the screen allows. */
export function Ink({ url, alt, className }: { url: string; alt: string; className?: string }) {
  const { src, failed } = usePicture(url);
  return failed ? <p className="font-medium text-hold" role="alert">This picture could not be loaded.</p> : src ? <img className={className} src={src} alt={alt} draggable={false} /> : <span className={cn(className, "skeleton block")} />;
}
/** The row around it, with a glass that follows the pointer. */
export const Around = ({ url, where }: { url: string; where: string }) => (
  <figure className="w-full"><div className="overflow-hidden rounded-[10px] bg-white shadow-card"><Lens zoomFactor={2.1} lensSize={190}><Ink url={url} alt="The row around it on the page" className="context block max-h-[230px] min-h-12 w-full object-contain" /></Lens></div><figcaption className="mt-2.5 text-center text-[14px] text-ink-3">{where}</figcaption></figure>
);
