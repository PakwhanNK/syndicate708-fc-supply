"""Merge FAA sUAS registrant files (FOIA reading room) into one long table.

Usage:
    python merge_faa_registrations.py <folder_with_xlsx_files>

Outputs, written into that folder:
    faa_uas_registrations_merged.csv   all rows from every sheet, plus source_file / sheet / period columns
    faa_uas_registrations_summary.csv  total by period x every text column (if a count column is found)
    faa_merge_log.csv                  per-file: sheets, header row found, rows, columns, duplicate check

Source: https://www.faa.gov/foia/electronic_reading_room/uas#registrants
"""
import hashlib
import re
import sys
from pathlib import Path

import pandas as pd

HEADER_HINTS = ("state", "zip", "city", "county", "count", "registr", "enroll", "type", "part", "total")


def period_from_name(name: str) -> str:
    """'2015q4-2018q3registrations.xlsx' -> '2015Q4-2018Q3'; '2020q1q2...' -> '2020Q1-Q2'."""
    s = name.lower()
    m = re.match(r"(\d{4})q(\d)-(\d{4})q(\d)", s)
    if m:
        return f"{m[1]}Q{m[2]}-{m[3]}Q{m[4]}"
    m = re.match(r"(\d{4})q(\d)q(\d)", s)
    if m:
        return f"{m[1]}Q{m[2]}-Q{m[3]}"
    m = re.match(r"(\d{4})q(\d)", s)
    return f"{m[1]}Q{m[2]}" if m else "unknown"


def find_header_row(raw: pd.DataFrame) -> int:
    """First row (within the top 30) whose cells look like column names."""
    for i in range(min(30, len(raw))):
        cells = [str(c).strip().lower() for c in raw.iloc[i] if pd.notna(c) and str(c).strip()]
        if len(cells) >= 2 and sum(any(h in c for h in HEADER_HINTS) for c in cells) >= 1:
            return i
    return 0


def clean_cols(cols):
    out, seen = [], {}
    for c in cols:
        c = re.sub(r"[^a-z0-9]+", "_", str(c).strip().lower()).strip("_") or "col"
        seen[c] = seen.get(c, 0) + 1
        out.append(c if seen[c] == 1 else f"{c}_{seen[c]}")
    return out


def main(folder: str) -> None:
    folder = Path(folder)
    files = sorted(p for p in folder.glob("*.xlsx") if not p.name.startswith("~$"))
    if not files:
        sys.exit(f"No .xlsx files in {folder}")

    frames, log, hashes = [], [], {}
    for f in files:
        digest = hashlib.md5(f.read_bytes()).hexdigest()
        if digest in hashes:  # e.g. the FAA's '2022 Q3' link points to the 2023 Q3 file
            log.append({"file": f.name, "status": f"duplicate of {hashes[digest]}, skipped"})
            continue
        hashes[digest] = f.name
        for sheet, raw in pd.read_excel(f, sheet_name=None, header=None, dtype=object).items():
            raw = raw.dropna(how="all").dropna(axis=1, how="all")
            if raw.empty:
                continue
            h = find_header_row(raw)
            df = raw.iloc[h + 1 :].copy()
            df.columns = clean_cols(raw.iloc[h])
            df = df.dropna(how="all")
            # Drop 'Total' footer rows.
            first = df.columns[0]
            df = df[~df[first].astype(str).str.strip().str.lower().str.startswith(("total", "grand total"))]
            df.insert(0, "period", period_from_name(f.name))
            df.insert(1, "sheet", sheet)
            df.insert(2, "source_file", f.name)
            frames.append(df)
            log.append({"file": f.name, "sheet": sheet, "header_row": h, "rows": len(df),
                        "columns": "|".join(df.columns[3:]), "status": "ok"})

    merged = pd.concat(frames, ignore_index=True, sort=False)
    merged.to_csv(folder / "faa_uas_registrations_merged.csv", index=False)
    pd.DataFrame(log).to_csv(folder / "faa_merge_log.csv", index=False)

    # Summary: sum the first column that looks like a count, by period + text columns.
    count_cols = [c for c in merged.columns if re.search(r"count|total|registr|enroll|number", c)]
    num = None
    for c in count_cols:
        vals = pd.to_numeric(merged[c], errors="coerce")
        if vals.notna().mean() > 0.8:
            num = c
            merged[c] = vals
            break
    if num:
        dims = [c for c in merged.columns
                if c not in (num, "source_file", "sheet") and not pd.api.types.is_numeric_dtype(merged[c])
                and merged[c].nunique() < 200 and not re.search(r"zip|city", c)]
        merged.groupby(dims, dropna=False)[num].sum().reset_index().to_csv(
            folder / "faa_uas_registrations_summary.csv", index=False)

    print(f"{len(files)} files -> {len(merged):,} rows; columns seen: {sorted(set(merged.columns))}")
    print("Check faa_merge_log.csv: column names may differ between years and need mapping.")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
