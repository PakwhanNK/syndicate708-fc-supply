"""Second tidy of the three main release CSVs (2026-12-11, after review).

Run from the repo root:  python scripts/master_and_merge/clean_release_2026-12-11b.py
Markers: blank = unknown; "n/a" = does not apply; "none" = a real answer of none.
Run once: a second run fails its checks.
"""
import csv
from pathlib import Path

D = Path(__file__).resolve().parents[2] / "data"
FW = ["ArduPilot", "PX4", "Betaflight", "INAV", "Rotorflight"]


def read(name):
    with open(D / name, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def write(name, cols, rows):
    with open(D / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows({k: r.get(k, "") for k in cols} for r in rows)


def marker(v):
    """unknown -> blank; N/A variants -> n/a; anything else unchanged."""
    s = v.strip()
    if s.lower() == "unknown":
        return ""
    if s.lower().startswith("n/a"):
        return "n/a"
    return v


def clean_markers(rows, list_cols=()):
    for r in rows:
        for k, v in r.items():
            if k in list_cols:
                r[k] = ";".join(p for p in (marker(x).strip() for x in v.split(";")) if p)
            else:
                r[k] = marker(v)


# ---------------------------------------------------------------- fc_companies
cols, rows = read("fc_companies.csv")
assert "category" in cols, "already cleaned"
for r in rows:
    if r["hq_basis"] and r["hq_basis"] != "see evidence":
        ev = r["evidence"].strip()
        if ev and ev[-1] not in ".!?)":
            ev += "."
        r["evidence"] = " ".join(p for p in [ev, f"HQ source: {r['hq_basis']}."] if p)
    r["hq_source"] = r["hq_link"]
    counts = [(f, r[f"fw_{f}"]) for f in FW] + [("registry", r["fw_registry"])]
    r["fw_boards"] = "; ".join(f"{f}: {n}" for f, n in counts if n and n != "0")
clean_markers(rows)
drop = {"category", "hq_basis", "hq_link", "fw_registry"} | {f"fw_{f}" for f in FW}
rest = [c for c in cols if c not in drop and c not in ("company", "local_name", "website")]
cols = ["company", "local_name", "website"] + [("hq_source" if c == "hq_evidence" else c) for c in rest]
cols.insert(cols.index("hq_source"), "hq_evidence")
write("fc_companies.csv", cols, rows)

# ---------------------------------------------------------------- fc_boards
cols, rows = read("fc_boards.csv")
assert "Unknown" in {r["c_level"] for r in rows}, "already cleaned"
clean_markers(rows)
write("fc_boards.csv", cols, rows)

# ---------------------------------------------------------------- us_drone_makers
cols, rows = read("us_drone_makers.csv")
assert "G1" in cols, "already cleaned"
for r in rows:
    r["note"] = "" if r["list_status"] == "keep" else r["list_status"]
clean_markers(rows, list_cols=("uas_groups",))
cols = [c for c in cols if c not in ("G1", "G2", "G3", "basis", "evidence", "list_status")] + ["note"]
write("us_drone_makers.csv", cols, rows)
print("cleaned (round 2) fc_companies, fc_boards, us_drone_makers")
