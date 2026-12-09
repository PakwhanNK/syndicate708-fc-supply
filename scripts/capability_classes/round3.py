"""Round 3: final checks on the winning rule (S1b) — exclusivity detail, researched-row evidence, corrected bootstrap."""
import pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
from scipy import stats
import evaluate as e
P = e.P; s = e.s
P["outputs_n"] = pd.to_numeric(P.outputs, errors="coerce"); P["has_baro"] = (pd.to_numeric(P.baro_count, errors="coerce") >= 1).astype(float).where(P.census)
lab = s.ladder((P.imu_n >= 2) & (P.can_n >= 1)).astype(str)
P["C_final"] = lab
# S0 overlap breakdown
ind = e.indep_S0; ov = ind[ind.sum(axis=1) >= 2]
print("S0 overlaps:", len(ov)); print(ov.apply(lambda r: " + ".join(c.split(" (")[0] for c in ov.columns if r[c]), axis=1).value_counts().to_string())
print(P.loc[ov.index, ["product","tier"]].head(12).to_string())
# researched rows: what evidence sets their level
r = P[~P.census]
r_basis = np.select([r.cap_unknown, r.comp_red, r.sens_red_text, r.redundancy.str.strip().isin(["","not stated","not stated in available sources"])],
                    ["Unknown (in-house / no product)","C4: documented processor redundancy","C3: documented sensor redundancy","C2: nothing stated (ceiling unverified)"], "C2: stated single-string / partial")
print("\nresearched (n=%d) basis:" % len(r)); print(pd.Series(r_basis).value_counts().to_string())
print("\nC4 members:"); print(P[lab=="C4"][["product","company","redundancy"]].to_string(index=False))
# corrected bootstrap: only test pairs whose ORIGINAL n>=5 per side
def boot(lab, var, Bn=2000):
    d = pd.DataFrame({"c": lab, "y": P[var]}).dropna(); d = d[d.c.str.match("C")]
    cl = sorted(d.c.unique()); pairs = [(a,b) for a,b in zip(cl, cl[1:]) if min((d.c==a).sum(), (d.c==b).sum()) >= 5]
    c, y = d.c.values, d.y.values; hits = np.zeros(len(pairs)); pv = [[] for _ in pairs]
    for _ in range(Bn):
        ix = e.rng.integers(0, len(d), len(d)); cc, yy = c[ix], y[ix]
        for j,(a,b) in enumerate(pairs):
            p = stats.mannwhitneyu(yy[cc==a], yy[cc==b], alternative="less")[1]; pv[j].append(p); hits[j] += p < 0.05/len(pairs)
    return {f"{a}<{b} (n={(d.c==a).sum()}/{(d.c==b).sum()})": f"{hits[j]/Bn:.2f} sig; median p {np.median(pv[j]):.0e}" for j,(a,b) in enumerate(pairs)}
for v in ["has_baro","outputs_n","mcu_gen","log_price"]:
    print(f"\nbootstrap {v}:", boot(lab, v))
print("\nbaro share by class:", P[P.census].groupby("C_final").has_baro.mean().round(2).to_dict())
print("median outputs:", P[P.census].groupby("C_final").outputs_n.median().to_dict(), "| median price:", P.groupby("C_final").price.median().round(0).to_dict(), P.groupby("C_final").price.count().to_dict())
print("MCU H7 share:", P[P.census].assign(h7=P.mcu_gen==4).groupby("C_final").h7.mean().round(2).to_dict())
P[["product","company","source","firmware","imu_n","can_n","redundancy","C_final","A","price","mcu_gen"]].to_csv("fc_capability_levels.csv", index=False)
