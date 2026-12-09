"""Clean, report-ready capability table: C1–C3 scale, measured vs lower-bound basis, processor-redundancy flag."""
import pandas as pd, numpy as np
d = pd.read_csv("analysis_table_scored.csv", dtype=str).fillna("")
lab = pd.read_csv("fc_capability_levels.csv", dtype=str).fillna("")
assert (d["product"].values == lab["product"].values).all()
d["C"] = lab.C_final
cen = d.census == "True"
names = d["product"].str.split(r"\s*\|\s*")
out = pd.DataFrame({
  "product_id": d.product_id,
  "product": names.str[0].str.strip(),
  "other_names": names.str[1:].str.join("; "),
  "company": d.company,
  "hq_country": d.country,
  "evidence_group": np.where(cen, "Open-source census", "Vendor-sourced"),
  "firmware": d.firmware,
  "mcu": d.mcu.str.replace(r"xx$", "", regex=True),
  "imu_count": d.imu_count, "can_ports": d.can_ports,
})
C = d.C.replace({"C4": "C3", "": "N/A"})
out["c_level"] = C.replace({"N/A": "N/A (peripheral)"})
out["c_basis"] = np.select(
  [out.c_level.str.startswith("N/A"), C == "Unknown", cen],
  ["CAN/peripheral board, not a flight controller", "no evidence", "measured (firmware config file)"],
  "lower bound (vendor docs)")
out["processor_redundant"] = np.where(d.C == "C4", "documented", "")
r = d.redundancy.str.strip(); nav = d.nav == "True"
out["level_reason"] = np.select([
   out.c_level.str.startswith("N/A"),
   d.registry_only == "True",
   (~cen) & (C == "Unknown"),
   cen & (C == "C1"),
   cen & (C == "C2"),
   cen & (C == "C3"),
   (~cen) & (C == "C1"),
   (~cen) & (d.C == "C4"),
   (~cen) & (C == "C3"),
   (~cen) & (C == "C2") & r.isin(["", "not stated", "not stated in available sources"]),
   (~cen) & (C == "C2")],
  ["peripheral build (no IMU/outputs)",
   "ArduPilot board-ID registry only; no config file",
   "in-house FC with no published product",
   "Betaflight/Rotorflight only: no stored-mission navigation",
   "navigation firmware (ArduPilot/PX4/INAV); <2 IMUs or no CAN",
   "navigation firmware + >=2 IMUs + CAN",
   "FPV / stabilization product (vendor)",
   "documented processor redundancy (counts as C3 + flag)",
   "documented sensor redundancy",
   "autopilot; redundancy not published (ceiling unverified)",
   "autopilot; vendor states single-string / partial redundancy"], "")
out["onboard_compute"] = np.where(d.companion == "True", "yes", "")
out["assurance_claim"] = d.A.replace({"A1 no claim found": "", "A2 qualification claim": "A2 test standard (vendor claim)", "A3 design-assurance claim": "A3 DO-178C/DO-254 (vendor claim)"})
out["redundancy_evidence"] = d.redundancy.replace({"not stated": "", "not stated in available sources": ""})
out["certification_claims"] = d.certification_claims.replace({"none": "", "none stated": "", "not stated": "", "not stated on listing": ""})
out["list_price_usd"] = pd.to_numeric(d.price, errors="coerce").round(2)
out["evidence_url"] = d.source_url
out["source_dataset"] = d.source
order = {"C1": 1, "C2": 2, "C3": 3, "Unknown": 4, "N/A (peripheral)": 5}
out = out.assign(_g=out.evidence_group.ne("Open-source census"), _o=out.c_level.map(order)).sort_values(["_g", "_o", "company", "product"]).drop(columns=["_g", "_o"])
out.to_csv("fc_capability_levels_clean.csv", index=False)
print(out.shape); print(pd.crosstab(out.c_level, out.evidence_group, margins=True).to_string())
print(out.level_reason.value_counts().to_string()); print("processor_redundant:", (out.processor_redundant != "").sum())
print("blank reason:", (out.level_reason == "").sum(), "| dup product_id:", out.product_id.duplicated().sum())
