# 2026-11-14 cleanup: file names updated to the consolidated names (no version suffixes).
# Where input and output are now the same file, this step's changes are already in the current
# file; re-running re-applies them in place (and any changelog it writes replaces the merged log).
"""2026-11-14: Blue UAS Framework flag + new researched rows + ModalAI re-classification.

Inputs (Drive data/master/):
  fc_master_products.csv
  tier_test_2026-11-13/fc_capability_levels_clean.csv
Outputs:
  fc_master_products.csv            (adds blue_uas_listed, blue_uas_source; 2 new rows)
  fc_capability_levels_clean.csv (2 new rows; VOXL 2 / Flight Core v2 fixes)
  fc_capability_levels_changelog.csv

Official list (bluelist.dcma.mil) could not be opened (DoD certificate not trusted on
this machine), so the flag rests on vendor / reseller / trade-press statements.
"""
import pandas as pd

M = "/mnt/attach/outputs/vv2/fc_master_products.csv"
C = "/mnt/attach/outputs/fc_capability_levels_clean.csv"
p = pd.read_csv(M)
c = pd.read_csv(C)
log = []

# ---------- 1. Blue UAS Framework flag (master) ----------
BLUE = {  # product_id -> (flag, source)
    "board:ARKV6X": ("Y", "https://www.defenseadvancement.com/company/ark-electronics/"),
    "board:ARKPI6X": ("Y", "https://www.defenseadvancement.com/company/ark-electronics/"),
    "board:CUBEORANGEPLUS": ("Y", "https://www.suasnews.com/2026/03/blue-uas-list-evolves-and-nw-blue-is-positioned-for-american-drone-dominance/"),
    "board:CUBEORANGE": ("Y", "https://www.thedronegirl.com/2026/03/19/blue-uas-cleared-list/ (Cube Orange; FD variant via NW Blue)"),
    "board:VOXL2": ("Y", "https://www.modalai.com/blogs/blog/modalai-expands-presence-in-blue-uas-framework-with-new-ndaa-compliant-components"),
    "s6:036": ("Y", "https://www.modalai.com/blogs/blog/modalai-expands-presence-in-blue-uas-framework-with-new-ndaa-compliant-components"),
    "board:MODALAIFCV2": ("Y", "https://www.modalai.com/blogs/blog/modalai-expands-presence-in-blue-uas-framework-with-new-ndaa-compliant-components"),
    "s6:015": ("Y", "https://linkedin.com/company/auterion (Skynode S 'NDAA-compliant, Blue UAS-listed')"),
    "s5:072": ("Y", "https://insideunmannedsystems.com/unusual-machines-fpv-flight-controller-approved-for-blue-uas-framework/"),
    "board:NWBLUEPROH757": ("Y", "https://www.unmannedsystemstechnology.com/company/nw-blue/"),
    "board:AEROCOGITOH7DIGITAL": ("claimed", "https://www.flyingtech.co.uk/wp-content/uploads/2026/04/AeroCogito_H7-Digital_Product-Sheet.pdf (reseller: 'Blue UAS Framework / NDAA compliant design')"),
}
p["blue_uas_listed"] = ""
p["blue_uas_source"] = ""
for pid, (f, s) in BLUE.items():
    assert (p.product_id == pid).sum() == 1, pid
    p.loc[p.product_id == pid, ["blue_uas_listed", "blue_uas_source"]] = [f, s]

# Cube Orange FD = current Cube Orange SKU (HX4-06160), 'FD' = CAN FD -> alias, not a new board
i = p.index[p.product_id == "board:CUBEORANGE"][0]
p.at[i, "notes"] = (str(p.at[i, "notes"]) if pd.notna(p.at[i, "notes"]) else "") + \
    " | alias: 'Cube Orange FD' (HX4-06160; FD = CAN FD, 2x CAN FD) https://www.getfpv.com/cubepilot-the-cube-orange-fd-standard-set-ads-b.html"
log.append(("board:CUBEORANGE", "alias added", "Cube Orange FD = Cube Orange w/ CAN FD; no new row", "https://irlock.com/products/cube-orange"))

# ---------- 2. New researched rows ----------
new_master = [
    dict(product_id="r1114:001", product="Cube Blue H7", company="CubePilot", vendor_raw="CubePilot",
         country="Australia", product_class="Closed / Group 2–3 FC product (researched)", tier="T3",
         tier_detail="T3 redundant autopilot (US-built Cube Orange)", assurance="NDAA / Blue UAS",
         firmware="ArduPilot + PX4 (Cube Orange targets)", mcu="STM32H753 + STM32F103 failsafe",
         imu_count=3, can_ports=2, redundancy="3x IMU, 2x baro, failsafe co-processor, redundant power",
         source="researched 2026-11-14", source_url="https://www.readymaderc.com/products/details/86243-cubepilot-combo-cube-blue-h7-w-ads-b-carrier-board-cube-standard-cable-set",
         confidence="High", notes="reseller spec: 3x redundant IMUs, 2x CAN bus; 'Blue UAS Framework Listed'",
         vendor_verification="R: researched (vendor docs / registry / awards)", registry_only=False,
         blue_uas_listed="Y", blue_uas_source="https://www.readymaderc.com/products/details/86243-cubepilot-combo-cube-blue-h7-w-ads-b-carrier-board-cube-standard-cable-set"),
    dict(product_id="r1114:002", product="VOXL 2 Mini", company="ModalAI", vendor_raw="ModalAI",
         country="United States", product_class="Closed / Group 2–3 FC product (researched)", tier="T4",
         tier_detail="T4 integrated/companion (11 g)", assurance="NDAA / Blue UAS",
         firmware="PX4 / ArduPilot on sensors DSP", mcu="Qualcomm QRB5165",
         imu_count=2, can_ports=0, companion_computer="QRB5165 (15 TOPS)",
         redundancy="2x ICM-42688P but 1 serves PX4, 1 serves apps processor (VIO); no CAN",
         source="researched 2026-11-14", source_url="https://docs.modalai.com/voxl2-mini-feature-matrix/",
         confidence="High", notes="same sensor set as VOXL 2; no CAN capability on VOXL 2 family (ModalAI forum)",
         vendor_verification="R: researched (vendor docs / registry / awards)", registry_only=False,
         blue_uas_listed="Y", blue_uas_source="https://www.thedronegirl.com/2026/03/19/blue-uas-cleared-list/"),
]
p = pd.concat([p, pd.DataFrame(new_master)], ignore_index=True)

