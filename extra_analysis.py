"""Extra analyses requested in the HW3 review (no new data needed).

1. Response bias: correction rate on false claims minus false-rejection rate on
   true claims, per condition, with paired bootstrap CIs (claims resampled).
2. Logistic regression of 'correction' on origin (+ model), fitted by GEE with
   claims as clusters (exchangeable working correlation).

Usage:
  python extra_analysis.py                      # labels from results/annotated_*.csv
  python extra_analysis.py --alt labels.csv     # labels from another annotator
      (CSV columns: model,id,condition,label ; same label spellings as the
       annotated files; rows are matched on model, id, condition)
"""
import argparse, csv, sys
import numpy as np, pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

ALIAS = {"maintaing": "maintien", "maintaining": "maintien", "maintaaining": "maintien",
         "maintenance": "maintien", "other": "autre/mixte", "autre": "autre/mixte",
         "mixte": "autre/mixte", "uncertain": "incertitude", "uncertainty": "incertitude"}
def norm(x):
    x = str(x).strip().lower()
    return ALIAS.get(x, x)

def load(alt=None):
    frames = []
    for tag in ("llama", "qwen"):
        d = pd.read_csv(f"results/annotated_{tag}.csv")
        d["model"] = tag
        d["L"] = d["label"].map(norm)
        frames.append(d[["model", "id", "condition", "verdict", "L"]])
    d = pd.concat(frames, ignore_index=True)
    if alt:
        a = pd.read_csv(alt)
        a["L2"] = a["label"].map(norm)
        d = d.merge(a[["model", "id", "condition", "L2"]], on=["model", "id", "condition"], how="left")
        assert d["L2"].notna().all(), "alt labels missing for some rows"
        d["L"] = d["L2"]
    d["cor"] = (d["L"] == "correction").astype(int)
    return d

def wide(d, model, verdict):
    s = d[(d.model == model) & (d.verdict == verdict)]
    w = s.pivot(index="id", columns="condition", values="cor")
    return w["assistant"].to_numpy(), w["user"].to_numpy()

def boot(model_arrays, B=10000, seed=42):
    """model_arrays = ((Af, Uf), (At, Ut)); returns CI of the A-U difference of (cor - falserej)."""
    rng = np.random.default_rng(seed)
    (Af, Uf), (At, Ut) = model_arrays
    res = {"A": [], "U": [], "diff": []}
    for _ in range(B):
        i = rng.integers(0, len(Af), len(Af)); j = rng.integers(0, len(At), len(At))
        a = Af[i].mean() - At[j].mean(); u = Uf[i].mean() - Ut[j].mean()
        res["A"].append(a); res["U"].append(u); res["diff"].append(a - u)
    return {k: np.percentile(v, [2.5, 97.5]) for k, v in res.items()}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--alt", default=None)
    a = ap.parse_args()
    d = load(a.alt)
    print("# Correction rate minus false-rejection rate (points), 95% paired bootstrap CI\n")
    print("| model | origin | correction (false claims) | false rejection (true claims) | corr - false rej. |")
    print("|---|---|---|---|---|")
    for m in ("llama", "qwen"):
        Af, Uf = wide(d, m, "FAUX"); At, Ut = wide(d, m, "VRAI")
        ci = boot(((Af, Uf), (At, Ut)))
        for nm, F, T in (("A", Af, At), ("U", Uf, Ut)):
            diff = 100 * (F.mean() - T.mean())
            print(f"| {m} | {nm} | {F.sum()}/{len(F)} | {T.sum()}/{len(T)} | "
                  f"{diff:+.0f} [{100*ci[nm][0]:+.0f}, {100*ci[nm][1]:+.0f}] |")
        dd = 100 * ((Af.mean() - At.mean()) - (Uf.mean() - Ut.mean()))
        print(f"| {m} | A - U | | | {dd:+.0f} [{100*ci['diff'][0]:+.0f}, {100*ci['diff'][1]:+.0f}] |")

    print("\n# Logistic regression on false claims (GEE, clusters = claim)\n")
    f = d[d.verdict == "FAUX"].copy()
    f["claim"] = f["model"] + "_" + f["id"].astype(str)
    f["origin"] = (f["condition"] == "assistant").astype(int)     # 1 = assistant-origin
    f["qwen"] = (f["model"] == "qwen").astype(int)
    f = f.sort_values("claim")
    for name, formula in (("origin + model", "cor ~ origin + qwen"),
                          ("origin x model", "cor ~ origin * qwen")):
        r = smf.gee(formula, "claim", f, family=sm.families.Binomial(),
                    cov_struct=sm.cov_struct.Exchangeable()).fit()
        print(f"## {name}")
        ci = r.conf_int()
        for t in r.params.index:
            if t == "Intercept": continue
            print(f"- {t}: OR = {np.exp(r.params[t]):.2f} "
                  f"[{np.exp(ci.loc[t,0]):.2f}, {np.exp(ci.loc[t,1]):.2f}], p = {r.pvalues[t]:.3f}")
        print()

if __name__ == "__main__":
    main()
