import { lazy, Suspense, useEffect, useLayoutEffect, useState } from "react";
import { MotionConfig } from "motion/react";
import { api, follow, getPerson, isNew, signedIn } from "./lib/api";
import { useRoute } from "./lib/router";
import { forget, refresh, useLoad, useRefused } from "./lib/store";
import { Empty, Failed, Loading, Notice, say } from "./ui/bits";
import { Command } from "./ui/Command";
import { Keys } from "./ui/Keys";
import { Shell, TABS, useTheme } from "./ui/Shell";
import { Ask } from "./views/Ask";
import { BillView } from "./views/BillView";
import { FileView } from "./views/FileView";
import { PageView } from "./views/PageView";
import { Projects } from "./views/Projects";
import { Proof } from "./views/Proof";
import { QualityView } from "./views/QualityView";
import { Questions } from "./views/Questions";
import { RecordView } from "./views/RecordView";
import { SendOut } from "./views/SendOut";
import { Safe } from "./ui/Safe";
import { Settings } from "./views/Settings";
import { OwnPassword, SignIn } from "./views/SignIn";
import { SiteView } from "./views/SiteView";
import { SpotView } from "./views/SpotView";

// Only the website has these pages. An installed copy is built without them.
const Welcome = __REPLAY__ ? lazy(() => import("./views/Welcome").then((m) => ({ default: m.Welcome }))) : null;
const LiveView = __REPLAY__ ? lazy(() => import("./views/LiveView").then((m) => ({ default: m.LiveView }))) : null;


export function App() {
  const route = useRoute(), [theme, flip] = useTheme(), [person, setWho] = useState(getPerson()), [find, setFind] = useState(false), [keys, setKeys] = useState(false), id = route.project, again = () => { setWho(getPerson()); forget(); };
  const project = useLoad(id ? `project:${id}` : null, () => api.project(id!)), questions = useLoad(id ? `questions:${id}` : null, () => api.questions(id!));
  useEffect(() => (id ? follow(id, () => refresh(`project:${id}`, `bill:${id}`, `questions:${id}`, `record:${id}`, `note:${id}`, `pages:${id}`, "line:", "rows:", `site:${id}`, `costs:${id}`, "projects"), say) : undefined), [id]);
  const p = project.data, waiting = questions.data?.length, refused = useRefused();
  const where = route.name === "home" ? "All bills" : route.name === "quality" ? "How accurate it is" : route.name === "spot" ? "Double-check it" : route.name === "settings" ? "Settings" : route.name === "live" ? "Live demo" : route.name === "welcome" ? "One lost dot. Ten times the bill." : route.name === "research" ? "How we know it works" : `${TABS.find(([t]) => t === route.tab)![1]}, ${p?.name ?? ""}`;
  useEffect(() => { document.title = `${where} | Milaan`; }, [where]);
  const read = route.name === "welcome" || route.name === "research"; useEffect(() => { document.documentElement.classList.toggle("locked", !read); }, [read]);
  const live = route.name === "live", [met, setMet] = useState(live); useEffect(() => { if (live) setMet(true); }, [live]);
  const spot = [route.name, id, route.tab, route.id, route.page].join();
  // Before the result looks for the line somebody comes back from. Any other screen in between forgets that line.
  useLayoutEffect(() => { document.getElementById("main")?.scrollTo(0, 0); if (route.tab !== "bill") sessionStorage.removeItem("milaan.line"); }, [spot]);

  // On the screen of questions "?" already means "I can't read it".
  useEffect(() => { const press = (e: KeyboardEvent) => { if (e.key !== "?" || route.tab === "questions" || e.metaKey || e.ctrlKey || e.altKey || /^(INPUT|TEXTAREA|SELECT)$/.test((e.target as HTMLElement).tagName) || document.querySelector("[role=dialog]")) return; e.preventDefault(); setKeys(true); }; addEventListener("keydown", press); return () => removeEventListener("keydown", press); }, [route.tab]);

  if (Welcome && read) return <MotionConfig reducedMotion="user"><Suspense fallback={null}><Welcome theme={theme} to={route.name === "research" ? "research" : undefined} /></Suspense></MotionConfig>;
  if (refused || isNew()) return <MotionConfig reducedMotion="user"><SignIn onDone={again} /></MotionConfig>;
  if (person.must_change && signedIn()) return <MotionConfig reducedMotion="user"><OwnPassword onDone={again} /></MotionConfig>;
  const view = () => {
    if (route.name === "home") return <Projects person={person} />;
    if (route.name === "quality") return <QualityView />;
    if (route.name === "spot") return <SpotView />;
    if (route.name === "settings") return <Settings part={route.id} person={person} />;
    if (project.error && !p) return <Failed load={project} what="This bill" />;
    if (!p) return <Loading what="bill" />;
    if (route.page) return <PageView project={p} pageId={route.page} how={route.sub === "how"} key={route.page + (route.sub ?? "")} />;
    switch (route.tab) {
      case "file": return <FileView project={p} questions={waiting} key={id} />;
      case "bill": return route.id ? <Proof project={p} lineId={route.id} checkId={route.sub} person={person} onPerson={again} key={route.id + (route.sub ?? "")} /> : <BillView project={p} questions={waiting} />;
      case "questions": return <Questions project={p} person={person.login} load={questions} />;
      case "ask": return <Ask project={p} first={route.id} />;
      case "site": return <SiteView project={p} />;
      case "send": return <SendOut project={p} />;
      case "record": return <RecordView project={p} />;
      default: return <Empty title="This page does not exist" />;
    }
  };
  return (
    <MotionConfig reducedMotion="user">
      <Shell route={route} project={p} waiting={waiting} person={person} onPerson={again} theme={theme} flip={flip} find={() => setFind(true)}>{LiveView && (live || met) && <Suspense fallback={null}><LiveView on={live} /></Suspense>}{!live && <Safe key={spot}>{view()}</Safe>}</Shell>
      <Command open={find} setOpen={setFind} project={p} />
      <Keys open={keys} close={() => setKeys(false)} />
      <Notice />
    </MotionConfig>
  );
}
