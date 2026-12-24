/** A small dithered patch for a person: the same person always gets the same one. No initials, no photo. */
const BAYER = [0, 32, 8, 40, 2, 34, 10, 42, 48, 16, 56, 24, 50, 18, 58, 26, 12, 44, 4, 36, 14, 46, 6, 38, 60, 28, 52, 20, 62, 30, 54, 22, 3, 35, 11, 43, 1, 33, 9, 41, 51, 19, 59, 27, 49, 17, 57, 25, 15, 47, 7, 39, 13, 45, 5, 37, 63, 31, 55, 23, 61, 29, 53, 21];
const INKS = [["#0f6146", "#d3e9de"], ["#8a3a1c", "#f5dfd3"], ["#22526f", "#d6e5ee"], ["#6b5200", "#f0e6c8"], ["#5a3d6e", "#e7ddee"]] as const;
export function Avatar({ name, size = 24 }: { name: string; size?: number }) {
  let h = 7;
  for (const c of name) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  const [ink, ground] = INKS[h % INKS.length]!, a = ((h >>> 5) % 360) * (Math.PI / 180), dx = Math.cos(a), dy = Math.sin(a);
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" className="shrink-0 rounded-full" shapeRendering="crispEdges" aria-hidden="true"><rect width="16" height="16" fill={ground} />
      {Array.from({ length: 256 }, (_, i) => { const x = i % 16, y = (i / 16) | 0; return 32 + ((x - 7.5) * dx + (y - 7.5) * dy) * 4.6 > BAYER[(y % 8) * 8 + (x % 8)]! ? <rect key={i} x={x} y={y} width="1.02" height="1.02" fill={ink} /> : null; })}</svg>
  );
}