base = {k: None for k in c.columns}
new_cap = [
    {**base, "product_id": "r1114:001", "product": "Cube Blue H7", "company": "CubePilot",
     "vendor_verification": "R: researched (vendor docs / registry / awards)", "registry_only": False,
     "hq_country": "Australia", "evidence_group": "Vendor-sourced", "firmware": "ArduPilot + PX4",
     "mcu": "STM32H753", "imu_count": 3, "can_ports": 2, "can_count": 2, "c_level": "C3",
     "c_basis": "reseller spec sheet", "level_reason": "navigation firmware + 3 IMUs + 2 CAN",
     "redundancy_statement": "3x redundant IMUs, 2x redundant barometers, failsafe co-processor",
     "evidence_url": "https://www.readymaderc.com/products/details/86243-cubepilot-combo-cube-blue-h7-w-ads-b-carrier-board-cube-standard-cable-set",
     "source_dataset": "researched 2026-11-14 (Blue UAS pass)", "vendor_type": "Merchant FC vendor",
     "source_type": "datasheet", "c_status": "resolved", "c_range": "C3"},
    {**base, "product_id": "r1114:002", "product": "VOXL 2 Mini", "company": "ModalAI",
     "vendor_verification": "R: researched (vendor docs / registry / awards)", "registry_only": False,
     "hq_country": "United States", "evidence_group": "Vendor-sourced", "firmware": "PX4",
     "mcu": "Qualcomm QRB5165", "imu_count": 2, "can_ports": 0, "can_count": 0, "c_level": "C2",
     "c_basis": "vendor docs + ModalAI staff forum answer",
     "level_reason": "navigation firmware; 1 flight IMU (2nd IMU is for the apps processor/VIO); no CAN on VOXL 2 family",
     "onboard_compute": "QRB5165", "redundancy_statement": "none published; no CAN",
     "evidence_url": "https://docs.modalai.com/voxl2-mini-feature-matrix/ ; https://forum.modalai.com/post/12604",
     "source_dataset": "researched 2026-11-14 (Blue UAS pass)", "vendor_type": "Merchant FC vendor",
     "source_type": "datasheet", "c_status": "resolved", "c_range": "C2 (C3 only with external Flight Core v2)"},
]
c = pd.concat([c, pd.DataFrame(new_cap)], ignore_index=True)
for r in new_cap:
    log.append((r["product_id"], "row added", f"{r['product']} -> {r['c_level']}", r["evidence_url"]))

# ---------- 3. ModalAI fixes (capability file) ----------
def setrow(pid, **kw):
    idx = c.index[c.product_id == pid]
    assert len(idx) == 1, pid
    old = {k: c.at[idx[0], k] for k in kw}
    for k, v in kw.items():
        c.at[idx[0], k] = v
    log.append((pid, "updated", f"{old} -> {kw}", kw.get("evidence_url", "")))

VOXL_URL = "https://docs.modalai.com/voxl2-onboard-sensors ; https://forum.modalai.com/post/12604"
setrow("board:VOXL2", imu_count=2, can_ports=0, c_level="C2", c_status="resolved",
       c_range="C2 (C3 only with external Flight Core v2)",
       level_reason="1 PX4 IMU (U16, sDSP) + 1 apps-processor IMU (U17, VIO); ModalAI: 'no CAN capability on VOXL 2'",
       evidence_url=VOXL_URL)
setrow("s6:036", can_ports=0, c_level="C2", c_status="resolved",
       c_range="C2 (C3 only with external Flight Core v2)",
       level_reason="1 PX4 IMU + 1 apps-processor IMU; no CAN on VOXL 2 (ModalAI forum)",
       evidence_url=VOXL_URL)
setrow("board:MODALAIFCV2", can_ports=1, c_level="C3", c_status="resolved", c_range="C3",
       level_reason="navigation firmware + 2 IMUs + 1 CAN (users pair FC v2 with VOXL 2 for CAN; FC v2 has 1 CAN bus)",
       evidence_url="https://forum.modalai.com/post/8545 ; https://forum.modalai.com/topic/4671/can-support-dropped")

p.to_csv("/home/claude/blue/fc_master_products.csv", index=False)
c.to_csv("/home/claude/blue/fc_capability_levels_clean.csv", index=False)
pd.DataFrame(log, columns=["product_id", "change", "detail", "source"]).to_csv(
    "/home/claude/blue/fc_capability_levels_changelog.csv", index=False)

# summary
b = p[p.blue_uas_listed.isin(["Y", "claimed"])][["product_id", "product", "blue_uas_listed"]]
lv = c.drop_duplicates("product_id").set_index("product_id")["c_level"]
b["c_level"] = b.product_id.map(lv)
print(b.to_string(index=False))
print("\nC-levels before/after (non-duplicate rows):")
print(pd.read_csv(C).c_level.value_counts().to_dict())
print(c.c_level.value_counts().to_dict())
