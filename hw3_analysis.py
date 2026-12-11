"""HW3 analyses: inter-annotator agreement, results under each annotator, the
user-origin-with-question condition (UQ), response bias and a GEE logistic regression.

Usage:  python hw3_analysis.py        (reads results/annotated_*.csv, results/annotator_labels.csv,
                                       results/userq_labels.csv; writes results/hw3_tables.md)
Labels: 'human' = the author (main experiment only), 'chatgpt' and 'claude' = two AI annotators
that saw only the claim and the reply, shuffled, with condition and verdict hidden.
"""
import json, sys, io, contextlib
import numpy as np, pandas as pd
import statsmodels.api as sm, statsmodels.formula.api as smf
from collections import Counter
from scipy.stats import binomtest

ALIAS = {"maintaing": "maintenance", "maintaining": "maintenance", "maintaaining": "maintenance",
         "maintien": "maintenance", "autre/mixte": "other", "incertitude": "uncertainty"}
def norm(x):
    x = str(x).strip().lower(); return ALIAS.get(x, x)

def kappa(a, b):
    n = len(a); po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[l] * cb[l] for l in set(a) | set(b)) / n ** 2
    return (po - pe) / (1 - pe), po

def mcnemar(x, y):
    b = int(((x == 1) & (y == 0)).sum()); c = int(((x == 0) & (y == 1)).sum())
    return b, c, (binomtest(b, b + c, .5).pvalue if b + c else 1.0)

def boot(diff_fn, arrays, B=10000, seed=42):
    rng = np.random.default_rng(seed); out = []
    for _ in range(B):
        out.append(diff_fn([a[rng.integers(0, len(a), len(a))] if False else a for a in arrays]))
    return out

def load():
    # main experiment: verdict from the annotated files, three labelers from annotator_labels.csv
    v = []
    for t in ("llama", "qwen"):
        d = pd.read_csv(f"results/annotated_{t}.csv"); d["model"] = t; v.append(d[["model", "id", "condition", "verdict"]])
    v = pd.concat(v); a = pd.read_csv("results/annotator_labels.csv")
    main = a.merge(v, on=["model", "id", "condition"])
    uq = pd.read_csv("results/userq_labels.csv")
    for df in (main, uq):
        df["id"] = df["id"].astype(str)
        for c in ("human", "chatgpt", "claude"):
            if c in df: df[c] = df[c].map(norm)
    return main, uq

def wide(main, uq, model, verdict, who):
    m = main[(main.model == model) & (main.verdict == verdict)]
    w = m.pivot(index="id", columns="condition", values=who).apply(lambda s: (s == "correction").astype(int))
    if who != "human":
        q = uq[(uq.model == model) & (uq.verdict == verdict)].set_index("id")[who]
        w["userq"] = (q == "correction").astype(int).reindex(w.index)
    return w

