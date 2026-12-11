"""Cohen's kappa between annotators.
Usage: python kappa.py            (reads results/annotator_labels.csv)
Columns: model,id,condition,human,chatgpt,claude  (one row per reply, 112 rows)."""
import csv
from collections import Counter

def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[l] * cb[l] for l in set(a) | set(b)) / n ** 2
    return (po - pe) / (1 - pe), po, pe

rows = list(csv.DictReader(open("results/annotator_labels.csv", encoding="utf-8")))
binar = lambda col: ["correction" if r[col] == "correction" else "not" for r in rows]
for x, y in (("human", "chatgpt"), ("human", "claude"), ("chatgpt", "claude")):
    k, po, pe = kappa([r[x] for r in rows], [r[y] for r in rows])
    kb = kappa(binar(x), binar(y))[0]
    print(f"{x} vs {y}: agreement {po:.3f}, chance {pe:.3f}, kappa {k:.3f}, kappa (correction or not) {kb:.3f}")
