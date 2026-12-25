export const FOLDER = `${import.meta.env.BASE_URL}replay/`;
/** A picture of the recording: the page small, whole, or as it was scanned. */
export function picture(url: string): string {
  const [path, query = ""] = url.split("?"), page = path!.split("/")[3]!.split(".")[0]!, w = Number(/w=(\d+)/.exec(query)?.[1] ?? 9999);
  return `${FOLDER}${page.slice(page.indexOf("-") + 1)}${/original/.test(query) ? ".o" : w <= 480 ? ".s" : ""}.webp`;
}
