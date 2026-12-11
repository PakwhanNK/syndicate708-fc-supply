"""Rebuild the Flight Controller Atlas from the release CSVs (the single source of truth).

Usage: python build_atlas.py <release_data_dir> <orig_atlas_dir> <out_dir>
Reads release/data/fc_companies.csv, fc_boards.csv, us_drone_makers.csv; keeps the page shell,
map geometry, country metadata and the secondary source tables from the current Atlas.
"""
import csv, json, re, sys, collections, datetime, os

REL, ORIG, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)

GRADE_DEF = {"A": "Government registry or list", "B": "Phone code and address agree",
             "C": "Single country signal (e.g. own About page)", "D": "No legal detail ties the company to a country"}


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


comps = read(f"{REL}/fc_companies.csv")
boards = read(f"{REL}/fc_boards.csv")
usfirms = read(f"{REL}/us_drone_makers.csv")

# ---- old page pieces ----
html = open(f"{ORIG}/index.html", encoding="utf-8").read()
i0 = html.find("const DATA = ") + len("const DATA = ")
old, end = json.JSONDecoder().raw_decode(html[i0:])
old_country = {c["name"]: {k: v for k, v in c.items() if k not in ("companies", "chips")} for c in old["countries"]}
old_co = {co["name"]: co for c in old["countries"] for co in c["companies"]}

# ---- company max class from boards ----
RANK = {"C1": 1, "C2": 2, "C3": 3}
maxc = {}
for b in boards:
    if b["c_level"] in RANK and b["company"]:
        maxc[b["company"]] = max(maxc.get(b["company"], 0), RANK[b["c_level"]])
OLD_T = {"T1": "C1", "T2": "C2", "T3": "C3", "T4": "C3", "T5": "C3", "T2–T3": "C2–C3"}


def top_class(name):
    if name in maxc:
        return f"C{maxc[name]}"
    t = old_co.get(name, {}).get("tier", "")
    return OLD_T.get(t, t)


def chip_family(m):
    m = (m or "").upper().replace(" ", "")
    if not m:
        return None
    mm = re.match(r"STM32([FHGL])(\d)", m)
    if mm:
        fam = mm.group(1) + mm.group(2)
        if fam[0] == "F" and fam[1] in "123":
            return "STM32F1–F3"
        if fam in ("F4", "F7", "H7", "G4"):
            return "STM32" + fam
        return f"Other ({m[:12]})"
    if m.startswith("AT32F4"):
        return "AT32F4 (Artery)"
    if m.startswith("ESP32"):
        return "ESP32"
    return f"Other ({m[:14]})"


