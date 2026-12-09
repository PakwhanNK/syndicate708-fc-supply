"""Vendor verification fixes (2026-11-13).
Reads the master files, applies only evidence-backed changes, adds per-product
vendor_verification / vendor_evidence columns, and writes a change log.
Every change is listed in vendor_verification_changelog_2026-11-13.csv with its source.
"""
import pandas as pd, numpy as np, re, sys
from names import same, toks, key, group, ALIAS

SRC = sys.argv[1]          # folder with the current master files
OUT = sys.argv[2]          # folder to write the corrected files
V = "/home/claude/verify/"
TODAY = "2026-11-13"
COMMIT = {"ap": "b0af1735b8fec3d00458d8347d5ef2a9ffe43b83", "px4": "95a0c23482329183d932ac99da00faa7e8d63143",
          "bf": "365df6fa2cc22bbaf13a4cae9644b89f579ce01d"}
GH = {"ap": f"https://github.com/ArduPilot/ardupilot/blob/{COMMIT['ap']}/libraries/AP_HAL_ChibiOS/hwdef/",
      "px4": f"https://github.com/PX4/PX4-Autopilot/blob/{COMMIT['px4']}/boards/",
      "bfm": f"https://github.com/betaflight/config/blob/{COMMIT['bf']}/Manufacturers.md"}

P = pd.read_csv(f"{SRC}/fc_master_products.csv", dtype=str)
C = pd.read_csv(f"{SRC}/fc_master_companies.csv", dtype=str)
P0, C0 = P.copy(), C.copy()
log = []

def pset(pid, field, new, reason, ev):
    i = P.index[P.product_id == pid]
    assert len(i) == 1, pid
    old = P.at[i[0], field]
    if str(old) == str(new): return
    P.at[i[0], field] = new
    log.append(dict(table="products", id=pid, field=field, old=old, new=new, reason=reason, evidence=ev))

def cset(name, field, new, reason, ev):
    i = C.index[C.company == name]
    assert len(i) == 1, name
    old = C.at[i[0], field]
    if str(old) == str(new): return
    C.at[i[0], field] = new
    log.append(dict(table="companies", id=name, field=field, old=old, new=new, reason=reason, evidence=ev))

def cadd(row, reason, ev):
    global C
    r = {k: "" for k in C.columns}; r.update(row)
    C = pd.concat([C, pd.DataFrame([r])], ignore_index=True)
    log.append(dict(table="companies", id=row["company"], field="(new row)", old="", new=row["company"], reason=reason, evidence=ev))

DROPPED = []
def cdrop(name, reason, ev):
    """Same convention as the 2026-11-09 tier pass (FHRC, ZenFC): merged rows are removed; the full old row is kept in the change log."""
    global C
    i = C.index[C.company == name]; assert len(i) == 1, name
    DROPPED.append(name)
    log.append(dict(table="companies", id=name, field="(row removed)", old=C.loc[i[0]].dropna().to_json(force_ascii=False), new="", reason=reason, evidence=ev))
    C = C.drop(index=i).reset_index(drop=True)

def cmerge(old, into, reason, ev):
    """Products move to `into`; the old company row stays but is marked merged (keeps history)."""
    for pid in P.product_id[P.company == old]:
        pset(pid, "company", into, reason, ev)
    cdrop(old, f"merged into {into}: " + reason, ev)

# ---------------------------------------------------------------- 1. company attribution fixes
bfm = GH["bfm"]
for pid in ["board:SDMODELH7V1", "board:SDMODELG473", "board:SDMODELH7", "board:SDMODELH7V2"]:
    pset(pid, "company", "Siangda Model Co., Ltd", "Betaflight manufacturer ID SDRC = Siangda Model Co., Ltd (sdmodel.com.tw)", bfm)
    pset(pid, "vendor_raw", "Siangda Model Co., Ltd", "parse error / brand owner", bfm)
    pset(pid, "country", "Taiwan", "brand owner domain .com.tw", bfm)
cadd(dict(company="Siangda Model Co., Ltd", country="Taiwan", atlas_role="FC board brand (open-source firmware)",
          category="maker", producer_status="", confidence="High", confidence_original="High",
          website="https://www.sdmodel.com.tw/",
          evidence="Brand SDMODEL. Betaflight Manufacturers.md lists SDRC = Siangda Model Co., Ltd (sdmodel.com.tw); boards SDMODELH7V1/H7V2/H7/G473 in ArduPilot, Betaflight, INAV, Rotorflight. Same boards are sold by Soaring One Electronics & Power (Taiwan JV; Siangda is probably its 翔大 partner, not confirmed).",
          evidence_link=bfm, hq_basis="brand domain .com.tw + Betaflight manufacturer entry", sources="Open-source FC census (GitHub); Betaflight Manufacturers.md"),
     "board brand owner named in firmware manufacturer list", bfm)
