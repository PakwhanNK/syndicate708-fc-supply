# 2026-11-14 cleanup: file names updated to the consolidated names (no version suffixes).
# Where input and output are now the same file, this step's changes are already in the current
# file; re-running re-applies them in place (and any changelog it writes replaces the merged log).
"""Build the FC master files (2026-11-09).

Seeds two master tables from everything gathered so far:
  fc_master_companies.csv  one row per company in the Flight Controller Atlas
  fc_master_products.csv   one row per FC product: open-source census boards (with the 13 step-4 fixes),
                           closed / in-house makers (step 5), Group 2-3 and certified products (step 6),
                           and flight computers found in federal spending (USAspending)
  fc_master_countries.csv  country metadata the Atlas map needs
Also writes fc_board_flags.csv (the board flags with the step-4 fixes applied; the original is untouched).

From now on the master files are the source of truth; build_atlas_from_master.py turns them into the Atlas.
"""
import json, re, csv, collections
import pandas as pd

ATLAS_HTML = "/home/claude/atlas/index.html"          # published Atlas v23, used once as the seed
U = "/mnt/user-data/uploads/Industry Capstone/data/fc_flags/"
STEP6 = "/mnt/user-data/outputs/T3T4T5_fc_products_PARTIAL.csv"   # in_atlas already refreshed
OUT = "/home/claude/master/"

def nn(v):
    return "" if v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip().lower() == "nan" else str(v).strip()
norm = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower())

# ---------------- Atlas seed ----------------
html = open(ATLAS_HTML, encoding="utf-8").read()
i = html.index("const DATA = ") + len("const DATA = "); j = html.index("\n", i)
D = json.loads(html[i:j].rstrip().rstrip(";"))
COMP = [x for c in D["countries"] for x in c["companies"]]
BY_NORM = {norm(x["name"]): x["name"] for x in COMP}

# ---------------- 1. board flags + step-4 fixes ----------------
B = pd.read_csv(U + "fc_board_flags.csv")
for _c in ["verified", "verifier_notes", "size_rough", "group_range_rough", "size_basis", "complexity_rule", "assurance", "assurance_basis", "complexity_tier"]:
    B[_c] = B[_c].astype(object).where(B[_c].notna(), "")
B["duplicate_of"] = ""
fixes = []
def fix(key, why, **kv):
    m = B.board_key == key
    assert m.sum() == 1, key
    for k, v in kv.items():
        B.loc[m, k] = v
    B.loc[m, "verified"] = "yes (step-4 spec check, 2026-11-09)"
    B.loc[m, "verifier_notes"] = why
    fixes.append((key, why))

T4 = dict(complexity_tier="T4 integrated/companion", companion_computer=True,
          complexity_rule="manual fix: integrated companion computer per vendor docs (name rule missed it)")
fix("GREENSIGHTULTRABLUE", "integrated NVIDIA Jetson SOM -> T4", **T4)
fix("AIRLINK", "integrated AI mission computer + LTE -> T4", **T4)
fix("SMARTAPAIRLINK", "same board as AIRLINK -> T4; duplicate", duplicate_of="AIRLINK", **T4)
fix("AIRVOLUTEDCS2", "integrated NVIDIA Jetson Orin NX -> T4", **T4)
fix("ARKV6S", "single IMU, no companion; 'V6S' falsely matched Skynode S -> T2",
    complexity_tier="T2 basic autopilot", companion_computer=False, imu_count=1,
    complexity_rule="manual fix: navigation firmware, 1 IMU, no companion")
fix("ARKFPV", "vendor lists 1 IMU (IIM-42653); probe alternatives inflated the count", imu_count=1)
fix("JFB100", "vendor datasheet: 3 IMUs (census had 2; swapped with JFB110)", imu_count=3)
fix("JFB110", "vendor datasheet: 2 IMUs (census had 3; swapped with JFB100)", imu_count=2)
fix("N7", "vendor: dual IMU (census had 3 from PX4 sensor-start alternatives)", imu_count=2)
fix("X25EVO", "duplicate key of CUAVX25EVO; CUAVX25EVO values kept", duplicate_of="CUAVX25EVO")
fix("CUBEPURPLE", "ground-vehicle board (boat/car/rover); excluded from aircraft size analysis",
    size_rough="N/A (ground vehicle)", group_range_rough="N/A", size_basis="manual fix: ground-vehicle board")
