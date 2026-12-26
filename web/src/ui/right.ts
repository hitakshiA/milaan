/** What a person puts right on a page. The bill is checked again after each of these, so every screen of it is asked anew. */
import { api } from "../lib/api";
import { refresh } from "../lib/store";
import { say } from "./bits";

type Body = Parameters<typeof api.fixPage>[1];
export async function setRight(project: string, page: string, body: Body, done: string): Promise<void> {
  await api.fixPage(page, body); say(done);
  refresh(`project:${project}`, `pages:${project}`, `bill:${project}`, `questions:${project}`, `unreadable:${project}`, `record:${project}`, `note:${project}`, `site:${project}`, "rows:", "line:", "reading:", "projects");
}
/** The same for a menu, which closes at once: what went wrong is said at the foot of the screen. */
export const setRightNow = (...a: Parameters<typeof setRight>) => void setRight(...a).catch((e: Error) => say(e.message));