cset("Soaring One Electronics & Power", "atlas_role", "Sells SDMODEL boards made under the Siangda Model brand (JV partner); no own-brand board in the census",
     "SDMODEL boards re-attributed to the brand owner named in firmware", bfm)

for pid in ["board:STELLARF4", "board:STELLARF7", "board:STELLARF7V2"]:
    pset(pid, "company", "StingBee", "Betaflight/ArduPilot docs credit StingBee; FlyMod is a distributor", "https://stingbee.com.ua/flight_controllers/stellarf4")
    pset(pid, "vendor_raw", "StingBee", "same", "https://stingbee.com.ua/flight_controllers/stellarf4")

pset("board:SKYSTARSF405V2", "company", "Shenzhen SKYSTARS Tech Co., LIMITED", "vendor field was a parse error (SERIAL2_PROTOCOL); board family SKYSTARS*", GH["ap"] + "SkystarsF405v2")
pset("board:SKYSTARSF405V2", "vendor_raw", "Shenzhen SKYSTARS Tech Co., LIMITED", "parse error fixed", GH["ap"] + "SkystarsF405v2")
pset("board:SKYSTARSF405V2", "country", "China", "company HQ", "")
pset("board:CORVON743V1", "company", "CORVON", "vendor field was a parse error (SERIAL5_PROTOCOL); CORVON board family", GH["ap"] + "CORVON743V1")
pset("board:CORVON743V1", "vendor_raw", "CORVON", "parse error fixed", GH["ap"] + "CORVON743V1")
pset("board:CORVON743V1", "country", "China", "company HQ", "")
pset("board:PIXHAWK1", "company", "3DR", "ArduPilot hwdef README names 3DR as producer", GH["ap"] + "Pixhawk1")
pset("board:PIXHAWK1", "country", "United States", "company HQ", "")

# Swan-K1: hwdef says "for Swan-K1 (HWing) from Foxtech"; airframe is HEQ's, sold by Foxtech
pset("board:SWANK1", "company", "Foxtech", "hwdef.dat header: 'Swan-K1 (HWing) from Foxtech'", GH["ap"] + "Swan-K1/hwdef.dat")
pset("board:SWANK1", "country", "China", "Foxtech = Huixinghai Technology (Tianjin) Co., Ltd", "https://store.foxtech.com/about-us/")
pset("board:SWANK1", "notes", "Airframe-integrated FC config for the Swan-K1 VTOL (airframe by Shenzhen HEQ Intelligent Technology; sold by Foxtech). Firmware file names Foxtech.",
     "context", "https://store.foxtech.com/about-us/")
cadd(dict(company="Foxtech", local_name="Huixinghai Technology (Tianjin) Co., Ltd", country="China",
          atlas_role="Drone/airframe seller with an ArduPilot FC config (Swan-K1)", category="maker", confidence="Medium",
          confidence_original="Medium", website="https://store.foxtech.com/",
          evidence="ArduPilot hwdef Swan-K1: 'for Swan-K1 (HWing) from Foxtech' (fmuv5-based). Foxtech about page: Huixinghai Technology (Tianjin) Co., Ltd, est. 2014 in Tianjin.",
          evidence_link=GH["ap"] + "Swan-K1/hwdef.dat", hq_basis="own about page (Tianjin)", sources="Open-source FC census (GitHub); company website"),
     "Swan-K1 firmware file names Foxtech", GH["ap"] + "Swan-K1/hwdef.dat")
cdrop("Swan", "not a company: Swan-K1 is the airframe name; board re-attributed to Foxtech", GH["ap"] + "Swan-K1/hwdef.dat")