fix("FMUV6S", "Skynode S targets small quads; IO/CAN rule over-called Heavy-capable",
    size_rough="Medium", group_range_rough="G1–2", size_basis="manual fix: vendor positions Skynode S for small sUAS")
# X7PRO: flagged only (the issue file asks for a re-parse, not a value)
m = B.board_key == "X7PRO"
B.loc[m, "verifier_notes"] = "open: same family as CUAVX7 (Heavy-capable) but parsed Medium; re-check IOMCU/CAN parse"
fixes.append(("X7PRO", "flagged for re-parse, value unchanged"))

# re-apply the T3 rule where IMU counts changed (ArduPilot/PX4 + >=2 IMUs + >=1 CAN)
for key in ["ARKFPV", "JFB100", "JFB110", "N7"]:
    m = B.board_key == key; r = B[m].iloc[0]
    if str(r.complexity_tier).startswith(("T2", "T3")):
        nav = any(f in str(r.firmware) for f in ["ArduPilot", "PX4"])
        t3 = nav and r.imu_count >= 2 and (r.can_ports or 0) >= 1
        new = "T3 redundant autopilot" if t3 else "T2 basic autopilot"
        if new != r.complexity_tier:
            B.loc[m, "complexity_tier"] = new
            B.loc[m, "complexity_rule"] = "re-applied rule after IMU fix: " + ("ArduPilot/PX4 + >=2 IMUs + CAN" if t3 else "navigation firmware, <2 IMUs or no CAN")
            B.loc[m, "verifier_notes"] = B.loc[m, "verifier_notes"] + f"; tier now {new[:2]}"
# JAE JFB: MIL-STD-810 / DO-160G tested (not certified) -> new assurance level
for key in ["JFB100", "JFB110"]:
    m = B.board_key == key
    B.loc[m, "assurance"] = "Industrial-qualified"
    B.loc[m, "assurance_basis"] = "tested to MIL-STD-810 and DO-160G procedures (vendor), not certified"
B.to_csv(OUT + "fc_board_flags.csv", index=False)

# ---------------- vendor -> Atlas company ----------------
ALIAS = {"JHEMCU": "Shenzhen Jinhang Electronic Co., Ltd", "BROTHERHOBBY": "Brotherhobby Co., Ltd",
         "CBUnmanned H743 Stamp": "CB Unmanned", "CyberCraft International Limited": "WooCoo International",
         "Droneer": "Shenzhen Zhimu Technology Co., Ltd", "Karshak": "Karshak Drones", "NarinFC": "VOLOLAND CO., LTD",
         "NarinFC-H5 VOLOLAND CO., LTD": "VOLOLAND CO., LTD", "VOLOLAND Inc.": "VOLOLAND CO., LTD", "Orqa Ltd": "Orqa",
         "RadioLink Electronic Ltd": "RadioLink", "SAAM": "Saam Drones", "Skystars": "Shenzhen SKYSTARS Tech Co., LIMITED",
         "UAV-DEV GmbH Webshop": "UAV-DEV GmbH", "BrainFPV website": "BrainFPV",
         "JAE (Japan Aviation Electronics)": "Japan Aviation Electronics (JAE)", "Siangda Model Co., Ltd": "Soaring One Electronics & Power",
         "F4BY flight controller shop": "F4BY Team",
         "JIYI (Jiyi Robotics)": "JIYI (Shanghai Jiyi Intelligent)", "VK-FLY (Shenzhen)": "VK-Fly (Beijing Weike Zhifei)"}
NOT_A_VENDOR = {"OpenPilot", "BRD_ALT_CONFIG", "SERIAL2_PROTOCOL", "SERIAL5_PROTOCOL", "Open reference design (Pixhawk/PX4 FMU)", "PX4 project boards", "CLNE"}
def atlas_name(v):
    v = nn(v)
    if not v or v in NOT_A_VENDOR: return ""
    if v in ALIAS: return ALIAS[v]
    return BY_NORM.get(norm(v), "")

# ---------------- shared helpers ----------------
def tier_code(t):
    t = nn(t)
    m = re.match(r"T([1-5])", t)
    if m and "/" not in t[:5]: return "T" + m.group(1)
    if t.startswith("T2/T3"): return "T2–T3"
    if t.startswith("N/A"): return "N/A"
    if "in-house" in t: return "Unknown (in-house)"
    return "Unknown"
