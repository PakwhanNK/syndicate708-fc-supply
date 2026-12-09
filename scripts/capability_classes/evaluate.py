# 2026-11-14 cleanup: file names updated to the consolidated names (no version suffixes).
# Where input and output are now the same file, this step's changes are already in the current
# file; re-running re-applies them in place (and any changelog it writes replaces the merged log).
"""Step 3: score every scheme on coverage, balance, exclusivity, correctness, external significance, bootstrap stability."""
import pandas as pd, numpy as np, re, json, warnings
from scipy import stats
from sklearn.metrics import cohen_kappa_score, adjusted_rand_score, silhouette_score
from sklearn.cluster import KMeans
warnings.filterwarnings("ignore")
import schemes as s, groundtruth as g
P, S = s.P, dict(s.SCHEMES)
rng = np.random.default_rng(708)
B = "/mnt/user-data/uploads/Industry Capstone/"

# ---------- external variables (never used by any rule) ----------
num1 = lambda x: pd.to_numeric(re.findall(r"\d+(?:\.\d+)?", str(x).replace(",", ""))[0], errors="coerce") if re.findall(r"\d", str(x)) else np.nan
price = pd.Series(np.nan, index=P.index)
gtp = g.G[g.G.master_product != ""].set_index("master_product").price
price = P["product"].map(gtp)
m = price.isna() & (P.price_usd != "") & ~P.price_usd.str.contains("EUR|€|GBP|£|CNY|¥", case=False)
price[m] = P.loc[m, "price_usd"].map(num1)
sp = pd.read_csv(B+"data/fc_flags/fc_board_specs.csv", dtype=str).fillna("")
fl = pd.read_csv(B+"data/master/fc_board_flags.csv", dtype=str).fillna("")
sp = sp.drop(columns=["boards"]).merge(fl[["board_key","boards"]], on="board_key")
spp = sp.set_index("boards").price_usd.map(num1)
m = price.isna(); price[m] = P.loc[m, "product"].map(spp)
P["price"] = price
P["weight"] = pd.to_numeric(P.weight_g.str.extract(r"(\d+(?:\.\d+)?)")[0], errors="coerce")
P["log_price"] = np.log10(P.price)
EXT = {"mcu_gen": "MCU generation (1=F1/F3 … 4=H7)", "log_price": "log10 list price (USD)", "weight": "board weight (g)"}

LADDER_ORDER = ["C1","C2","C3","C4","T1","T2","T3","T4","T5"]
def classes(lab):
    return [c for c in LADDER_ORDER if c in set(lab)] or sorted(set(lab) - {"Unknown","N/A"})

def kw(lab, var, idx=None):
    d = pd.DataFrame({"c": lab, "y": P[var]}).dropna()
    if idx is not None: d = d.loc[d.index.intersection(idx)] if not isinstance(idx, np.ndarray) else d.iloc[[i for i in idx if i < len(d)]]
    d = d[~d.c.isin(["Unknown","N/A"])]
    groups = [x.y.values for _, x in d.groupby("c") if len(x) >= 5]
    if len(groups) < 2: return np.nan, np.nan, len(d)
    H, p = stats.kruskal(*groups); k = len(groups); n = sum(map(len, groups))
    return p, (H - k + 1) / (n - k), n

def adjacent(lab, var):
    d = pd.DataFrame({"c": lab, "y": P[var]}).dropna(); cl = classes(d.c)
    out = []
    for a, b in zip(cl, cl[1:]):
        xa, xb = d[d.c == a].y, d[d.c == b].y
        if min(len(xa), len(xb)) < 5: out.append((f"{a}<{b}", np.nan, len(xa), len(xb))); continue
        U, p = stats.mannwhitneyu(xa, xb, alternative="less")
        out.append((f"{a}<{b}", p, len(xa), len(xb)))
    ps = [o[1] for o in out if not np.isnan(o[1])]
    if ps:  # Holm correction
        order = np.argsort(ps); adj = np.empty(len(ps)); run = 0
        for r, i in enumerate(order): run = max(run, min(1, ps[i]*(len(ps)-r))); adj[i] = run
        it = iter(adj); out = [(a, next(it) if not np.isnan(p) else np.nan, na, nb) for a, p, na, nb in out]
    return out

def boot_stability(lab, var, Bn=1000):
    d = pd.DataFrame({"c": lab, "y": P[var]}).dropna(); d = d[~d.c.isin(["Unknown","N/A"])]
    cl = classes(d.c); pairs = list(zip(cl, cl[1:])); hits = np.zeros(len(pairs)); kwhit = 0; valid = np.zeros(len(pairs))
    arr_c, arr_y = d.c.values, d.y.values
    for _ in range(Bn):
        ix = rng.integers(0, len(d), len(d)); c, y = arr_c[ix], arr_y[ix]
        grp = [y[c == k] for k in cl if (c == k).sum() >= 5]
        if len(grp) >= 2 and stats.kruskal(*grp)[1] < 0.05: kwhit += 1
        for j, (a, b) in enumerate(pairs):
            xa, xb = y[c == a], y[c == b]
            if min(len(xa), len(xb)) >= 5:
                valid[j] += 1
                if stats.mannwhitneyu(xa, xb, alternative="less")[1] < 0.05 / len(pairs): hits[j] += 1
    return kwhit / Bn, {f"{a}<{b}": (hits[j] / valid[j] if valid[j] else np.nan) for j, (a, b) in enumerate(pairs)}