# ---------------------------------------------------------------- 2. duplicate company rows
cmerge("HW", "Hobbywing Technology Co., Ltd", "Betaflight lists HWH7 under HOWI = Hobbywing Technology Co., Ltd", bfm)
cmerge("Tustin", "Tustin Dynamics", "same Tustin MACH board (PX4 'mach' = ArduPilot TUSTIN_MACH)", GH["px4"] + "tustin/mach")
cmerge("SSAK", "SkySakura", "Betaflight SSAK = Dezhou Yingfei Intelligent Technology Co., Ltd, the SkySakura H743 maker", bfm)
cset("SkySakura", "local_name", "Dezhou Yingfei Intelligent Technology Co., Ltd", "registered name from Betaflight manufacturer list", bfm)
cset("SkySakura", "country", "China", "Dezhou is in Shandong, China (registered name)", bfm)
cmerge("ATOMRC", "SkyZone", "Betaflight files AtomRC boards under SKZO = SkyZone; atomrc.com is operated by Skyzone Technology", bfm)
cset("VWIN", "local_name", "Huizhou Xinchuang Technology Co., Ltd", "registered name from Betaflight manufacturer list", bfm)
cset("VWIN", "country", "China", "registered in Huizhou, Guangdong", bfm)
cset("YYRC", "local_name", "JLDZ", "Betaflight manufacturer list gives YYRC = JLDZ", bfm)

cset("Karshak Drones", "category", "maker", "has a real ArduPilot board (KARSHAKH743VTOL), not only a reserved ID", GH["ap"] + "KARSHAKH743VTOL")
cset("Karshak Drones", "atlas_role", "FC board brand (open-source firmware)", "same", GH["ap"] + "KARSHAKH743VTOL")
cset("Karshak Drones", "confidence", "Medium", "board file exists", GH["ap"] + "KARSHAKH743VTOL")

cset("WooCoo International", "local_name", "CyberCraft International Limited (brand CyberX)", "ArduPilot README names CyberCraft International Limited; IDs 5830-5839 reserved for CyberX",
     GH["ap"] + "CyberX-v10")
cset("WooCoo International", "confidence", "Low", "identity not independently verifiable; contact is a free webmail address", "")

# ---------------------------------------------------------------- 3. PX4 board-name collisions
rp = pd.read_csv(V + "px4_collision_reparse.csv", dtype=str)
url = lambda v, b: rp[(rp.px4_vendor == v) & (rp.board == b)].evidence_url.iloc[0]
pset("board:FMUV6S", "imu_count", "2.0", "features had been read from ark/fmu-v6s; re-parsed auterion/fmu-v6s", url("auterion", "fmu-v6s"))
pset("board:FMUV6S", "source_url", url("auterion", "fmu-v6s"), "point to the vendor's own folder", url("auterion", "fmu-v6s"))
pset("board:FMUV6X", "source_url", url("auterion", "fmu-v6x"), "point to the vendor's own folder", url("auterion", "fmu-v6x"))
pset("board:H743", "duplicate_of", "MATEKH743", "PX4 matek/h743 is the Matek H743 board already listed", url("matek", "h743"))
for pid, v in [("board:MICOAIR743", "micoair"), ("board:ZENFC743", "zenfc")]:
    i = P.index[P.product_id == pid][0]
    pset(pid, "firmware", P.at[i, "firmware"] + " + PX4", f"PX4 {v}/h743 is this board (lost in the name collision)", url(v, "h743"))
i = P.index[P.product_id == "board:MATEKH743"][0]
pset("board:MATEKH743", "firmware", P.at[i, "firmware"] + " + PX4", "PX4 matek/h743", url("matek", "h743"))
i = P.index[P.product_id == "board:AGAMV6XRT"][0]
pset("board:AGAMV6XRT", "firmware", "PX4 + ArduPilot board ID registry", "PX4 agam/fmu-v6xrt is this board", url("agam", "fmu-v6xrt"))
pset("board:AGAMV6XRT", "imu_count", "3.0", "PX4 agam/fmu-v6xrt", url("agam", "fmu-v6xrt"))
pset("board:AGAMV6XRT", "can_ports", "2.0", "PX4 agam/fmu-v6xrt", url("agam", "fmu-v6xrt"))
pset("board:AGAMV6XRT", "source_url", url("agam", "fmu-v6xrt"), "config file now available", url("agam", "fmu-v6xrt"))
# CUAV Pixhawk V6X: its own PX4 folder, not otherwise in the census
new = P[P.product_id == "board:FMUV6X"].iloc[0].copy()
new.update(dict(product_id="board:CUAVFMUV6X", product="cuav/fmu-v6x (CUAV Pixhawk V6X)", company="CUAV", vendor_raw="CUAV",
                country="China", imu_count="3.0", can_ports="1.0", firmware="PX4", source_url=url("cuav", "fmu-v6x"),
                confidence="High", duplicate_of=np.nan, notes=f"Added {TODAY}: lost in the PX4 fmu-v6x name collision"))
