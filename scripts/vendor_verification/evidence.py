"""Independent vendor evidence per firmware board, read straight from the pinned repos."""
import os, re, glob, pandas as pd
R = "/home/claude/repos/"
rows = []
# Betaflight Manufacturers.md
mf = {}
for line in open(R+"bf/Manufacturers.md", encoding="utf-8"):
    m = re.match(r"\|\s*([A-Z0-9]{4})\s*\|\s*([^|]+?)\s*\|", line)
    if m and m.group(1) != "Manu": mf[m.group(1)] = m.group(2).strip().strip("'")
# Betaflight: configs/<MFR>/<BOARD>/config.h
for p in glob.glob(R+"bf/configs/*/*/config.h"):
    mfr, board = p.split("/")[-3], p.split("/")[-2]
    t = open(p, encoding="utf-8", errors="ignore").read()
    m = re.search(r'#define\s+MANUFACTURER_ID\s+(\w+)', t); mid = m.group(1) if m else mfr
    rows.append(("Betaflight", board, mid, mf.get(mid, ""), "Betaflight manufacturer_id (Manufacturers.md)", f"configs/{mfr}/{board}/config.h"))
# Rotorflight: configs/<MFR>-<BOARD>.config
for p in glob.glob(R+"rf/configs/*.config"):
    f = os.path.basename(p)[:-7]; mid, board = f.split("-", 1)
    t = open(p, encoding="utf-8", errors="ignore").read()
    m = re.search(r"manufacturer_id\s+(\w+)", t); mid2 = m.group(1) if m else mid
    rows.append(("Rotorflight", board, mid2, mf.get(mid2, ""), "Rotorflight manufacturer_id (Betaflight list)", "configs/"+os.path.basename(p)))
# PX4: boards/<vendor>/<board>
for d in glob.glob(R+"px4/boards/*/*/"):
    v, b = d.rstrip("/").split("/")[-2:]
    rows.append(("PX4", b, v, v, "PX4 boards/<vendor> folder", f"boards/{v}/{b}"))
# ArduPilot: hwdef USB manufacturer + wiki 'produced by'
wiki = {}
for p in glob.glob(R+"apwiki/common/source/docs/common-*.rst"):
    t = open(p, encoding="utf-8", errors="ignore").read()
    head = t[:2500]
    m = re.search(r"(?:produced|manufactured|made|designed|developed|sold|built|created)\s+(?:in-house\s+)?by\s+(?:`)?([A-Z0-9][\w\-\.&'’ ]{1,45}?)(?:[`<\.,;\(]|\s+(?:and|for|in|with|that|which|is|it)\b)", head)
    if not m: m = re.search(r"(?:autopilot|flight controller|controller)\s+(?:from|by)\s+(?:`)?([A-Z0-9][\w\-\.&'’ ]{1,40}?)(?:[`<\.,;\(]|\s+(?:and|for|in|with|that|which|is)\b)", head)
    labels = re.findall(r"labeled\s+[\"“'`]+([\w\-\.]+)", t) + re.findall(r"sub-folders?\s+labell?ed\s+[\"“'`]*([\w\-\.]+)", t)
    for L in set(labels): wiki.setdefault(L.lower(), []).append((m.group(1).strip() if m else "", os.path.basename(p)))
for d in glob.glob(R+"ap/libraries/AP_HAL_ChibiOS/hwdef/*/"):
    b = d.rstrip("/").split("/")[-1]; usb = ""; hdr = ""
    for fn in ("hwdef.dat", "hwdef-bl.dat"):
        if os.path.exists(d+fn):
            t = open(d+fn, encoding="utf-8", errors="ignore").read()
            m = re.search(r'^USB_STRING_MANUFACTURER\s+"([^"]+)"', t, re.M)
            if m and not usb: usb = m.group(1)
    if usb and usb.lower() not in ("ardupilot",) and not usb.upper().startswith(("ORBIT","AOCODA-RC-H")) or usb.startswith("Aocoda"):
        rows.append(("ArduPilot", b, "", usb, "ArduPilot hwdef USB_STRING_MANUFACTURER", f"libraries/AP_HAL_ChibiOS/hwdef/{b}/hwdef.dat"))
    for v, page in wiki.get(b.lower(), []):
        if v: rows.append(("ArduPilot", b, "", v, "ArduPilot wiki 'produced by' on board page", "ardupilot_wiki/"+page))
# INAV: no vendor field — record target only (vendor resolved by cross-match later)
for d in glob.glob(R+"inav/src/main/target/*/"):
    rows.append(("INAV", d.rstrip("/").split("/")[-1], "", "", "INAV target (no vendor field)", "src/main/target/"+d.rstrip("/").split("/")[-1]))
E = pd.DataFrame(rows, columns=["source","board","mfr_id","evidence_vendor","evidence_type","evidence_path"])
E.to_csv("repo_vendor_evidence.csv", index=False)
print(E.groupby(["source","evidence_type"]).size().to_string())
print("BF/RF rows with unknown mfr id:", ((E.source.isin(["Betaflight","Rotorflight"]))&(E.evidence_vendor=="")).sum())
print(E[E.evidence_type.str.contains("wiki")].evidence_vendor.value_counts().head(40).to_string())
