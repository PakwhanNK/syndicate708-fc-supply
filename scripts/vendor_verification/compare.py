import pandas as pd, numpy as np
from names import same, key
B = "/mnt/user-data/uploads/Industry Capstone/"
C = pd.read_csv(B+"data/global_census/global_fc_boards_hq.csv", dtype=str).fillna("")
C["row"] = range(len(C))
E = pd.read_csv("repo_vendor_evidence.csv", dtype=str).fillna("")
GENERIC = {"CUST","FOSS","COMM","LEGA"}
E["strong"] = ~E.evidence_type.str.contains("weak|no vendor") & ~E.mfr_id.isin(GENERIC) & (E.evidence_vendor != "")
J = C.merge(E, on=["source","board"], how="left"); J["strong"] = J.strong.eq(True); J = J.fillna("")
def judge(g):
    v = g.vendor.iloc[0]; st = g[g.strong]; wk = g[~g.strong & (g.evidence_vendor != "")]
    ev_s = sorted(set(st.evidence_vendor)); ev_w = sorted(set(wk.evidence_vendor))
    agree_s = [e for e in ev_s if same(v, e)]; agree_w = [e for e in ev_w if same(v, e) or key(v) in key(e)]
    generic = g.mfr_id.isin(GENERIC).any()
    if v == "": status = "NO VENDOR" if not ev_s else "BLANK, evidence available"
    elif agree_s: status = "VERIFIED (repo)"
    elif ev_s: status = "CONFLICT"
    elif agree_w: status = "CONSISTENT (weak: wiki name)"
    elif generic: status = "NO EVIDENCE (generic CUST/FOSS/COMM/LEGA id)"
    else: status = "NO EVIDENCE (name inference only)"
    return pd.Series(dict(source=g.source.iloc[0], board=g.board.iloc[0], board_key=g.board_key.iloc[0], census_vendor=v,
        vendor_note=g.vendor_note.iloc[0], repo_vendor="; ".join(ev_s), repo_evidence="; ".join(sorted(set(st.evidence_type))),
        weak_evidence="; ".join(ev_w), n_repo_matches=len(set(st.evidence_path)), status=status))
V = J.groupby("row").apply(judge)
# INAV and other no-evidence rows: borrow verified evidence from the same board_key in another firmware
ok = V[V.status == "VERIFIED (repo)"].groupby("board_key").census_vendor.first()
m = V.status.str.startswith("NO EVIDENCE") & V.board_key.isin(ok.index)
V.loc[m, "status"] = np.where([same(a, ok[b]) for a, b in zip(V.loc[m, "census_vendor"], V.loc[m, "board_key"])], "VERIFIED (same board in other firmware)", "CONFLICT (vs other firmware)")
V.to_csv("census_row_verification.csv", index=False)
print(V.status.value_counts().to_string())
print(pd.crosstab(V.source, V.status).to_string())