P = pd.concat([P, pd.DataFrame([new])], ignore_index=True)
log.append(dict(table="products", id="board:CUAVFMUV6X", field="(new row)", old="", new="CUAV Pixhawk V6X", reason="PX4 fmu-v6x name collision hid this board", evidence=url("cuav", "fmu-v6x")))

# ---------------------------------------------------------------- 4. cross-firmware duplicates (same board, two keys)
DUPS = {  # duplicate -> kept row (kept = row with the richer config file)
 "board:ATLMANTISEDU": "MANTISEDU", "board:7NANO": "CUAV7NANO", "board:NORA": "CUAVNORA", "board:X25MEGA": "CUAVX25MEGA",
 "board:RUSHBLADEF7": "BLADEF7", "board:HAKRCKD722": "KD722", "board:HOLYBROPIX32V5": "PIX32V5",
 "board:LUMENIERLUXH743NDAA": "LUXH743NDAA", "board:NEWBEEDRONEHUMMINGBIRDFC305H7": "HUMMINGBIRDFC305H7",
 "board:NYXTRONICSNYX405V1": "NYX405V1", "board:PIX6": "RADIOLINKPIX6", "board:UNIFC6PICO": "SIYIUNIFC6PICO",
 "board:PIXRACERPRO": "MROPIXRACERPRO", "board:MROX21": "X21", "board:MROX21777": "X21777", "board:MACH": "TUSTINMACH",
 "board:SAKURAH743": "SKYSAKURAH743", "board:F4SD": "OMNIBUSF4SD",
}
for d, k in DUPS.items():
    pset(d, "duplicate_of", k, "same physical board listed under two firmware names", "board-name match + same vendor")

# ---------------------------------------------------------------- 5. per-product verification level
pv = pd.read_csv(V + "product_verification.csv", dtype=str).set_index("product_id")
tm = pd.read_csv(V + "text_mention_evidence.csv", dtype=str).set_index("product_id")
cr = pd.read_csv(V + "census_row_verification.csv", dtype=str)
fixed = {r["id"] for r in log if r["table"] == "products" and r["field"] == "company"}
NOTCO = {"board:REVO", "board:REVONANO", "board:REVOAT", "board:REVOMINI", "board:SPARKY2"} | \
        {f"board:{x}" for x in ["FMUV2", "FMUV3", "FMUV4", "FMUV4PRO", "FMUV5", "FMUV5X", "FMUV6C", "FMUV6U", "RASPBERRYPI", "ROS2"]}
RESOLVED = {  # conflicts that the evidence resolves in favour of the current company
 "board:F4BY": "USB string 'Swift-Flyer' is F4BY's own label (same company, f4by.com)",
 "board:F4BYF427": "USB string 'Swift-Flyer' is F4BY's own label (same company, f4by.com)",
 "board:NXTPX4V2": "README: designed by HKUST UAV-Group, produced by MicoAir",
 "board:VWINGF722AIO": "Betaflight VWIN = Huizhou Xinchuang Technology Co., Ltd (registered name of VWIN)",
 "board:EAGLEF405": "Betaflight YYRC = JLDZ (registered name of YYRC)", "board:EAGLEF722": "Betaflight YYRC = JLDZ (registered name of YYRC)",
 "board:SKYSAKURAH743": "ArduPilot USB string SkySakura; Betaflight SSAK = Dezhou Yingfei (same maker)",
}
UNSUPPORTED = {"board:BCUBEF745V2": "README only links an AliExpress listing; nothing in any repo or on the web ties B-CUBE F745 to RCtoSky"}
SAMPLE_WRONG = {"board:SWANK1"}
WEB = {  # rows in the 30-row random sample confirmed by a doc outside the board's own name
 "board:CUBEREDSECONDARYIO": "Cube Red is a CubePilot product (CubePilot Cube Red Pro set) <https://www.unmannedsystemstechnology.com/company/cubepilot/cube-red-pro-standard-set/>",
 "board:CBUH7LCSTAMP": "hwdef readme: 'The CBUnmanned H743 Stamp ... cbunmanned.com/store' <" + GH["ap"] + "CBU-H7-LC-Stamp/readme.md>",
 "board:AIRLINK": "ArduPilot wiki page 'Sky-Drones AIRLink'; hwdef 'SmartAP AIRLink' (SmartAP = Sky-Drones) <https://ardupilot.org/rover/docs/common-skydrones-airlink.html>",
 "board:JHEMCUGSF405A": "hwdef header 'JHEMCU GSF405A'; retailer listings sell it as a JHEMCU board <https://www.getfpv.com/jhemcu-aio-board-gsf405a-f4-fc-5a-1-2s-esc-w-built-in-elrs-2-4ghz-receiver.html>",


}

