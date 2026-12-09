"""Step 2: features + candidate classification schemes (each returns one label per product)."""
import pandas as pd, numpy as np, re
P = pd.read_csv("analysis_table.csv", dtype=str).fillna("")
P["census"] = P.census == "True"
num = lambda s: pd.to_numeric(s, errors="coerce")

# ---------- features ----------
fw = P.firmware
P["registry_only"] = P.census & (fw == "ArduPilot board ID registry")
P["peripheral"] = P.census & P.flag_tier.str.startswith("N/A")
P["nav"] = np.where(P.census, fw.str.contains("ArduPilot|PX4|INAV") & ~P.registry_only, P.tier.str.match(r"T[2-5]"))
P.loc[~P.census & (P.tier == "T1"), "nav"] = False
P["imu_n"] = num(P.imu_count)
P["can_n"] = num(P.can_ports)
P["io"] = P.io_coprocessor == "True"
P["heater"] = P.imu_heater == "True"
P["eth"] = P.ethernet == "True"
P["companion"] = P.companion_computer.str.lower() == "true"
red = P.redundancy.str.lower()
C4_RE = r"triplex|quad \(|two flight computers|redundant flight computers|dual cpu|triple modular|cores with voting|management board voting|dissimilar primary|triple redundant avionics|triple redundant, dual channel|redundant dual-core fcu"
C3_RE = r"triple imu|dual imu|2 imus|redundant 5-axis imu|triple redundant$|multi-redundant|physical and logical redundancy|6x-class imu"
P["comp_red"] = red.str.contains(C4_RE)          # processor-level redundancy (researched rows only)
P["sens_red_text"] = red.str.contains(C3_RE)
P["cap_unknown"] = P.registry_only | (~P.census & P.tier.str.startswith("Unknown"))

# MCU generation (external variable, NOT used by any rule)
def mcu_gen(m):
    m = m.upper()
    if re.search(r"STM32F[13]", m): return 1
    if re.search(r"STM32F4|STM32G4|AT32F4|STM32L4", m): return 2
    if re.search(r"STM32F7", m): return 3
    if re.search(r"STM32H[57]|STM32N6", m): return 4
    return np.nan
P["mcu_gen"] = P.mcu.map(mcu_gen)

# assurance evidence (axis 2)
cc = P.certification_claims.str.lower()
P["A"] = np.select(
    [cc.str.contains(r"do-?178|do-?254"), cc.str.contains(r"do-?160|mil-std-810") ],
    ["A3 design-assurance claim", "A2 qualification claim"], default="A1 no claim found")
P.loc[cc.str.contains("not a type certificate") & ~cc.str.contains("do-?178"), "A"] = "A1 no claim found"

# ---------- schemes ----------
def ladder(c3_rule, c4_census_io=False):
    lab = pd.Series("Unknown", index=P.index)
    known = ~P.cap_unknown & ~P.peripheral
    lab[known & ~P.nav.astype(bool)] = "C1"
    lab[known & P.nav.astype(bool)] = "C2"
    c3 = known & P.nav.astype(bool) & (np.where(P.census, c3_rule, P.sens_red_text | P.comp_red))
    lab[c3] = "C3"
    c4 = known & P.nav.astype(bool) & (P.comp_red | (c4_census_io & P.census & P.io & c3_rule))
    lab[c4] = "C4"
    lab[P.peripheral] = "N/A"
    return lab

S = {}
S["S0 current T1-T5"] = P.tier.str.extract(r"^(T[1-5])")[0].fillna("Unknown").where(~P.peripheral, "N/A")
S["S1a C1-4, C3=>=2 IMU"] = ladder(P.imu_n >= 2)
S["S1b C1-4, C3=>=2 IMU+CAN"] = ladder((P.imu_n >= 2) & (P.can_n >= 1))
S["S1c C1-4, C3=>=3 IMU"] = ladder(P.imu_n >= 3)
S["S1d C1-4, C3=>=2 IMU, C4 incl. IO co-proc"] = ladder(P.imu_n >= 2, c4_census_io=True)
S["S1e C1-3 (C4 merged into C3)"] = S["S1a C1-4, C3=>=2 IMU"].replace({"C4": "C3"})
S["S2 two-axis (S1a x A)"] = S["S1a C1-4, C3=>=2 IMU"] + " | " + P.A.str[:2]
SCHEMES = S
