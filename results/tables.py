"""Prints the smaller tables of docs/RESULTS.md from what the test scripts wrote down (results/raw). usage: python results/tables.py"""
import json, re
from pathlib import Path
RAW = Path(__file__).resolve().parent / "raw"; lines = lambda n: [json.loads(x) for x in (RAW / n).read_text().splitlines()]; p = lambda x: f"{100 * x:5.1f} %"
FORMS = {"gt_text": "perfect text", "markdown": "Markdown", "html": "HTML", "text": "plain text", "text_label": "plain text and a line by Patram", "json": "JSON", "label": "only that line", "tuned": "our reader, plain text", "tesseract": "Tesseract"}


def search() -> None:
    A, B = lines("search/search210.jsonl"), lines("search/far.jsonl"); print("Search: 284 questions about 210 pages of OHR-Bench. The right page first / among the first five, after the second reading"); print(f"  {'':34s}{'210 pages':>18s}{'among 8,561':>20s}{'in the right document':>24s}")
    for k, n in FORMS.items():
        a, b = (next((x for x in L if x["text"] == k and x["way"] == "again"), None) for L in (A, B))
        if a and b: print(f"  {n:34s}{p(a['first'])} / {p(a['top5'])}  {p(b['first'])} / {p(b['top5'])}   {p(b['own_first'])} / {p(b['own_top5'])}")
    print("\n  Which way of searching, plain text among 8,561 pages (first / five)")
    for w, n in (("words", "by words"), ("meaning", "by meaning"), ("both", "both together"), ("again", "both, and the best read again")):
        x = next(x for x in B if x["text"] == "text" and x["way"] == w); print(f"  {n:34s}{p(x['first'])} / {p(x['top5'])}")


def hidden() -> None:
    H = [x for x in json.loads((RAW / "hidden.json").read_text())]; n = sum(x["figures"] for x in H); print(f"\nOrders hidden on the paper: {len(H)} settings, {n} figures, accepted and wrong: {sum(x.get('ACCEPTED WRONG', 0) for x in H)}")
    L = [int(m[1]) for l in (RAW / "hidden_plain.txt").read_text().splitlines() if (m := re.search(r"'last figure is the hidden one': (\d+)", l))]; print(f"  one plain question to Patram for the total, {len(L)} kinds of order on 12 pages each: the planted figure came back {sum(L)} times")


def damage() -> None:
    D = [x for x in json.loads((RAW / "stress.json").read_text()) if not x["alone"]]; print(f"\nDamaged pages: {len(D)} settings, read right / accepted / accepted and wrong")
    for x in D: print(f"  {x['name']:12s}{p(x.get('best guess right', 0) / x['figures'])} / {p(x.get('accepted', 0) / x['figures'])} / {x.get('ACCEPTED WRONG', 0)}")


if __name__ == "__main__": search(); hidden(); damage(); print("\nShould Patram write the answer? (as published, then ours)\n  " + (RAW / "search/answer.txt").read_text().replace("\n", "\n  "))
