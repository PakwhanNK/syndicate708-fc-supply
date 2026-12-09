# 2026-11-14 cleanup: file names updated to the consolidated names (no version suffixes).
# Where input and output are now the same file, this step's changes are already in the current
# file; re-running re-applies them in place (and any changelog it writes replaces the merged log).
"""Step 1: assemble one analysis table (one row per FC product) + independent ground truth."""
import pandas as pd, numpy as np, re, openpyxl, json
B = "/mnt/user-data/uploads/Industry Capstone/"
norm = lambda s: re.sub(r'[^a-z0-9]', '', str(s).lower())

P = pd.read_csv(B+"data/master/fc_master_products.csv", dtype=str).fillna("")
P = P[P.duplicate_of == ""].copy()
F = pd.read_csv(B+"data/master/fc_board_flags.csv", dtype=str).fillna("")
F = F[F.duplicate_of == ""]
P["census"] = P.source.str.startswith("Open-source")
cols = ["boards","io_coprocessor","imu_heater","ethernet","outputs","baro_count","all_in_one","verified","verifier_notes","complexity_tier"]
P = P.merge(F[cols].rename(columns={"boards":"product","complexity_tier":"flag_tier"}), on="product", how="left").fillna("")

# --- ground truth 1: hand-researched component inventory (62 FCs, manuals/datasheets, Sep 29-30 2026)
wb = openpyxl.load_workbook(B+"data/early_research/flight-controls-avionics-research.xlsx", read_only=True)
rows = list(wb["1 Controllers"].iter_rows(values_only=True))
hdr = rows[4]; G = pd.DataFrame(rows[5:], columns=hdr).dropna(subset=["product"])
G = G[["product","technology","IMU","IMU count","PROCESSOR","GNSS count","BAROMETER count","Notes"]].astype(str)
# --- ground truth 2: catalog price/weight (Nikhil's component DB)
C = pd.read_csv(B+"references/components.csv", dtype=str).fillna("")
C = C[C.technology.str.contains("FLIGHT|AUTOPILOT")].copy()
C["product"] = C.brand + " " + C.model
G = G.merge(C[["product","price_usd","weight_g","specs","blue_uas_status"]], on="product", how="left")

# match ground truth to master products by normalized model name
P["nk"] = P["product"].map(norm)
def match(name):
    n = norm(name); best = None
    for brand_cut in [n] + [norm(name.split(" ",1)[1])] if " " in name else [n]:
        pass
    cands = []
    model = norm(name.split(" ",1)[1]) if " " in name else n
    for i, k in P.nk.items():
        for key in (n, model):
            if len(key) >= 4 and (key == k or (len(k) >= 5 and (k in key or key in k))):
                cands.append((abs(len(k)-len(key)), i)); break
    return min(cands)[1] if cands else None
G["pidx"] = G["product"].map(match)
G["master_product"] = G.pidx.map(lambda i: P.loc[i,"product"] if i is not None and not pd.isna(i) else "")
G.to_csv("ground_truth_matched.csv", index=False)
P.to_csv("analysis_table.csv", index=False)
print(len(P), "products;", P.census.sum(), "census;", len(G), "ground-truth FCs;", (G.master_product!="").sum(), "matched")
print(G[["product","IMU count","master_product"]].to_string())
