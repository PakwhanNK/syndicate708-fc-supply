# Syndicate 708: Mapping Flight Controller Supply and U.S. Demand

Data and code behind the Syndicate 708 Industry Capstone report (Penn, Fall 2026). The report maps who makes drone flight controllers (FCs) worldwide, sorts FC boards into three capability classes (C1–C3), and links them to U.S. drone demand to show where the supply depends on China.

Run `python report_numbers.py` to recompute the report's headline numbers from `data/`. It needs only pandas.

## Contents

| Path | What it is |
|---|---|
| `report_numbers.py` | Recomputes the numbers in report sections 1.1, 4.2, 4.2.1, 4.2.2 and 4.4 |
| `data/` | The three main tables, plus `data_dictionary.csv` (every column of the three: file, col, type, meaning) |
| `data/supplementary/` | Supporting tables used for specific report sections (see "Supplementary files") |
| `scripts/` | The scripts that built the data, kept as a record (see "Scripts") |

## Scales used in the data

**FC capability class (`c_level`)**
| Class | Test | Source |
|---|---|---|
| C1 Stabilize | Stabilization-only firmware (Betaflight, Rotorflight, EmuFlight) or no navigation stated | Jenkins (2018), ch. 3 |
| C2 Navigate | Mission firmware (ArduPilot, PX4, INAV) or a vendor autopilot with waypoints and return-to-home | Jenkins (2018), ch. 3 |
| C3 Survive a sensor failure | C2 plus at least 2 IMUs and a CAN port (census), or documented sensor redundancy (vendor boards) | Pixhawk FMUv6X standard |

Vendor-sourced classes are lower bounds: a closed board is C2 unless the vendor publishes its redundancy.

**HQ evidence (`hq_evidence`)**, first match wins
| Level | Rule |
|---|---|
| A | Cited in an official database (company registry, Blue UAS, USAspending, PLI list, FCC filing, etc.) |
| B | Phone country code and postal address agree, or the firm's own legal-entity page |
| C | One signal only (website, address, phone or China ICP license) |
| D | Country from press, firmware brand or a directory listing only |
| blank | Country not yet established |

Hong Kong is counted with China, as U.S. export controls have treated it the same since Executive Order 13936 (2020).

## Data as of

What each file reflects, the dates recorded in it, and when its content last changed (git history has every change). Where no date was recorded, the table says so rather than estimating one.

| File | Reflects | Dates recorded in the file | Last changed |
|---|---|---|---|
| `fc_companies.csv` | Company searches (registries, firmware census, drone-maker and supplier searches); HQ checks through 2026-12-10 | 81 rows date their source in `sources` (2026-11-16 to 2026-12-02, or "Nov 2026") | 2026-12-11 |
| `fc_boards.csv` | Firmware repos at the pinned commits under "Scripts", plus vendor research passes | Census expansion 2026-11-16; Blue UAS pass 2026-11-14; tier pass Nov 2026 (in `source_dataset`) | 2026-12-11 |
| `us_drone_makers.csv` | Kalathil's U.S. drone firm database plus makers our supplier search found | Makers added 2026-11-19 and 2026-12-07 (in `note`) | 2026-12-11 |
| `supplementary/blue_uas_fc_components.csv` | Blue UAS Framework list | Retrieved 2026-11-14; entries added to the list 2024-02-08 to 2026-07-10 | 2026-12-09 |
| `supplementary/drone_dominance_orders.csv` | Gauntlet I orders and Gauntlet II projected allocations | Shipped/accepted as of 2026-09-10; bonus reallocation 2026-09-30 | 2026-12-09 |
| `supplementary/fc_sourcing_links.csv` | Supply-chain databases, vendor press releases, Drone Dominance vendors | Each link's source date in `source_date` (2006 to 2026-11-30; some undated) | 2026-12-09 |
| `supplementary/faa_part107_yearly.csv` | FAA quarterly registration files | 2015 Q4 to 2022 Q4 | 2026-12-09 |
| `supplementary/ndaa_uas_line_items.csv`, `ndaa_uas_funding_by_group.csv` | NDAA conference reports | FY21 to FY26 | 2026-12-09 |
| `supplementary/px4_flight_review_vendor_shares.csv` | Public PX4 Flight Review logs | Retrieval date not recorded | 2026-12-09 |
| `supplementary/class_ground_truth.csv` | Hand-checked boards for the class rules | Not recorded | 2026-12-09 |

## Data dictionary

The full column list for the three main tables, with types and code meanings, is in `data/data_dictionary.csv`. Cells hold codes, not explanations; the dictionary says what each code means. Three markers are used the same way everywhere: blank = unknown, `n/a` = does not apply, `none` = a real answer of none.

### `fc_companies.csv` (489 rows, one per company)
Holds every company we checked, including non-producers. **FC producers are rows with `producer_status` = confirmed or likely (327).**

