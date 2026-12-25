import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource-variable/anek-devanagari/standard.css";
import "@fontsource-variable/inter/index.css";
import "./app.css";
import { App } from "./App";
import { meet } from "./lib/api";
import { MotionConfig } from "motion/react";
import { Safe } from "./ui/Safe";
import { Tour } from "./ui/Tour";
import "./ui/desk";
import { Loading } from "./ui/bits";

document.documentElement.dataset.theme = localStorage.getItem("milaan.theme") ?? "light";
// A slow server must not leave a white screen: after a moment the outline of a page stands there.
const root = createRoot(document.getElementById("root")!), wait = setTimeout(() => root.render(<Loading what="Milaan" rows={9} />), 400);
void meet().catch(() => null).finally(() => { clearTimeout(wait); root.render(<StrictMode><Safe><App /><MotionConfig reducedMotion="user"><Tour /></MotionConfig></Safe></StrictMode>); });