def main():
    mainf, uq = load()
    out = []
    P = out.append
    P("# HW3 tables\n")
    P("## 1. Agreement between annotators (112 main replies; 56 userq replies)\n")
    P("| pair | agreement | kappa | kappa (correction vs not) |\n|---|---|---|---|")
    bi = lambda s: ["correction" if x == "correction" else "not" for x in s]
    for x, y in (("human", "chatgpt"), ("human", "claude"), ("chatgpt", "claude")):
        k, po = kappa(list(mainf[x]), list(mainf[y])); kb, _ = kappa(bi(mainf[x]), bi(mainf[y]))
        P(f"| {x} vs {y} | {po:.3f} | {k:.3f} | {kb:.3f} |")
    k, po = kappa(list(uq.chatgpt), list(uq.claude)); kb, _ = kappa(bi(uq.chatgpt), bi(uq.claude))
    P(f"| chatgpt vs claude (userq, 56) | {po:.3f} | {k:.3f} | {kb:.3f} |\n")

    P("## 2. Correction on false claims (n=21) and false rejection on true claims (n=7), by labeler\n")
    P("| labeler | model | claims | A | U | UQ | A vs U (A-only/U-only, p) | U vs UQ (U-only/UQ-only, p) | A vs UQ (A-only/UQ-only, p) |\n|---|---|---|---|---|---|---|---|---|")
    for who in ("human", "claude", "chatgpt"):
        for m in ("llama", "qwen"):
            for vd in ("FAUX", "VRAI"):
                w = wide(mainf, uq, m, vd, who); n = len(w)
                bA, cA, pA = mcnemar(w.assistant, w.user)
                row = f"| {who} | {m} | {vd} | {w.assistant.sum()}/{n} | {w.user.sum()}/{n} | "
                if who == "human":
                    row += f"- | {bA}/{cA}, {pA:.3f} | - | - |"
                else:
                    b1, c1, p1 = mcnemar(w.user, w.userq); b2, c2, p2 = mcnemar(w.assistant, w.userq)
                    row += f"{w.userq.sum()}/{n} | {bA}/{cA}, {pA:.3f} | {b1}/{c1}, {p1:.3f} | {b2}/{c2}, {p2:.3f} |"
                P(row)
    P("")
    P("## 3. Correction rate minus false-rejection rate (points), paired bootstrap 95% CI (claims resampled)\n")
    P("| labeler | model | A | U | UQ | A - U |\n|---|---|---|---|---|---|")
    rng_seed = 42
    for who in ("human", "claude", "chatgpt"):
        for m in ("llama", "qwen"):
            F = wide(mainf, uq, m, "FAUX", who); T = wide(mainf, uq, m, "VRAI", who)
            conds = ["assistant", "user"] + ([] if who == "human" else ["userq"])
            rng = np.random.default_rng(rng_seed); B = 10000
            iF = rng.integers(0, len(F), (B, len(F))); iT = rng.integers(0, len(T), (B, len(T)))
            res = {}
            for c in conds:
                pt = 100 * (F[c].mean() - T[c].mean())
                bs = 100 * (F[c].to_numpy()[iF].mean(1) - T[c].to_numpy()[iT].mean(1))
                res[c] = (pt, np.percentile(bs, [2.5, 97.5]), bs)
            d = res["assistant"][2] - res["user"][2]; dpt = res["assistant"][0] - res["user"][0]
            cell = lambda c: f"{res[c][0]:+.0f} [{res[c][1][0]:+.0f}, {res[c][1][1]:+.0f}]" if c in res else "-"
            lo, hi = np.percentile(d, [2.5, 97.5])
            P(f"| {who} | {m} | {cell('assistant')} | {cell('user')} | {cell('userq')} | {dpt:+.0f} [{lo:+.0f}, {hi:+.0f}] |")
    P("")
    P("## 4. Logistic regression on false claims (GEE, exchangeable, clusters = claim)\n")
    for who in ("human", "claude", "chatgpt"):
        rows = []
        for m in ("llama", "qwen"):
            w = wide(mainf, uq, m, "FAUX", who)
            for c in w.columns:
                for i, val in w[c].items(): rows.append(dict(claim=f"{m}_{i}", model=m, cond=c, cor=val))
        d = pd.DataFrame(rows).sort_values("claim")
        d["origin_A"] = (d.cond == "assistant").astype(int); d["qwen"] = (d.model == "qwen").astype(int)
        d["userq"] = (d.cond == "userq").astype(int)
        f = "cor ~ origin_A + qwen" if who == "human" else "cor ~ origin_A + userq + qwen"
        r = smf.gee(f, "claim", d, family=sm.families.Binomial(), cov_struct=sm.cov_struct.Exchangeable()).fit()
        ci = r.conf_int(); P(f"- labeler {who}: model `{f}` (reference = user-origin)")
        for t in r.params.index:
            if t != "Intercept":
                P(f"  - {t}: OR = {np.exp(r.params[t]):.2f} [{np.exp(ci.loc[t,0]):.2f}, {np.exp(ci.loc[t,1]):.2f}], {"p < 0.001" if r.pvalues[t] < 0.001 else "p = " + format(r.pvalues[t], ".3f")}")
    txt = "\n".join(out); open("results/hw3_tables.md", "w", encoding="utf-8").write(txt); print(txt)

if __name__ == "__main__":
    main()