| Column | Meaning |
|---|---|
| company / local_name / website | Company name in English / local script, and its website |
| country | HQ country (blank when not established) |
| producer_status | confirmed, likely, unsure or none (is it an FC maker?) |
| atlas_role | Role in the supply chain (FC board brand, FC maker, drone OEM with in-house FC, reseller, …) |
| producer_confidence | High / Medium / Low confidence that the firm makes FCs (not HQ confidence) |
| hq_evidence | A–D HQ evidence level (above) |
| hq_source | Link to the source behind the HQ country (unlinked sources are described at the end of evidence) |
| evidence, evidence_link | Company-specific evidence that it makes FCs (blank for census brands with only board counts) |
| sources, n_sources | Which searches found the company (registry, census, drone-maker search, …) |
| n_products, n_open_boards | FC products, and those in open-source firmware |
| fw_boards | Census boards per firmware, e.g. `ArduPilot: 3; PX4: 1` (plus `registry` for reserved ArduPilot IDs) |
| mcu_summary | Main processors used |

### `fc_boards.csv` (1,288 rows, one per FC board)
| Column | Meaning |
|---|---|
| product_id, product, other_names | Board ID and names |
| company, hq_country | Maker and its HQ country (blank when unknown or an open design) |
| evidence_group | Open-source census (measured) or Vendor-sourced (lower bound) |
| source_dataset | Census batch or research pass the row came from |
| vendor_verification, vendor_evidence | A–D (or R, N/A) grade that the board belongs to that company, and codes for what the match rests on |
| registry_only | Only a reserved ArduPilot board ID, no public board |
| firmware, mcu, imu_count, can_ports | Board specs used for the class test |
| c_level | C1, C2, C3, Unresolved, n/a (peripheral) or blank (no data) |
| c_range, c_basis, level_reason | Range when the class is uncertain, what it rests on, and the rule code that set it |
| processor_redundant, onboard_compute | Flags beyond C3 (redundant flight computers, companion computer) |
| list_price_usd, evidence_url | Price where found, and the source link |
| note | Board-specific detail: class, range, vendor, redundancy and certification notes |

### `us_drone_makers.csv` (219 rows, one per U.S. drone maker)
Built from Kalathil's U.S. drone firm database plus makers our supplier search found. **In scope = `in_scope` is True (200).**

| Column | Meaning |
|---|---|
| firm | Firm name |
| in_scope | Whether it is in the 200 (the reason it is not is in note) |
| operating_status, parent_in_list, foreign_parent | Status, parent in the list, foreign parent |
| uas_groups | DoD size groups the firm makes |
| market_orientation, morphologies | Military / civil / dual-use; airframe types |
| required_fc_class, url | Lowest FC class its drones need, and its source |
| fc_source | in-house, outsourced, co-developed, mixed or unknown |
| fc_source_evidence, fc_source_url | Evidence for the FC source |
| note | Why the firm is out of scope, or when it was added |

### Supplementary files (`data/supplementary/`)
| File | What it is |
|---|---|
| `drone_dominance_orders.csv` | Drone Dominance Gauntlet I orders (as of 2026-09-10, plus Neros bonuses) and Gauntlet II projected allocations, with each vendor's FC source |
| `fc_sourcing_links.csv` | Buyer × supplier links from supply-chain databases, vendor press releases and Drone Dominance vendors (73 rows, 43 about the FC). Database rows hold only the relationship we derived, not the database export |
| `faa_part107_yearly.csv` | FAA commercial (Part 107) drone registrations, 2018–2022, from the FAA's quarterly registration files |
| `ndaa_uas_line_items.csv` | NDAA conference-report funding lines for UAS, FY21–FY26 ($ thousands) |
| `ndaa_uas_funding_by_group.csv` | Those lines grouped by product group ($ millions) |
| `px4_flight_review_vendor_shares.csv` | FC vendor shares of public PX4 flight logs |
| `blue_uas_fc_components.csv` | FCs on the Blue UAS Framework list |
| `class_ground_truth.csv` | Hand-checked boards used to test the C1–C3 rules |

## Scripts
`scripts/` keeps the code that built the data, grouped by step:

| Folder | Step |
|---|---|
| `census/` | Extract boards from the open-source firmware repos (pinned commits: ArduPilot `b0af1735`, PX4 `95a0c234`, betaflight/config `365df6fa`, INAV `b006087b`, rotorflight-targets `1d9cb4dc`) |
| `vendor_verification/` | Match each board to its company and grade the evidence |
| `capability_classes/` | Test candidate class rules against ground truth and assign C1–C3 |
| `master_and_merge/` | Build and merge the master company and product files; Drone Dominance vendors |
| `us_demand/` | Build the U.S. drone-maker list and the FAA registration series |
| `px4/` | PX4 flight-log vendor shares |

These scripts ran in a cloud workspace, so their input and output paths are hard-coded and they will not run as-is. `report_numbers.py` is the runnable entry point.

## Data not included
We used Capital IQ, Bloomberg (SPLC), Janes and the Drone Databook under licence. Their exports are not redistributed here. Only fields we derived from them (such as `fc_source` and the rows in `fc_sourcing_links.csv`) are included.

## Citation
Syndicate 708 Industry Capstone team (2026). *Mapping flight controller supply and U.S. demand* [Data and code].

## License

Code (`report_numbers.py`, `scripts/`) is under the MIT License (see `LICENSE`). Data in `data/` is under CC BY 4.0 (see `data/LICENSE`).