def num(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0


def conf(v):
    return v if v in ("High", "Medium", "Low") else "Low"


by_country = collections.defaultdict(list)
for c in comps:
    o = old_co.get(c["company"], {})
    status = c["producer_status"] or "unrated"
    fw = {"boards": num(c["fw_boards"]), "ArduPilot": num(c["fw_ArduPilot"]), "PX4": num(c["fw_PX4"]),
          "Betaflight": num(c["fw_Betaflight"]), "INAV": num(c["fw_INAV"]), "Rotorflight": num(c["fw_Rotorflight"]),
          "registry": num(c["fw_registry"])}
    grade = c["hq_evidence"] if c["hq_evidence"] in GRADE_DEF else ""
    rec = {"name": c["company"], "local": c["local_name"], "role": c["atlas_role"], "cat": c["category"] or "candidate",
           "evidence": c["evidence"], "website": c["website"], "link": c["evidence_link"],
           "sources": [s.strip() for s in c["sources"].split(";") if s.strip()],
           "confidence": conf(c["producer_confidence"]), "active": c.get("active", ""), "lastYear": c.get("last_product_year", ""),
           "country": c["country"] or "Not yet tagged", "n": num(c["n_sources"]), "cert": status, "tier": top_class(c["company"]),
           "assurance": o.get("assurance", ""), "groupMax": "", "nProducts": num(c["n_products"]),
           "hqGrade": grade}
    if fw["boards"] or fw["registry"]:
        rec["fw"] = fw
    if c["mcu_summary"]:
        rec["mcu"] = c["mcu_summary"]
    if c["hq_basis"]:
        rec["hq"] = c["hq_basis"]
    if c["hq_link"]:
        rec["hqlink"] = c["hq_link"]
    by_country[c["country"] or "Not yet tagged"].append(rec)

chips = collections.defaultdict(collections.Counter)
for b in boards:
    f = chip_family(b["mcu"])
    if f and b["evidence_group"] == "Open-source census":
        chips[b["hq_country"] if b["hq_country"] in by_country else "Not yet tagged"][f] += 1

countries = []
for name, cos in by_country.items():
    meta = dict(old_country.get(name, {"name": name, "iso": "", "local": "", "swept": False}))
    meta["companies"] = cos
    if chips.get(name):
        meta["chips"] = [[k, n] for k, n in chips[name].most_common()]
    countries.append(meta)
missing_iso = [c["name"] for c in countries if not c.get("iso") and c["name"] != "Not yet tagged"]
assert not missing_iso, missing_iso
countries.sort(key=lambda c: -len(c["companies"]))

new = dict(old)
new["countries"] = countries
new["compiled"] = datetime.date(2026, 12, 11).isoformat()
data_json = json.dumps(new, ensure_ascii=False)
html = html[:i0] + data_json + html[i0 + end:]

# ---- page patches: C1–C3 classes, producer count = confirmed + likely, HQ evidence grade ----
def sub(old_s, new_s, count=1):
    global html
    if html.count(new_s) == count and (old_s not in new_s or html.count(old_s) == count):
        return  # already applied (rebuilding from a page this script made)
    n = html.count(old_s)
    assert n == count, (old_s[:60], n)
    html = html.replace(old_s, new_s)

ti = html.find("const TIER_DEF = ")
te = html.find(";\n", ti)
html = html[:ti] + "const TIER_DEF = " + json.dumps({
    "C1": "FPV / stabilization: the drone follows the pilot's sticks",
    "C2": "Basic autopilot: flies a stored mission on its own",
    "C3": "Redundant autopilot (2+ IMUs and CAN), or a closed industrial/defense autopilot (lower bound)",
    "C2–C3": "Autopilot; IMU count or CAN not confirmed",
    "Unknown (in-house)": "Builds its own FC; product not public",
    "Unknown (in development)": "FC under development; no product yet",
    "N/A (not an FC maker)": "Buys FCs, or is an adjacent supplier / unchecked lead",
    "N/A (R&D only)": "Research or patents; no FC product"}, ensure_ascii=False) + html[te:]
gi = html.find("const GRADE_DEF = ")
if gi >= 0:  # rebuilding: replace the existing definition
    html = html[:gi] + html[html.find(";\n", gi) + 2:]
    ti = html.find("const TIER_DEF = ")
html = html[:ti] + "const GRADE_DEF = " + json.dumps(GRADE_DEF) + ";\n" + html[ti:]

sub('producers:list.filter(r=>PRODUCER.has(r.cat)).length', 'producers:list.filter(r=>r.cert==="confirmed"||r.cert==="likely").length')
sub('[vis.filter(r=>PRODUCER.has(r.cat)).length,"FC producers"]', '[vis.filter(r=>r.cert==="confirmed"||r.cert==="likely").length,"FC producers"]')
sub('[mapped.filter(c=>c.v.total).length,"Countries"]', '[mapped.filter(c=>c.v.producers).length,"Countries with producers"]')
sub('const CERTS = {confirmed:"Confirmed producer",likely:"Likely producer",unsure:"In development / R&D",none:"Not a producer"};',
    'const CERTS = {confirmed:"Confirmed producer",likely:"Likely producer",unsure:"In development / R&D",none:"Not a producer",unrated:"Status not set"};')
sub('const CERT_ORDER = ["confirmed","likely","unsure","none"];', 'const CERT_ORDER = ["confirmed","likely","unsure","none","unrated"];')
sub('none:"Buys its FC from others, or only adjacent (datalinks, sensors, reserved board IDs)"};',
    'none:"Buys its FC from others, or only adjacent (datalinks, sensors, reserved board IDs)",\n  unrated:"Added in the December merge; producer status not yet reviewed"};')
sub('const CERT_RANK = {confirmed:0,likely:1,unsure:2,none:3};', 'const CERT_RANK = {confirmed:0,likely:1,unsure:2,none:3,unrated:4};')
sub('statHtml = c => `<span class="stat ${c==="none"?"none":""}"><i style="background:var(--s-${c})"></i>',
    'statHtml = c => `<span class="stat ${c==="none"||c==="unrated"?"none":""}"><i style="background:var(--s-${c==="unrated"?"none":c})"></i>')
sub('["evidence","Source (how we know)"],["tier","Top tier"],["assurance","Assurance"],["confidence","FC confidence"],["n","# sources"]];',
    '["evidence","Source (how we know)"],["tier","Top class"],["hqGrade","HQ evidence"],["confidence","FC confidence"],["n","# sources"]];')
sub('${x.tier?`<span class="pill">${esc(x.tier)}</span>${x.groupMax?` <span class="dash">· up to ${esc(x.groupMax)}</span>`:""}`:\'<span class="dash">—</span>\'}</td>\n    <td>${x.assurance?esc(x.assurance):\'<span class="dash">—</span>\'}</td>',
    '${x.tier?`<span class="pill">${esc(x.tier)}</span>`:\'<span class="dash">—</span>\'}</td>\n    <td title="${esc(GRADE_DEF[x.hqGrade]||"No HQ check yet")}">${x.hqGrade?`<span class="pill">${esc(x.hqGrade)}</span>`:\'<span class="dash">—</span>\'}</td>')
sub('${x.tier?`<div style="margin-top:4px;font-size:.8rem"><span class="pill">${esc(x.tier)}</span> ${esc(x.assurance||"")}${x.groupMax?` · up to ${esc(x.groupMax)}`:""}</div>`:""}',
    '${x.tier?`<div style="margin-top:4px;font-size:.8rem"><span class="pill">${esc(x.tier)}</span> ${esc(TIER_DEF[x.tier]||"")}</div>`:""}\n    <div style="margin-top:4px;font-size:.8rem">HQ ${esc(x.country)} · evidence ${x.hqGrade?`<span class="pill">${esc(x.hqGrade)}</span> ${esc(GRADE_DEF[x.hqGrade])}`:"not checked"}${x.hq?` (${esc(x.hq)})`:""}</div>')
sub('"producer_status","hq_check",', '"producer_status","top_class","hq_evidence_grade","hq_check",')
sub('CERTS[x.cert],x.hq??"",', 'CERTS[x.cert],x.tier??"",x.hqGrade??"",x.hq??"",')
if 'name="claude:search"' not in html:
  sub("<title>Flight Controller Atlas</title>", "<title>Flight Controller Atlas</title>\n<meta name=\"claude:search\" content=\"An interactive world map of drone flight-controller makers by country. Hover or open a country to see its companies, producer status, capability class (C1 to C3), HQ evidence grade and the main chips on their boards. A second tab holds the underlying data tables.\">")
if "--s-unrated" not in html:
    html = html.replace("</style>", "</style><style>:root{--s-unrated:var(--s-none)}</style>", 1)
open(f"{OUT}/index.html", "w", encoding="utf-8").write(html)

# ---- datasets.js: replace the two master tables with the release files, add U.S. drone makers ----
ds_src = open(f"{ORIG}/datasets.js", encoding="utf-8").read()
DS = json.loads(ds_src[ds_src.find("=") + 1:].strip().rstrip(";"))


def table(rows, **kw):
    cols = list(rows[0].keys())
    return dict(kw, cols=[{"k": k, "label": k} for k in cols], rows=[[r[k] for k in cols] for r in rows])


rel_note = "Release data (release/data), 2026-12-10"
newds = {
    "master-companies": table(comps, id="master-companies", group="Global", title="FC companies (release)",
        blurb="One row per company on the map: role, producer status, HQ country with evidence grade (A registry/list, B phone+address agree, C single signal, D none), firmware board counts and main chips. Includes the 2026-12-10 HQ upgrades. The map is built from this file.",
        src=rel_note, url="", file="release/data/fc_companies.csv",
        facets=["country", "category", "producer_status", "hq_evidence"], links=["website", "evidence_link", "hq_link"], wide=["evidence"]),
    "master-products": table(boards, id="master-products", group="Global", title="FC boards (release)",
        blurb="Every FC board in one schema: 1,174 open-source census boards plus 114 vendor-sourced products, each with maker, HQ country, firmware, chip, IMU and CAN counts and its C1–C3 capability class. Code columns (level_reason, c_basis, vendor_evidence) are defined in release/data/data_dictionary.csv.",
        src=rel_note, url="", file="release/data/fc_boards.csv",
        facets=["c_level", "hq_country", "evidence_group", "firmware"], links=["evidence_url"], wide=["product", "note"]),
}
us = table(usfirms, id="us-drone-makers", group="United States", title="U.S. drone makers and the FC class they need",
           blurb="219 U.S. drone makers (200 in scope) with their drone groups, the FC class their drones need (highest across their drones) and whether they build or buy the FC.",
           src=rel_note, url="", file="release/data/us_drone_makers.csv",
           facets=["in_scope", "required_fc_class", "fc_source", "market_orientation"], links=["url", "fc_source_url"], wide=["evidence"])
out = []
for d in DS:
    if d["id"] == us["id"]:
        continue  # rebuilding: re-added below
    out.append(newds.get(d["id"], d))
    if d["id"] == "blue-fc":
        out.append(us)
open(f"{OUT}/datasets.js", "w", encoding="utf-8").write("window.DATASETS=" + json.dumps(out, ensure_ascii=False) + ";")

# ---- checks ----
allc = [co for c in countries for co in c["companies"]]
prod = [co for co in allc if co["cert"] in ("confirmed", "likely")]
pc = collections.Counter(co["country"] for co in prod)
print("companies", len(allc), "producers", len(prod), "producer countries", len([k for k in pc if k != "Not yet tagged"]))
print("boards", len(boards), "China boards", sum(b["hq_country"] == "China" for b in boards))
print("grades", collections.Counter(co["hqGrade"] or "-" for co in allc))
print("tiers", collections.Counter(co["tier"] for co in allc).most_common())
