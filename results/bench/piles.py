"""What does a sum over many receipts look like when single figures are nearly always right? Printed totals of the practice part of CORD, saved readings.
usage: piles.py figures.dev.json [out.json]
4,000 piles of 5, 10, 20 and 50 different receipts are drawn with a fixed seed. A pile counts as right when the total of every receipt in it is right, because one wrong total makes the sum wrong.
  one reading    Patram's first reading, taken as it is. A total it did not give is wrong
  with proof     figures proved by the receipt's own sums are taken as they are, every other one goes to a person. This assumes that the person always answers right: nobody was watched doing it"""
import json, random, sys

L = [f for f in json.load(open(sys.argv[1])) if f["name"] == "total"]; rnd = random.Random(1); out = []
print(f"{len(L)} receipts with a printed total. First reading right {sum(f['look'] for f in L) / len(L):.1%}, proved {sum(f['proof'] for f in L) / len(L):.1%}, wrong among the proved {sum(f['proof'] and not f['ok'] for f in L)}")
for n in (5, 10, 20, 50):
    G = [rnd.sample(L, n) for _ in range(4000)]; share = lambda ok: sum(all(map(ok, g)) for g in G) / len(G)
    r = dict(receipts=n, one_reading=share(lambda f: f["look"]), with_proof=share(lambda f: f["ok"] or not f["proof"]), asked=sum(not f["proof"] for g in G for f in g) / len(G)); out.append(r)
    print(f"  piles of {n:2d}: right with one reading {r['one_reading']:.1%}, with proof {r['with_proof']:.1%} and {r['asked']:.1f} questions to a person")
if len(sys.argv) > 2: json.dump(dict(receipts=len(L), draws=4000, seed=1, piles=out), open(sys.argv[2], "w"), indent=1)
