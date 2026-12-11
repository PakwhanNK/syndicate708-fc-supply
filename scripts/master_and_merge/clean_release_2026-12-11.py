"""Tidy the three main release CSVs in place (2026-12-11).

Run from the repo root:  python scripts/master_and_merge/clean_release_2026-12-11.py
Values become codes; what each code means lives in data/data_dictionary.csv.
Blank always means unknown / not applicable. Run once: a second run fails its checks.
"""
import csv
import re
from pathlib import Path

D = Path(__file__).resolve().parents[2] / "data"


def read(name):
    with open(D / name, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def write(name, cols, rows):
    with open(D / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows({k: r.get(k, "") for k in cols} for r in rows)


def as_int(v):
    return str(int(float(v))) if v.strip() else ""


def join(parts, sep=" | "):
    return sep.join(p for p in parts if p)


# ---------------------------------------------------------------- fc_companies
cols, rows = read("fc_companies.csv")
assert "active" in cols, "already cleaned"
BOILER = re.compile(
    r"\d+ unique FC board\(s\) defined in [^.;]+(?:; \d+ reserved ArduPilot ID\(s\))?\."
    r"|\d+ board ID\(s\) reserved in ArduPilot's board_types\.txt[^.]*\."
    r"| ?Brand name, not necessarily the legal manufacturer\.")
HQ_TAIL = re.compile(r"[^():]+? \(([^)]*)\)[:.]?\s*(.*)$", re.S)
CONF = re.compile(r"^(?:high|medium|low)(?: confidence)?,?\s*")


def hq_source(tail):
    """'China (high confidence, own website, ...): detail' -> 'own website, ...: detail'."""
    m = HQ_TAIL.match(tail)
    if not m or not CONF.match(m.group(1)):
        return tail.strip().rstrip(".")  # free-form, e.g. '.hk domain only (weak)'
    extra = CONF.sub("", m.group(1)).strip()
    detail = m.group(2).strip().rstrip(".")
    return join([extra, detail], ": ") or "see evidence"  # reasoning is in the evidence text


for r in rows:
    if r["country"] == "Not yet tagged":
        r["country"] = ""
    if r["hq_evidence"] == "untagged":
        r["hq_evidence"] = ""
    ev = r["evidence"]
    i = ev.find("HQ: ")
    if i >= 0:  # the HQ source moves from evidence to hq_basis
        r["hq_basis"] = hq_source(ev[i + 4:])
        ev = ev[:i]
    elif re.fullmatch(r"[A-Z][\w .]+ \((high|medium)\)", r["hq_basis"]):
        r["hq_basis"] = ""  # only restated country + confidence
    ev = BOILER.sub("", ev).strip()
    if r["active"]:
        ev = join([ev, f"Likely inactive; last product {as_int(r['last_product_year'])}."], " ")
    r["evidence"] = ev
    for k in ("n_sources", "n_products", "n_open_boards", "fw_boards", "fw_ArduPilot", "fw_PX4",
              "fw_Betaflight", "fw_INAV", "fw_Rotorflight", "fw_registry"):
        r[k] = as_int(r[k])
cols = [c for c in cols if c not in ("active", "last_product_year")]
write("fc_companies.csv", cols, rows)

# ---------------------------------------------------------------- fc_boards
cols, rows = read("fc_boards.csv")
assert "redundancy_evidence" in cols, "already cleaned"

REASON = {  # level_reason sentence -> rule code (one-off detail goes to note)
    "Betaflight/Rotorflight only: no stored-mission navigation": "stab_only",
    "C1 (Betaflight-family firmware, no stored missions)": "stab_only",
    "FPV / stabilization product (vendor)": "stab_only",
    "navigation firmware (ArduPilot/PX4/INAV); <2 IMUs or no CAN": "nav_basic",
    "navigation firmware + >=2 IMUs + CAN": "nav_redundant",
    "C2 lower bound (navigation firmware; IMU count/CAN not checked)": "nav_unchecked",
    "documented sensor redundancy": "sensor_redundant",
    "documented processor redundancy (counts as C3 + flag)": "proc_redundant",
    "autopilot; redundancy not published (ceiling unverified)": "redund_unpublished",
    "autopilot; vendor states single-string / partial redundancy": "partial_redund",
    "ArduPilot board-ID registry only; no config file": "registry_only",
    "in-house FC with no published product": "no_product",
    "peripheral build (no IMU/outputs)": "peripheral",
}
ONE_OFF = [  # (prefix of a one-off sentence, code); the sentence itself is kept in note
    ("navigation firmware (INAV); 1 IMU", "nav_basic"),
    ("navigation firmware; 1 flight IMU", "nav_basic"),
    ("1 PX4 IMU", "nav_basic"),
    ("single IMU; triple redundancy needs", "nav_basic"),
    ("navigation firmware + 2 IMUs", "nav_redundant"),
    ("navigation firmware + 3 IMUs", "nav_redundant"),
    ("FMU = PX4 board", "nav_redundant"),
    ("checked: ", "nav_unchecked"),
    ("datasheet: triple-redundant", "sensor_redundant"),
    ("three IMUs + three GNSS", "sensor_redundant"),
    ("triple-redundant sensors", "sensor_redundant"),
    ("no public spec found", "no_spec"),
    ("press release only", "no_spec"),
    ("companion computer", "companion"),
]
BASIS = {
    "measured (firmware config file)": "measured_config",
    "measured (firmware family)": "measured_family",
    "vendor docs (re-run v3)": "vendor_docs",
    "vendor docs (PX4 board page)": "vendor_docs",
    "vendor docs + ModalAI staff forum answer": "vendor_docs",
    "reseller spec sheet": "reseller_spec",
    "lower bound (navigation firmware; IMU/CAN not checked)": "lower_bound",
    "CAN/peripheral board, not a flight controller": "peripheral",
    "no evidence": "",
}
VEV = {  # standard vendor_evidence phrases -> codes
    "Betaflight manufacturer_id (Manufacturers.md)": "bf_manufacturer_id",
    "Rotorflight manufacturer_id (Betaflight list)": "rf_manufacturer_id",
    "board_types.txt reserved-range owner": "ap_board_id_range",
    "ArduPilot board ID reserved-range owner (board_types.txt)": "ap_board_id_range",
    "PX4 boards/<vendor> folder": "px4_vendor_folder",
    "ArduPilot hwdef README 'produced by'": "ap_readme_produced_by",
    "ArduPilot hwdef/README names company": "ap_readme_names",
    "ArduPilot hwdef USB_STRING_MANUFACTURER": "ap_usb_manufacturer",
    "INAV target.h names company": "inav_target",
    "PX4/Pixhawk reference design or OpenPilot open-hardware project": "open_design",
    "no vendor field in any repo": "none_in_repo",
    "board name starts with the brand; no vendor field or text": "name_prefix",
    "no vendor field, text mention or prefix match": "none_found",
}
URL = re.compile(r"^https?://\S+$")
prev_vev = ""
for r in rows:
    note = []
    lr = r["level_reason"]
    if lr in REASON:
        r["level_reason"] = REASON[lr]
    else:
        code = next(c for p, c in ONE_OFF if lr.startswith(p))
        r["level_reason"] = code
        note.append(f"class: {lr}")
    r["c_basis"] = BASIS[r["c_basis"]]
    rng = r["c_range"].replace("C2-C3", "C2–C3")
    if rng.startswith("C2 ("):
        note.append(f"range: {rng}")
        rng = "C2–C3"
    r["c_range"] = rng
    r["vendor_verification"] = r["vendor_verification"].split(":")[0].strip()
    vev = r["vendor_evidence"].strip()
    if vev == "as above":
        vev = prev_vev
    prev_vev = vev
    codes = []
    for phrase in sorted(VEV, key=len, reverse=True):  # whole phrases first: some contain "; "
        if phrase in vev:
            codes.append((vev.find(phrase), VEV[phrase]))
            vev = vev.replace(phrase, "")
    codes = [c for _, c in sorted(codes)]
    for part in [p.strip() for p in vev.split("; ") if p.strip()]:
        if URL.match(part):
            if not r["evidence_url"]:
                r["evidence_url"] = part
            elif part != r["evidence_url"]:
                note.append(f"vendor: {part}")
        else:
            note.append(f"vendor: {part}")
    r["vendor_evidence"] = ";".join(dict.fromkeys(codes))
    if r["redundancy_evidence"]:
        note.append(f"redundancy: {r['redundancy_evidence']}")
    if r["certification_claims"]:
        note.append(f"certification: {r['certification_claims']}")
    r["note"] = join(note)
    if r["hq_country"] in ("Unresolved", "No vendor", "Not yet tagged", "not stated") or r["hq_country"].startswith("n/a"):
        r["hq_country"] = ""
    r["processor_redundant"] = "True" if r["processor_redundant"] == "documented" else "False"
    r["imu_count"], r["can_ports"] = as_int(r["imu_count"]), as_int(r["can_ports"])
cols = [c for c in cols if c not in ("redundancy_evidence", "certification_claims")] + ["note"]
write("fc_boards.csv", cols, rows)

# ---------------------------------------------------------------- us_drone_makers
cols, rows = read("us_drone_makers.csv")
assert "firm_display" in cols, "already cleaned"
for r in rows:
    if r["firm"] == "AV":
        r["firm"] = "AeroVironment, Inc. (AV)"
    if r["parent_in_list"] == "AV":
        r["parent_in_list"] = "AeroVironment, Inc. (AV)"
    m = r["morphologies"].strip()
    if m.startswith("["):
        r["morphologies"] = "; ".join(re.findall(r"'([^']+)'", m))
    if r["required_fc_class"] in ("no data", "consumer/toy", "not FC buyer", "not a drone"):
        r["required_fc_class"] = ""  # out-of-scope reason is already in list_status
cols = [c for c in cols if c != "firm_display"]
write("us_drone_makers.csv", cols, rows)
print("cleaned fc_companies, fc_boards, us_drone_makers")