CONF3 = {"high": "High", "medium-high": "Medium", "medium": "Medium", "medium-low": "Low", "low-medium": "Low", "low": "Low", "weak": "Low", "strong": "High"}
def conf3(v): return CONF3.get(nn(v).lower(), "")
def group_from_text(*texts):
    """Largest UAS group a product is stated to fly, from 'Group N' or a weight in kg/lb. Blank if not stated."""
    t = " ".join(nn(x) for x in texts)
    g = [int(x) for x in re.findall(r"Group\s*([1-5])", t, re.I)]
    kg = [float(x.replace(",", "")) for x in re.findall(r"(\d[\d,]*(?:\.\d+)?)\s*kg", t, re.I)]
    kg += [float(x.replace(",", "")) * 0.4536 for x in re.findall(r"(\d[\d,]*(?:\.\d+)?)\s*lb", t, re.I)]
    for w in kg:
        g.append(1 if w <= 9.1 else 2 if w <= 25 else 3 if w <= 600 else 4)
    if not g: return ""
    m = max(g); return "G4+" if m >= 4 else f"G{m}"
BOARD_GROUP = {"G1": "G1", "G1–2": "G2", "G1–3": "G3"}

P = []
def prod(**kv):
    base = dict(product_id="", product="", company="", vendor_raw="", country="", product_class="", tier="", tier_detail="",
                assurance="", size="", group_max="", group_basis="", firmware="", mcu="", imu_count="", can_ports="",
                companion_computer="", redundancy="", certification_claims="", platforms_or_target="", price_usd="",
                source="", source_url="", confidence="", duplicate_of="", notes="")
    base.update({k: nn(v) if not isinstance(v, (int, float)) or isinstance(v, bool) else v for k, v in kv.items()})
    P.append(base)

# ---------------- 2a. open-source census boards ----------------
SPEC = pd.read_csv(U + "fc_board_specs_PARTIAL.csv").set_index("board_key")
for _, r in B.iterrows():
    sp = SPEC.loc[r.board_key] if r.board_key in SPEC.index else None
    spec = lambda c: nn(sp[c]) if sp is not None and c in sp and nn(sp[c]) else ""
    prod(product_id="board:" + r.board_key, product=r.boards, company=atlas_name(r.vendor), vendor_raw=r.vendor,
         country=nn(r.hq_country), product_class="Open-source firmware board", tier=tier_code(r.complexity_tier),
         tier_detail=r.complexity_tier, assurance=r.assurance, size=r.size_rough,
         group_max=BOARD_GROUP.get(nn(r.group_range_rough), "N/A" if nn(r.group_range_rough) == "N/A" else ""),
         group_basis="board flags (rough: size rule)" if nn(r.group_range_rough) else "",
         firmware=r.firmware, mcu=r.mcu, imu_count="" if pd.isna(r.imu_count) else int(r.imu_count),
         can_ports="" if pd.isna(r.can_ports) else int(r.can_ports), companion_computer=str(bool(r.companion_computer)).lower() if not pd.isna(r.companion_computer) else "",
         certification_claims=spec("certification_claims"), platforms_or_target=spec("stated_use_or_max_takeoff_weight"),
         price_usd=spec("price_usd"), source="Open-source FC census (board flags v2)", source_url=nn(r.evidence_urls).split(" ")[0],
         confidence={"high": "High", "medium": "Medium", "low": "Low"}.get(nn(r.parse_confidence).lower(), ""),
         duplicate_of=r.duplicate_of, notes=nn(r.verifier_notes))

# ---------------- 2b. step 6 products (Group 2-3 and certified) ----------------
S6 = pd.read_csv(STEP6)
s6_companies = set()
for k, r in S6.iterrows():
    ia = nn(r.in_atlas)
    m = re.match(r"yes \((.+?)(?:, added Nov 9|; census board.*)?\)$", ia)
    comp = m.group(1) if m and m.group(1) in {x["name"] for x in COMP} else ALIAS.get(r.company) or atlas_name(r.company) or BY_NORM.get(norm(r.company), "")
    if comp == "China sweep" or not comp:
        comp = BY_NORM.get(norm(r.company), "") or next((x["name"] for x in COMP if norm(x["name"]).startswith(norm(r.company)[:8])), "")
    s6_companies.add(comp or r.company)
    t = tier_code(r.tier); c = conf3(r.confidence)
    nd = nn(r.ndaa_or_blue_uas).lower()
    assurance = ("Military / certified-class" if t == "T5" and c in ("High", "Medium") else
                 "NDAA / Blue UAS" if ("blue uas" in nd or nd.startswith("ndaa")) else "Commercial")
    prod(product_id=f"s6:{k+1:03d}", product=r["product"], company=comp, vendor_raw=r.company, country=r.country,
         product_class="Closed / Group 2–3 FC product (step 6)", tier=t, tier_detail=r.tier_basis, assurance=assurance,
         group_max=group_from_text(r.target_aircraft, r.known_platforms_or_customers), group_basis="stated target aircraft",
         redundancy=r.redundancy, certification_claims=r.certification_claims,
         platforms_or_target="; ".join(x for x in [nn(r.target_aircraft), nn(r.known_platforms_or_customers)] if x),
         price_usd=r.price_usd, source="T3–T5 FC product research (step 6)", source_url=r.source_url, confidence=c, notes=r.notes)