def wilson(k, n, z=1.96):
    if n == 0: return (np.nan, np.nan)
    p = k/n; d = 1 + z*z/n; c = p + z*z/(2*n); h = z*np.sqrt(p*(1-p)/n + z*z/(4*n*n))
    return ((c-h)/d, (c+h)/d)

# ---------- exclusivity: evaluate each class definition independently ----------
ap_px4 = P.firmware.str.contains("ArduPilot|PX4") & ~P.registry_only
indep_S0 = pd.DataFrame({
  "T3 def (AP/PX4 + >=2 IMU + CAN)": ap_px4 & (P.imu_n >= 2) & (P.can_n >= 1),
  "T4 def (companion OR closed industrial)": P.companion | (~P.census & P.tier.str.match(r"T[2-5]")),
  "T5 def (certified/defense, as researched)": ~P.census & (P.tier == "T5"),
})
overlap_S0 = int((indep_S0.sum(axis=1) >= 2).sum())
lost_C1 = int(((P.imu_n >= 2) & ~P.nav.astype(bool) & ~P.cap_unknown & ~P.peripheral).sum())  # spare gyro, no navigation

# ---------- correctness on hand-verified inventory ----------
GT = g.GT[["product","master_product","imu_true"]].dropna(subset=["imu_true"])
GT = GT[GT.master_product.isin(P["product"])]
def relabel_with_truth(name):
    """Recompute scheme with verified IMU counts substituted (census rows) — isolates measurement error."""
    imu_save = P.imu_n.copy()
    tm = GT.set_index("master_product").imu_true
    P.loc[P["product"].isin(tm.index) & P.census, "imu_n"] = P.loc[P["product"].isin(tm.index) & P.census, "product"].map(tm)
    import importlib
    rule = {"S1a":(P.imu_n>=2),"S1b":(P.imu_n>=2)&(P.can_n>=1),"S1c":(P.imu_n>=3),"S1d":(P.imu_n>=2)}
    out = None
    key = name.split()[0]
    if key in ("S1a","S1b","S1c","S1d","S1e"):
        out = s.ladder(rule.get(key, P.imu_n>=2), c4_census_io=(key=="S1d"))
        if key == "S1e": out = out.replace({"C4":"C3"})
    elif key == "S0":  # current rule: AP/PX4 + >=2 IMU + CAN
        t = S[name].copy(); cen = P.census & t.isin(["T2","T3"])
        t[cen] = np.where(ap_px4[cen] & (P.imu_n[cen] >= 2) & (P.can_n[cen] >= 1), "T3", "T2"); out = t
    elif key == "S2":
        out = s.ladder(P.imu_n>=2) + " | " + P.A.str[:2]
    P["imu_n"] = imu_save
    return out

rows = []
for name, lab in S.items():
    lab = lab.astype(str); known = ~lab.isin(["Unknown","N/A"])
    vc = lab[known].value_counts()
    truth = relabel_with_truth(name)
    gidx = P.index[P["product"].isin(GT.master_product)]
    agree = (lab[gidx] == truth[gidx]); k = int(agree.sum()); n = len(gidx)
    rec = dict(scheme=name, n_classes=len(vc), coverage=round(known.mean(), 3),
               coverage_researched=round(known[~P.census].mean(), 3),
               min_class=f"{vc.idxmin()} ({vc.min()})", classes_ge30=int((vc >= 30).sum()),
               norm_entropy=round(stats.entropy(vc) / np.log(len(vc)), 2) if len(vc) > 1 else 0,
               gt_accuracy=f"{k}/{n}", gt_ci=tuple(round(x, 2) for x in wilson(k, n)))
    for v in EXT:
        p, eps, nn = kw(lab, v); rec[f"KW_{v}"] = (f"{p:.1e}" if p == p else "n/a"); rec[f"eps2_{v}"] = round(eps, 3) if eps == eps else None; rec[f"n_{v}"] = nn
    rows.append(rec)
R = pd.DataFrame(rows)
R.to_csv("round1_scores.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(R.to_string(index=False))
print("\nS0 overlap (rows meeting >=2 independent tier definitions):", overlap_S0, "| ladder: dual-gyro boards without navigation (kept C1):", lost_C1)
print("\nGT IMU field accuracy (config vs manual):", int((P.set_index('product').loc[GT.master_product].imu_n.values == GT.imu_true.values).sum()), "/", len(GT))

print("\n=== adjacent-boundary tests (one-sided Mann-Whitney, Holm-adjusted) ===")
for name in S:
    if name.startswith("S2"): continue
    for v in ["mcu_gen","log_price"]:
        print(name, v, [(a, f"{p:.1e}" if p == p else "n<5", na, nb) for a, p, na, nb in adjacent(S[name].astype(str), v)])
json.dump({"overlap_S0": overlap_S0, "lost_C1": lost_C1}, open("round1_extra.json","w"))
P.to_csv("analysis_table_scored.csv", index=False)
