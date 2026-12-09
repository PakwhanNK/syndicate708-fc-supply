"""ArduPilot: board ID -> reserving company (board_types.txt ranges); registry rows too."""
import re, glob, os, pandas as pd
R = "/home/claude/repos/ap/"
txt = open(R+"Tools/AP_Bootloader/board_types.txt", encoding="utf-8").read().splitlines()
ids, ranges = {}, []
for i, l in enumerate(txt):
    m = re.match(r"\s*(AP_HW_|TARGET_HW_)?([\w\-\.]+)\s+(\d+)", l)
    if m and not l.startswith("#"): ids[(m.group(1) or "") + m.group(2)] = int(m.group(3)); ids[m.group(2)] = int(m.group(3))
    m = re.match(r"\s*#\s*IDs?\s+(\d+)\s*(?:-|–|~|to)\s*(\d+)\s+(?:are\s+)?(?:reserved\s+)?for\s+(.+?)\s*$", l, re.I)
    if m: ranges.append((int(m.group(1)), int(m.group(2)), m.group(3).strip()))
def owner(i):
    for a, b, v in ranges:
        if a <= i <= b or a <= i - 10000 <= b: return v   # +10000 = OpenDroneID variants
    return ""
rows = []
for d in glob.glob(R+"libraries/AP_HAL_ChibiOS/hwdef/*/"):
    b = os.path.basename(d.rstrip("/")); t = ""
    for fn in ("hwdef.dat",):
        if os.path.exists(d+fn): t = open(d+fn, encoding="utf-8", errors="ignore").read()
    m = re.search(r"^APJ_BOARD_ID\s+(\S+)", t, re.M)
    if not m: continue
    v = m.group(1); i = int(v) if v.isdigit() else ids.get(v, ids.get(v.replace("AP_HW_",""), None))
    if i is not None and owner(i): rows.append(("ArduPilot", b, str(i), owner(i), "ArduPilot board ID reserved-range owner (board_types.txt)", f"hwdef/{b}: APJ_BOARD_ID {v}"))
for name, i in ids.items():
    if name.startswith(("AP_HW_","TARGET_HW_")) and owner(i):
        rows.append(("ArduPilot board ID registry", name.replace("AP_HW_","").replace("TARGET_HW_",""), str(i), owner(i), "board_types.txt reserved-range owner", f"board_types.txt id {i}"))
E2 = pd.DataFrame(rows, columns=["source","board","mfr_id","evidence_vendor","evidence_type","evidence_path"]).drop_duplicates()
E = pd.concat([pd.read_csv("repo_vendor_evidence.csv", dtype=str).fillna(""), E2])
# wiki rows from the improved map
W = pd.read_csv("ap_wiki_map.csv", dtype=str).fillna("")
E = E[~E.evidence_type.str.contains("wiki")]
w1 = W[W.produced_by != ""].assign(source="ArduPilot", mfr_id="", evidence_vendor=W.produced_by, evidence_type="ArduPilot wiki 'produced by'", evidence_path="ardupilot_wiki/"+W.page)
w2 = W[W.display != ""].assign(source="ArduPilot", mfr_id="", evidence_vendor=W.display, evidence_type="ArduPilot wiki index display name (weak)", evidence_path="ardupilot_wiki/"+W.page)
E = pd.concat([E, w1[E.columns], w2[E.columns]]).drop_duplicates()
E.to_csv("repo_vendor_evidence.csv", index=False)
print(len(ranges), "reserved ranges;", E.groupby(["source","evidence_type"]).size().to_string())