# ---------------- 2c. step 5 closed / in-house makers (only where step 6 has nothing) ----------------
S5 = pd.read_csv(U + "step5_closed_makers_filled.csv")
OPEN_ECO = {"Hexsoon": "open-ecosystem vendor (ships CubePilot boards); moved out of the closed-maker list",
            "Rotor Riot": "open-source Betaflight board (Blue UAS); moved out of the closed-maker list"}
S5_TIER = {}
for k, r in S5.iterrows():
    t = tier_code(r.complexity_tier); S5_TIER[r.company] = t
    if r.company in s6_companies or not nn(r.fc_products) or t == "Unknown": continue
    c = conf3(r.spec_confidence)
    cls = "Open-ecosystem (reclassified)" if r.company in OPEN_ECO else "Closed / in-house FC (step 5)"
    prod(product_id=f"s5:{k+1:03d}", product=r.fc_products, company=r.company if r.company in {x['name'] for x in COMP} else BY_NORM.get(norm(r.company), r.company),
         vendor_raw=r.company, country=r.country, product_class=cls, tier=t, tier_detail=nn(r.complexity_tier),
         assurance="Military / certified-class" if t == "T5" and c in ("High", "Medium") else ("Unknown" if t.startswith("Unknown") else "Commercial"),
         group_max=group_from_text(r.supported_aircraft_size), group_basis="stated aircraft size", redundancy=r.redundancy,
         certification_claims=r.certification_claims, platforms_or_target=r.supported_aircraft_size, price_usd=r.price_usd,
         source="Closed-maker research (step 5)", source_url=r.spec_source_url, confidence=c,
         notes="; ".join(x for x in [OPEN_ECO.get(r.company, ""), nn(r.notes)] if x))

# ---------------- 2d. flight computers in federal spending ----------------
AW = "https://www.usaspending.gov/award/"
for pid, product, comp, country, group, gb, plat, url, conf, note in [
    ("usa:001", "Hybrid Flight Control Computer (HFLCC)", "BAE Systems Controls", "United States", "Crewed", "crewed military aircraft (USAF)", "USAF; platform not named in the award", AW + "CONT_AWD_FA823222F0097_9700_FA823222D0006_9700", "High", "PSC 6615 awards $82.5M FY21–26"),
    ("usa:002", "Computer, flight control (NSN 6615-01-668-3654, PN 100-602542-003)", "CMC Electronics", "Canada", "Crewed", "DLA aircraft spares", "DLA spares; aircraft not named", AW + "CONT_AWD_SPRRA124C0023_9700_-NONE-_-NONE-", "Medium", "Bought via Canadian Commercial Corp., $141M; maker inferred from the CMC part-number prefix"),
    ("usa:003", "Computer, flight VSM (vehicle systems management)", "Abaco Systems", "United States", "G4+", "General Atomics aircraft (MQ-9 / MQ-1C class are Group 4–5)", "General Atomics (PSC 1550 subawards, 2020–21)", "", "High", "Only flight computer named outright in PSC 1550 subawards; includes an obsolescence buy")]:
    prod(product_id=pid, product=product, company=comp, vendor_raw=comp, country=country, product_class="Flight computer in federal spending (USAspending)",
         tier="T5", tier_detail="defense flight-control computer", assurance="Military / certified-class", group_max=group, group_basis=gb,
         platforms_or_target=plat, source="USAspending (federal awards + subawards, FY21–26)", source_url=url, confidence=conf, notes=note)

PR = pd.DataFrame(P)
PR.to_csv(OUT + "fc_master_products.csv", index=False)

