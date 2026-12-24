"""The whole product with the real engine: starts the server beside running Patram and helper servers, uploads each demo file over HTTP, waits, and puts the bill next to the answer key.
usage (on the GPU machine): python tests/real_run.py papers_folder out.json [project ...]      needs MILAAN_PATRAM, MILAAN_HELPERS, MILAAN_WEIGHTS
Any other folder of papers: name=pack:folder (a real works file: school=construction:~/work/real/school)."""
import json, os, subprocess, sys, tempfile, time
from decimal import Decimal
from pathlib import Path
import httpx
ROOT = Path(__file__).parents[1]; PORT = int(os.environ.get("PORT", 8200)); B = f"http://127.0.0.1:{PORT}/api"
FILES = {"ward12": ("construction", ["measurement_book", "construction"]), "freight": ("freight", ["freight"]), "village": ("construction", ["village"])}


def main(papers: Path, out: Path, only: list[str]):
    for x in [x for x in only if "=" in x]: n, _, f = x.partition("="); pack, _, d = f.partition(":"); FILES[n] = (pack, [str(Path(d).expanduser())]); only[only.index(x)] = n
    data = tempfile.mkdtemp(prefix="milaan-real-"); env = {**os.environ, "MILAAN_ENGINE": "milaan.patram_engine:PatramEngine", "MILAAN_DATA_DIR": data}
    log = open(out.with_suffix(".server.log"), "w"); s = subprocess.Popen([sys.executable, "-m", "milaan.api", "demo", "--port", str(PORT)], cwd=ROOT, env=env, stdout=log, stderr=log); res = {}
    try:
        c = httpx.Client(base_url=B, headers={"X-Person": "clerk@demo"}, timeout=120)
        for _ in range(100):
            try: res["health"] = c.get("/health").json(); break
            except httpx.TransportError: time.sleep(.5)
        res["release"] = c.get("/release").json(); print(res["health"], res["release"]["id"], flush=True)
        for name, (pack, folders) in FILES.items():
            if only and name not in only: continue
            F = [f for d in folders for f in sorted((papers / d).iterdir()) if f.suffix.lower() in (".jpg", ".png", ".pdf")]; pid = c.post("/projects", json={"name": name, "pack": pack}).json()["id"]; t = time.time()
            r = c.post(f"/projects/{pid}/files", files=[("files", (f.name, f.read_bytes())) for f in F]); assert r.status_code == 202, r.text[:500]
            while (p := c.get(f"/projects/{pid}").json())["progress"]["stage"] != "done" and time.time() - t < 3000: time.sleep(1)
            took = time.time() - t; b = c.get(f"/projects/{pid}/bill").json(); q = c.get(f"/projects/{pid}/questions").json(); cost = c.get(f"/projects/{pid}/costs").json()
            res[name] = {"files": len(F), "pages": r.json()["pages"], "seconds": round(took, 1), "progress": p["progress"], "papers": [[x["kind"], x["title"], x["number"], len(x["page_ids"])] for x in p["papers"]], **{k: p[k] for k in ("claimed", "payable", "held", "waiting")}, "lines": [[x["item_no"], x["result"], x["claimed_amount"], x["payable_amount"], x["reason"]] for x in b["lines"]],
                         "holds": [[k["rule"], k["title"], k["rupees"]] for k in b["checks"] if k["result"] == "hold"], "questions": len(q), "first_questions": [[x["where"], x["rupees"], x["settles"]] for x in q[:5]], "costs": cost, "sealed": c.get(f"/projects/{pid}/record").json()["sealed"]}
            for path in ("export.xlsx", "note", "site-plan"): assert c.get(f"/projects/{pid}/{path}").status_code == 200, path
            print(name, json.dumps({k: v for k, v in res[name].items() if k not in ("papers", "first_questions")}, ensure_ascii=False, indent=1), flush=True); out.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    finally:
        s.terminate(); s.wait(20)


if __name__ == "__main__": main(Path(sys.argv[1]).expanduser(), Path(sys.argv[2]).expanduser(), sys.argv[3:])
