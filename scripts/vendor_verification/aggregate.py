# 2026-11-14 cleanup: file names updated to the consolidated names (no version suffixes).
# Where input and output are now the same file, this step's changes are already in the current
# file; re-running re-applies them in place (and any changelog it writes replaces the merged log).
import pandas as pd, numpy as np
from names import same
B = "/mnt/user-data/uploads/Industry Capstone/"
V = pd.read_csv("census_row_verification.csv", dtype=str).fillna("")
F = pd.read_csv(B+"data/master/fc_board_flags.csv", dtype=str).fillna("")
P = pd.read_csv(B+"data/master/fc_master_products.csv", dtype=str).fillna("")
P = P[P.source.str.startswith("Open-source")].merge(F[["boards","board_key","duplicate_of"]].rename(columns={"boards":"product","duplicate_of":"dup_f"}), on="product", how="left")
rank = {"VERIFIED (repo)":0,"VERIFIED (same board in other firmware)":1,"CONSISTENT (weak: wiki name)":2,"CONFLICT":3,"CONFLICT (vs other firmware)":3,"BLANK, evidence available":4,
        "NO EVIDENCE (name inference only)":5,"NO EVIDENCE (generic CUST/FOSS/COMM/LEGA id)":6,"NO VENDOR":7}
V["r"] = V.status.map(rank)
out = []
for _, p in P.iterrows():
    g = V[V.board_key == p.board_key]
    vendors = sorted(set(g.census_vendor) - {""})
    repo = sorted(set("; ".join(g.repo_vendor).split("; ")) - {""})
    comp = p.company
    agree = [r for r in repo if same(comp, r)] if comp else []
    collided = len({v for v in vendors if not any(same(v, w) for w in vendors if w != v)}) > 1 if len(vendors) > 1 else False
    if comp and agree: st = "VERIFIED"
    elif comp and repo: st = "CONFLICT: company vs repo"
    elif not comp and repo: st = "MISSING COMPANY (repo has vendor)"
    elif not comp: st = "MISSING COMPANY (no evidence)"
    else:
        best = g.r.min() if len(g) else 9
        st = {2:"CONSISTENT (weak)",5:"UNVERIFIED (name inference)",6:"UNVERIFIED (generic id)"}.get(best, "UNVERIFIED")
    out.append(dict(product_id=p.product_id, product=p["product"], company=comp, board_key=p.board_key, census_vendors="; ".join(vendors),
                    repo_vendors="; ".join(repo), key_collision=collided, status=st, firmware=p.firmware))
A = pd.DataFrame(out); A.to_csv("product_verification.csv", index=False)
print(len(A)); print(A.status.value_counts().to_string()); print("key collisions:", A.key_collision.sum())
