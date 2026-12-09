"""Round 2: refine C3 rule against measurement error, add functional validators, clustering, bootstrap."""
import pandas as pd, numpy as np, warnings
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score, adjusted_rand_score
from sklearn.preprocessing import StandardScaler
warnings.filterwarnings("ignore")
import evaluate as e
P, s, g = e.P, e.s, e.g
P["baro"] = pd.to_numeric(P.baro_count, errors="coerce")
P["outputs_n"] = pd.to_numeric(P.outputs, errors="coerce")
P["has_baro"] = (P.baro >= 1).astype(float).where(P.census)

# --- where does config IMU count go wrong? (census GT rows only)
GT = e.GT.merge(P[["product","imu_n","firmware","census"]], left_on="master_product", right_on="product")
GT = GT[GT.census]
GT["err"] = GT.imu_n != GT.imu_true
print("census GT rows:", len(GT), "| IMU-count errors:", int(GT.err.sum()))
print(GT[GT.err][["master_product","firmware","imu_n","imu_true"]].to_string(index=False))
print("errors that cross the >=2 line:", int(((GT.imu_n>=2)!=(GT.imu_true>=2)).sum()),
      "| cross >=3 line:", int(((GT.imu_n>=3)!=(GT.imu_true>=3)).sum()),
      "| cross >=2+CAN:", int((((GT.imu_n>=2)&(P.set_index('product').loc[GT.master_product].can_n.values>=1))!=((GT.imu_true>=2)&(P.set_index('product').loc[GT.master_product].can_n.values>=1))).sum()))

# --- refined variants
V = {
 "S1a >=2 IMU": s.ladder(P.imu_n >= 2),
 "S1b >=2 IMU + CAN": s.ladder((P.imu_n >= 2) & (P.can_n >= 1)),
 "S1c >=3 IMU": s.ladder(P.imu_n >= 3),
 "R2a >=2 IMU + (CAN or IO or heater)": s.ladder((P.imu_n >= 2) & ((P.can_n >= 1) | P.io | P.heater)),
 "R2b >=2 IMU on AP/PX4 only": s.ladder((P.imu_n >= 2) & P.firmware.str.contains("ArduPilot|PX4")),
}
V["R2c S1b, C4 merged"] = V["S1b >=2 IMU + CAN"].replace({"C4":"C3"})

def chi_share(lab, var):
    d = pd.DataFrame({"c": lab, "y": P[var]}).dropna(); d = d[d.c.isin(["C1","C2","C3","C4"])]
    t = pd.crosstab(d.c, d.y); return stats.chi2_contingency(t)[1], (d.groupby("c").y.mean().round(2).to_dict())

out = []
for k, lab in V.items():
    lab = lab.astype(str); vc = lab[lab.str.match("C")].value_counts()
    adj_m = e.adjacent(lab, "mcu_gen"); adj_p = e.adjacent(lab, "log_price"); adj_o = e.adjacent(lab, "outputs_n")
    pb, baro_share = chi_share(lab, "has_baro")
    out.append(dict(variant=k, sizes=vc.sort_index().to_dict(),
        mcu=[(a, f"{p:.0e}" if p==p else "n<5") for a,p,_,_ in adj_m],
        price=[(a, f"{p:.0e}" if p==p else "n<5") for a,p,_,_ in adj_p],
        outputs=[(a, f"{p:.0e}" if p==p else "n<5") for a,p,_,_ in adj_o],
        baro_share=baro_share, baro_p=f"{pb:.0e}"))
for o in out: print("\n", o)

# --- bootstrap stability (1,000 resamples) for the strongest candidates
print("\n=== bootstrap: share of 1,000 resamples where each boundary stays significant (Bonferroni within scheme) ===")
for k in ["S1a >=2 IMU","S1b >=2 IMU + CAN","S1c >=3 IMU","R2a >=2 IMU + (CAN or IO or heater)"]:
    for v in ["mcu_gen","outputs_n","log_price"]:
        kwr, pairs = e.boot_stability(V[k].astype(str), v, Bn=1000)
        print(f"{k:38s} {v:10s} KW sig {kwr:.2f}  pairs {pairs}")

# --- class-share confidence intervals (bootstrap)
lab = V["S1b >=2 IMU + CAN"].astype(str); lab = lab[lab.str.match("C")]
shares = np.array([pd.Series(lab.values[e.rng.integers(0,len(lab),len(lab))]).value_counts(normalize=True).reindex(["C1","C2","C3","C4"]).fillna(0).values for _ in range(1000)])
print("\nS1b class shares, 95% CI:", {c: (round(np.percentile(shares[:,i],2.5)*100,1), round(np.percentile(shares[:,i],97.5)*100,1)) for i,c in enumerate(["C1","C2","C3","C4"])})

# --- data-driven alternative: k-means on census hardware features (no labels)
cen = P[P.census & ~P.cap_unknown & ~P.peripheral].copy()
X = pd.DataFrame({"nav": cen.nav.astype(float), "imu": cen.imu_n.clip(0,3), "can": cen.can_n.clip(0,2), "io": cen.io.astype(float),
                  "heater": cen.heater.astype(float), "eth": cen.eth.astype(float), "companion": cen.companion.astype(float),
                  "outputs": np.log1p(cen.outputs_n.fillna(0))}).fillna(0)
Z = StandardScaler().fit_transform(X)
print("\n=== k-means on census hardware features ===")
for kk in range(2, 7):
    km = KMeans(kk, n_init=20, random_state=708).fit(Z); lab_k = km.labels_
    sil = silhouette_score(Z, lab_k)
    aris = {n: round(adjusted_rand_score(V[n].loc[cen.index].astype(str), lab_k), 2) for n in ["S1a >=2 IMU","S1b >=2 IMU + CAN","S1c >=3 IMU"]}
    stab = []
    for _ in range(100):
        ix = e.rng.integers(0, len(Z), len(Z)); kb = KMeans(kk, n_init=5, random_state=int(e.rng.integers(1e6))).fit(Z[ix])
        stab.append(adjusted_rand_score(lab_k, kb.predict(Z)))
    print(f"k={kk} silhouette={sil:.2f} bootstrap-ARI={np.mean(stab):.2f}  ARI vs rules {aris}  sizes {np.bincount(lab_k).tolist()}")
km4 = KMeans(4, n_init=20, random_state=708).fit(Z)
prof = X.assign(cl=km4.labels_).groupby("cl").mean().round(2); prof["n"] = np.bincount(km4.labels_)
print(prof.to_string())
print(pd.crosstab(km4.labels_, V["S1b >=2 IMU + CAN"].loc[cen.index]).to_string())
