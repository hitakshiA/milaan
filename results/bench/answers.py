"""How long an answer takes in a running Milaan, over the same address the screens use, one question at a time.
usage: answers.py ADDRESS LOGIN_FILE OUT.json BILL [BILL ...]      LOGIN_FILE: login on line 1, password on line 2. BILL: an id from the address bar, prj_..."""
from __future__ import annotations
import json, statistics as st, sys, time, urllib.request
from pathlib import Path

WORKED = ["What is the total of the bill?", "What is the total quantity in the measurement book?", "How many items are in the bill?", "Which item has the highest amount?", "Which items are billed above the measured quantity?", "बिल का कुल कितना है?", "बिलाची एकूण बेरीज किती?", "How many figures are still open?"]
FOUND = ["What rate was agreed for the steel name board?", "What is the rate for excavation?", "Who is the contractor?", "When was the work finished?", "What is the thickness of the concrete?", "What size are the name boards?", "Which grade of concrete was used?", "What is the penalty for delay?", "What is the work order number?", "Who won the cricket match?", "खुदाई की दर क्या है?", "खोदकामाचा दर किती आहे?", "பெயர் பலகையின் விலை என்ன?", "నేమ్ బోర్డు ధర ఎంత?", "ನಾಮಫಲಕದ ದರ ಎಷ್ಟು?", "নাম ফলকের দাম কত?"]


def main(address: str, login: str, out: str, *bills: str) -> None:
    def call(path: str, body: dict, key: str = "") -> dict:
        r = urllib.request.Request(address.rstrip("/") + "/api" + path, json.dumps(body).encode(), {"content-type": "application/json", **({"authorization": "Bearer " + key} if key else {})}); return json.load(urllib.request.urlopen(r, timeout=120))
    name, word = [x.strip() for x in Path(login).read_text().splitlines() if x.strip()][:2]; key = call("/sign-in", {"login": name, "password": word}); key = key.get("token") or key["key"]; R: dict[str, list] = {"first": [], "worked": [], "found": []}
    def ask(kind: str, bill: str, q: str) -> None:
        t = time.perf_counter(); call(f"/projects/{bill}/ask", {"question": q}, key); R[kind].append(round(time.perf_counter() - t, 3))
    for b in bills:
        ask("first", b, "What is this about?")                # the first question to a bill also puts its lines into the index
        for kind, Q in (("worked", WORKED), ("found", FOUND)):
            for q in Q: ask(kind, b, q); ask(kind, b, q + " ")      # twice, because the second one finds everything warm
    for v in R.values(): v.sort()
    S = {k: {"n": len(v), "median": round(st.median(v), 2), "p95": v[max(0, -(-95 * len(v) // 100) - 1)], "most": v[-1]} for k, v in R.items()}; Path(out).write_text(json.dumps({"bills": len(bills), "summary": S, "seconds": R}, indent=1)); print(json.dumps(S, indent=1))


if __name__ == "__main__": main(*sys.argv[1:])
