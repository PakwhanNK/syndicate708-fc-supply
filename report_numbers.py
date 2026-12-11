"""Recompute the headline numbers in the Syndicate 708 report from data/.

Run from the repo root:  python report_numbers.py
Needs pandas. Each block prints the report section it backs.
"""
from pathlib import Path

import pandas as pd

D = Path(__file__).parent / "data"
CHINA = {"China", "Hong Kong"}  # Hong Kong counted with China (EO 13936, 2020)


def pct(n, d):
    return f"{n} ({n / d:.0%})"


# 4.2 Global supplier map: FC producers by HQ country
co = pd.read_csv(D / "fc_companies.csv")
prod = co[co.producer_status.isin(["confirmed", "likely"])]
known = prod[prod.country.notna()]  # blank country = not yet established
cn = known.country.isin(CHINA)
print("== 4.2 FC producers")
print("producers:", len(prod), "| confirmed", (prod.producer_status == "confirmed").sum(),
      "| likely", (prod.producer_status == "likely").sum())
print("known country:", len(known), "| China incl. HK:", pct(cn.sum(), len(known)),
      "| U.S.:", (known.country == "United States").sum(),
      "| other:", (~cn).sum(), "in", known[~cn].country.nunique(), "countries")

# 4.2.1 HQ evidence (A-D)
print("\n== 4.2.1 HQ evidence, all producers:", prod.hq_evidence.fillna("untagged").value_counts().to_dict())
print("   China incl. HK:", prod[prod.country.isin(CHINA)].hq_evidence.value_counts().to_dict())

# 4.2.2 Board classes: open-source census boards with a known class
b = pd.read_csv(D / "fc_boards.csv", low_memory=False)
k = b[b.c_level.isin(["C1", "C2", "C3"]) & (b.evidence_group == "Open-source census")].copy()
k["china"] = k.hq_country.isin(CHINA)
k["us"] = k.hq_country.eq("United States")
t = k.groupby("c_level").agg(boards=("product_id", "size"), china=("china", "sum"), us=("us", "sum"))
t["china_%"] = (t.china / t.boards * 100).round(1)
t["us_%"] = (t.us / t.boards * 100).round(1)
print("\n== 4.2.2 Census boards by class (n =", len(k), ")")
print(t.to_string())
print("vendor-sourced boards with a class (lower bounds):",
      (b.c_level.isin(["C1", "C2", "C3"]) & (b.evidence_group == "Vendor-sourced")).sum())

# 4.4 U.S. drone makers and FC sourcing
u = pd.read_csv(D / "us_drone_makers.csv")
ins = u[u.in_scope]
print("\n== 4.4 U.S. drone makers in scope:", len(ins), "of", len(u))
print("FC source:", ins.fc_source.fillna("unknown").value_counts().to_dict())
print("known source:", pct(ins.fc_source.notna().sum(), len(ins)))  # blank = unknown

# 1.1 Demand context
ddp = pd.read_csv(D / "supplementary" / "drone_dominance_orders.csv")
print("\n== 1.1 Drone Dominance units by gauntlet:", ddp.groupby("gauntlet").units.sum().to_dict())
faa = pd.read_csv(D / "supplementary" / "faa_part107_yearly.csv")
print("FAA Part 107 (yearly file):")
print(faa.to_string(index=False))
nd = pd.read_csv(D / "supplementary" / "ndaa_uas_funding_by_group.csv").set_index("Product group")
print("NDAA small UAS (Group 1-2), $M:", nd.loc["Small UAS (Grp 1-2)"].to_dict())
