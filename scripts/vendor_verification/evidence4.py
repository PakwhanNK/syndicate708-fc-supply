"""Pass 4: text-mention evidence for rows that only had name inference.
For each unverified/weak product row, read the repo files for its board(s):
  ArduPilot hwdef.dat comment lines + README/readme.md (first 40 lines)
  INAV target.h USBD_PRODUCT_STRING / TARGET_BOARD_IDENTIFIER / comments
  Betaflight: a config folder whose BOARD_NAME prefix matches (gives a manufacturer ID)
and record whether the assigned company (or an alias) is named there.
"""
import os, re, glob, pandas as pd
from names import toks, group, ALIAS, same

AP = "/home/claude/repos/ap/libraries/AP_HAL_ChibiOS/hwdef"
INAV = "/home/claude/repos/inav/src/main/target"
BF = "/home/claude/repos/bf"

mf = {}
for line in open(f"{BF}/Manufacturers.md", encoding="utf-8", errors="ignore"):
    p = [x.strip() for x in line.split("|")]
    if len(p) > 3 and re.fullmatch(r"[A-Z0-9]{4}", p[1] or ""):
        mf[p[1]] = p[2]
bf_boards = {}
for f in glob.glob(f"{BF}/configs/*/*/config.h"):
    mid = f.split("/")[-3]
    m = re.search(r"#define\s+BOARD_NAME\s+(\S+)", open(f, errors="ignore").read())
    if m: bf_boards[m.group(1).upper()] = mid

def ap_text(b):
    d = f"{AP}/{b}"
    if not os.path.isdir(d): return ""
    out = []
    hw = f"{d}/hwdef.dat"
    if os.path.exists(hw):
        out += [l for l in open(hw, errors="ignore") if l.startswith("#")][:15]
    for r in ("README.md", "readme.md", "Readme.md"):
        if os.path.exists(f"{d}/{r}"):
            out += open(f"{d}/{r}", errors="ignore").readlines()[:40]
    return " ".join(out)

def inav_text(b):
    f = f"{INAV}/{b}/target.h"
    if not os.path.exists(f): return ""
    return " ".join(l for l in open(f, errors="ignore")
                    if re.search(r"USBD_PRODUCT_STRING|TARGET_BOARD_IDENTIFIER|^\s*(\*|//|/\*)", l))

def bf_prefix(b):
    k = re.sub(r"[^A-Z0-9]", "", b.upper())
    best = None
    for name, mid in bf_boards.items():
        n = re.sub(r"[^A-Z0-9]", "", name)
        # same family: share the first 6+ chars (e.g. ATOMRCF405NAVI ~ ATOMRCF405)
        L = 0
        while L < min(len(k), len(n)) and k[L] == n[L]: L += 1
        if L >= 6 and (best is None or L > best[0]): best = (L, name, mid)
    return best

def mentions(company, text, boards=()):
    if not text or not isinstance(company, str): return False
    t = re.sub(r"[^a-z0-9]+", " ", text.lower())
    # drop the board's own name so "Swan" in "Swan-K1" does not count as naming a company
    for b in boards:
        for piece in [re.sub(r"[^a-z0-9]+", " ", b.lower())] + re.split(r"[^a-z0-9]+", b.lower()):
            if len(piece) >= 3: t = re.sub(rf"\b{re.escape(piece)}\w*", " ", t)
    flat = t.replace(" ", "")
    words = [w for w in toks(company) if len(w) >= 3]
    gi = group(company)
    cands = set(words) | (ALIAS[gi] if gi is not None else set())
    for c in cands:
        if len(c) >= 3 and (re.search(rf"\b{re.escape(c)}\b", t) or (len(c) >= 5 and c in flat)):
            return True
    return False

v = pd.read_csv("product_verification.csv")
todo = v[v.status.str.startswith(("UNVERIFIED", "CONSISTENT"))].copy()
rows = []
for _, r in todo.iterrows():
    boards = [b.strip() for b in str(r["product"]).split("|")]
    apt = " ".join(ap_text(b) for b in boards)
    it = " ".join(inav_text(b) for b in boards)
    hit_ap, hit_in = mentions(r.company, apt, boards), mentions(r.company, it, boards)
    who = re.findall(r'(?:produced by|made by|manufactured by|from|linked from|sold by)\s+\[?([A-Z][\w\-\. ]{1,30})', apt)
    bfp = None
    for b in boards:
        x = bf_prefix(b)
        if x and (bfp is None or x[0] > bfp[0]): bfp = x
    bf_vendor = mf.get(bfp[2], bfp[2]) if bfp else None
    bf_ok = same(r.company, bf_vendor) if bf_vendor else None
    ev = []
    if hit_ap: ev.append("ArduPilot hwdef/README names company")
    if hit_in: ev.append("INAV target.h names company")
    if bf_ok: ev.append(f"Betaflight sibling board {bfp[1]} under {bfp[2]} ({bf_vendor})")
    if bf_ok is False: ev.append(f"CHECK: Betaflight sibling {bfp[1]} under {bfp[2]} ({bf_vendor})")
    rows.append(dict(product_id=r.product_id, product=r["product"], company=r.company,
                     old_status=r.status, text_evidence="; ".join(ev),
                     upgraded=bool(hit_ap or hit_in or bf_ok),
                     by_phrase='; '.join(dict.fromkeys(w.strip() for w in who)), ap_snippet=re.sub(r"\s+", " ", apt)[:300]))
out = pd.DataFrame(rows)
out.to_csv("text_mention_evidence.csv", index=False)
print(out.upgraded.value_counts())
print(out[out.text_evidence.str.contains("CHECK")][["product", "company", "text_evidence"]].to_string())
