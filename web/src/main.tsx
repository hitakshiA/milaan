import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource-variable/anek-devanagari/standard.css";
import "@fontsource-variable/inter/index.css";
import "./app.css";
import { App } from "./App";
import { meet } from "./lib/api";

void meet().catch(() => null).finally(() => createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>));