# ---------------- 3. companies ----------------
TIER_RANK = {"T5": 5, "T4": 4, "T3": 3, "T2–T3": 2.5, "T2": 2, "T1": 1}
AS_RANK = {"Military / certified-class": 5, "NDAA / Blue UAS": 4, "Industrial-qualified": 3, "Commercial": 2, "Hobby": 1}
G_RANK = {"Crewed": 0, "G1": 1, "G2": 2, "G3": 3, "G4+": 4}
live = PR[PR.duplicate_of == ""]
rows = []
for c in D["countries"]:
    for x in c["companies"]:
        p = live[live.company == x["name"]]
        tiers = [t for t in p.tier if t in TIER_RANK]
        top = max(tiers, key=TIER_RANK.get) if tiers else (S5_TIER.get(x["name"], "") if S5_TIER.get(x["name"], "").startswith("Unknown (in-house)") else "")
        top_src = ""
        if tiers:
            top_src = "; ".join(sorted(set(p[p.tier == top].source)))
        elif top:
            top_src = "Closed-maker research (step 5)"
        asr = [a for a in p.assurance if a in AS_RANK]
        gs = [g for g in p.group_max if g in G_RANK]
        fw = x.get("fw") or {}
        rows.append(dict(
            company=x["name"], local_name=x.get("local", ""), country=x["country"], atlas_role=x["role"], category=x["cat"],
            producer_status=x["cert"], confidence=conf3(x["confidence"]) or x["confidence"], confidence_original=x["confidence"],
            top_tier=top, top_tier_source=top_src,
            assurance=max(asr, key=AS_RANK.get) if asr else "",
            group_max=max(gs, key=G_RANK.get) if gs else "",
            n_products=len(p), n_open_boards=int((p.product_class == "Open-source firmware board").sum()),
            fw_boards=fw.get("boards", ""), fw_ArduPilot=fw.get("ArduPilot", ""), fw_PX4=fw.get("PX4", ""), fw_Betaflight=fw.get("Betaflight", ""),
            fw_INAV=fw.get("INAV", ""), fw_Rotorflight=fw.get("Rotorflight", ""), fw_registry=fw.get("registry", ""),
            mcu_summary=x.get("mcu", ""), website=x.get("website", ""), evidence=x["evidence"], evidence_link=x.get("link", ""),
            hq_basis=x.get("hq", ""), hq_link=x.get("hqlink", ""), sources="; ".join(x["sources"]), n_sources=len(x["sources"]),
            active=x.get("active", ""), last_product_year=x.get("lastYear", "")))
CO = pd.DataFrame(rows)
# step-5 reclassifications (closed-maker list review)
m = CO.company == "Hexsoon"
CO.loc[m, ["atlas_role", "category", "producer_status"]] = ["Drone kit maker, ships CubePilot FCs (no own FC found)", "buyer", "none"]
CO.loc[m, "evidence"] = CO.loc[m, "evidence"] + " Step 5: no own FC found; EDU-450/650 kits ship with a CubePilot carrier and Cube."
m = CO.company == "Rotor Riot"
CO.loc[m, "evidence"] = CO.loc[m, "evidence"].str.replace("No public open-source board definition found.", "Brave F7 is the Betaflight target RRIOT_F722 in the census, so it is an open-source board, not a closed FC.", regex=False)
CO.to_csv(OUT + "fc_master_companies.csv", index=False)

CN = pd.DataFrame([dict(country=c["name"], iso=c["iso"], local_name=c.get("local", ""), swept=c.get("swept", False),
                        basis=c.get("basis", ""), chips=json.dumps(c.get("chips", []), ensure_ascii=False)) for c in D["countries"]])
CN.to_csv(OUT + "fc_master_countries.csv", index=False)

# ---------------- report ----------------
print("fixes:", len(fixes))
print("products:", len(PR), PR.product_class.value_counts().to_dict())
print("products with no Atlas company:", int((PR.company == "").sum()), "| duplicates flagged:", int((PR.duplicate_of != "").sum()))
print("companies:", len(CO), "| with a tier:", int((CO.top_tier != "").sum()))
print("top_tier:", CO.top_tier.value_counts().to_dict())
print("assurance:", CO.assurance.value_counts().to_dict())
print("confidence:", CO.confidence.value_counts().to_dict())
unmatched = sorted(set(PR[(PR.company != "") & (~PR.company.isin(CO.company))].company))
print("product companies not in Atlas:", unmatched)