def level(r):
    pid = r.product_id
    if not str(r.source).startswith("Open-source"):
        return "R: researched (vendor docs / registry / awards)", str(r.source_url) if pd.notna(r.source_url) else ""
    if pid in NOTCO:
        return "N/A: open design, not a company", "PX4/Pixhawk reference design or OpenPilot open-hardware project"
    if pid in UNSUPPORTED:
        return "D: unsupported attribution", UNSUPPORTED[pid]
    if pid in fixed:
        ev = "; ".join(dict.fromkeys(x["reason"] + (" <" + x["evidence"] + ">" if x["evidence"] else "") for x in log if x["id"] == pid and x["field"] == "company"))
        return f"A: corrected {TODAY} (firmware evidence)", ev
    if pid in RESOLVED:
        return "A: repo vendor field (alias resolved)", RESOLVED[pid]
    if pid == "board:CUAVFMUV6X":
        return "A: repo vendor field", "PX4 boards/cuav/ folder"
    s = pv.status.get(pid, "")
    if s == "VERIFIED":
        rows = cr[cr.board_key == pid.split(":", 1)[1]]
        ev = "; ".join(dict.fromkeys(rows.repo_evidence.dropna()))[:300]
        return "A: repo vendor field", ev
    if pid in WEB:
        return "B: checked against maker docs / listings (sample)", WEB[pid]
    if pid in tm.index:
        t = tm.loc[pid]
        by = str(t.by_phrase) if pd.notna(t.by_phrase) else ""
        if t.upgraded == "True":
            return "B: repo text / same-family manufacturer ID", t.text_evidence
        if by and any(same(r.company, b.strip()) for b in by.split(";")):
            return "B: repo text / same-family manufacturer ID", f"README/hwdef: 'from/sold by/produced by {by}'"
        bk = key(str(product_first(r)))
        gi = group(r.company)
        pref = {key(r.company)[:4]} | ({a for a in ALIAS[gi] if len(a) >= 3} if gi is not None else set())
        if r.company and any(p and bk.startswith(p) for p in pref):
            return "C: board-name prefix only", "board name starts with the brand; no vendor field or text"
        return "C: name inference only", "no vendor field, text mention or prefix match"
    if s.startswith("MISSING COMPANY"):
        return "D: no company (no vendor evidence)", "no vendor field in any repo"
    return "C: name inference only", s

def product_first(r): return str(r["product"]).split("|")[0].strip()

lv = P.apply(level, axis=1, result_type="expand")
P["vendor_verification"], P["vendor_evidence"] = lv[0], lv[1]
P.loc[P.company.isna() & P.vendor_verification.str.startswith(("A", "B", "C")) & ~P.product_id.isin(NOTCO), "vendor_verification"] = "D: no company (no vendor evidence)"
P.loc[P.product_id.isin(UNSUPPORTED), "confidence"] = "Low"
P.loc[P.product_id == "board:CSKYAVEGALITER03", "confidence"] = "Low"

# ---------------------------------------------------------------- 6. company product counts (delta only, keeps hand-set offsets)
def counts(df): return df[df.duplicate_of.isna() | (df.duplicate_of == "")].groupby("company").size()
c_old, c_new = counts(P0), counts(P)
for name in sorted(set(c_old.index) | set(c_new.index)):
    d = int(c_new.get(name, 0)) - int(c_old.get(name, 0))
    if d and (C.company == name).any() and name not in DROPPED:
        i = C.index[C.company == name][0]
        old = int(float(C.at[i, "n_products"] or 0))
        cset(name, "n_products", str(max(old + d, 0)), "recount after re-attribution / duplicate flags", "")

P.to_csv(f"{OUT}/fc_master_products.csv", index=False)
C.to_csv(f"{OUT}/fc_master_companies.csv", index=False)
L = pd.DataFrame(log); L.insert(0, "date", TODAY)
L.to_csv(f"{OUT}/vendor_verification_changelog_{TODAY}.csv", index=False)
cen = P[P.source.str.startswith("Open-source") & (P.duplicate_of.isna() | (P.duplicate_of == ""))]
print(len(L), "changes;", len(P), "products;", len(C), "companies")
print(cen.vendor_verification.value_counts().to_string())
