"""ArduPilot hwdef README 'produced by [Vendor](url)' (+ inherited via include)."""
import re, glob, os, pandas as pd
H = "/home/claude/repos/ap/libraries/AP_HAL_ChibiOS/hwdef/"
def readme_vendor(d):
    p = H+d+"/README.md"
    if not os.path.exists(p): return None
    t = re.sub(r"\s+", " ", open(p, encoding="utf-8", errors="ignore").read()[:2500])
    m = re.search(r"(?:produced|manufactured|made|designed|developed|sold|built|created|offered)(?:\s+and\s+\w+)?\s+(?:in-house\s+)?by\s+(?:the\s+)?\[([^\]]+)\]\(([^)]+)\)", t, re.I)
    if m: return m.group(1).strip(), m.group(2).strip()
    m = re.search(r"(?:produced|manufactured|made|designed|developed|sold|built|created|offered)(?:\s+and\s+\w+)?\s+(?:in-house\s+)?by\s+(?:the\s+)?([A-Z0-9][\w\-\.&'’ ]{1,40}?)(?:[\.,;\(\)]|\s+(?:and|for|in|with|that|which|is|it|team|company)\b)", t)
    if m: return m.group(1).strip(), ""
    return None
rows = []
for d in sorted(os.listdir(H)):
    if not os.path.isdir(H+d): continue
    v = readme_vendor(d); how = "README"
    if not v and os.path.exists(H+d+"/hwdef.dat"):
        inc = re.findall(r"^include\s+\.\./([^/\s]+)/", open(H+d+"/hwdef.dat", encoding="utf-8", errors="ignore").read(), re.M)
        for parent in inc:
            v = readme_vendor(parent)
            if v: how = f"README of included {parent}"; break
    if v: rows.append(("ArduPilot", d, "", v[0], "ArduPilot hwdef README 'produced by'", f"hwdef/{d}/ ({how}) {v[1]}"))
E3 = pd.DataFrame(rows, columns=["source","board","mfr_id","evidence_vendor","evidence_type","evidence_path"])
E = pd.read_csv("repo_vendor_evidence.csv", dtype=str).fillna("")
E = pd.concat([E[E.evidence_type != "ArduPilot hwdef README 'produced by'"], E3]).drop_duplicates()
E.loc[E.evidence_type == "ArduPilot wiki 'produced by'", "evidence_type"] = "ArduPilot wiki 'produced by' (weak: regex on prose)"
E.to_csv("repo_vendor_evidence.csv", index=False)
print(len(E3), "hwdef dirs with README vendor;", E3.evidence_path.str.contains("included").sum(), "inherited")
print(E3.evidence_vendor.value_counts().head(25).to_string())
