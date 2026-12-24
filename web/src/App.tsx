import { useEffect, useState } from "react";
import { MotionConfig } from "motion/react";
import { api, follow, getPerson } from "./lib/api";
import { useRoute } from "./lib/router";
import { forget, refresh, useLoad, useRefused } from "./lib/store";
import { Empty, Failed, Loading, Notice, say } from "./ui/bits";
import { Command } from "./ui/Command";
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
import { SignIn } from "./views/SignIn";
import { SiteView } from "./views/SiteView";
import { SpotView } from "./views/SpotView";
import { Welcome } from "./views/Welcome";

export function App() {
  const route = useRoute(), [theme, flip] = useTheme(), [person, setWho] = useState(getPerson()), [find, setFind] = useState(false), id = route.project;
  const project = useLoad(id ? `project:${id}` : null, () => api.project(id!)), questions = useLoad(id ? `questions:${id}` : null, () => api.questions(id!));
  useEffect(() => (id ? follow(id, () => refresh(`project:${id}`, `bill:${id}`, `questions:${id}`, `record:${id}`, `note:${id}`, `pages:${id}`, "line:", "rows:", `site:${id}`, `costs:${id}`, "projects"), say) : undefined), [id]);
  const p = project.data, waiting = questions.data?.length, refused = useRefused();
  const where = route.name === "home" ? "Files" : route.name === "quality" ? "Quality" : route.name === "spot" ? "Spot check" : route.name === "welcome" ? "Every rupee traced to the ink" : `${TABS.find(([t]) => t === route.tab)![1]}, ${p?.name ?? ""}`;
  useEffect(() => { document.title = `${where} | Milaan`; }, [where]);
  const spot = [route.name, id, route.tab, route.id, route.page].join();
  useEffect(() => { document.getElementById("main")?.scrollTo(0, 0); }, [spot]);

  if (route.name === "welcome") return <MotionConfig reducedMotion="user"><Welcome theme={theme} flip={flip} /></MotionConfig>;
  if (refused) return <MotionConfig reducedMotion="user"><SignIn onDone={() => { setWho(getPerson()); forget(); }} /></MotionConfig>;
  const view = () => {
    if (route.name === "home") return <Projects person={person} />;
    if (route.name === "quality") return <QualityView />;
    if (route.name === "spot") return <SpotView />;
    if (project.error && !p) return <Failed load={project} what="This file" />;
    if (!p) return <Loading what="file" />;
    if (route.page) return <PageView project={p} pageId={route.page} key={route.page} />;
    switch (route.tab) {
      case "file": return <FileView project={p} questions={waiting} key={id} />;
      case "bill": return route.id ? <Proof project={p} lineId={route.id} checkId={route.sub} person={person} key={route.id + (route.sub ?? "")} /> : <BillView project={p} />;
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
      <Shell route={route} project={p} waiting={waiting} person={person} onPerson={() => { setWho(getPerson()); forget(); }} theme={theme} flip={flip} find={() => setFind(true)}>{view()}</Shell>
      <Command open={find} setOpen={setFind} project={p} />
      <Notice />
    </MotionConfig>
  );
}
