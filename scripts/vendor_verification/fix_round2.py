"""Round 2 (2026-11-13): apply the ChatGPT review findings that could be re-checked,
plus registry-only flag. Reads/writes the master files in place in a working folder
and appends to the change log. Every row of gpt_review_2026-11-13.csv gets a decision."""
import pandas as pd, sys, json
W = sys.argv[1]            # folder holding the round-1 master files + changelog
G = sys.argv[2]            # gpt_review_2026-11-13.csv
TODAY = "2026-11-13"
P = pd.read_csv(f"{W}/fc_master_products.csv", dtype=str)
C = pd.read_csv(f"{W}/fc_master_companies.csv", dtype=str)
L = pd.read_csv(f"{W}/vendor_verification_changelog_{TODAY}.csv", dtype=str)
log = []

def pset(pid, f, v, why, ev):
    i = P.index[P.product_id == pid]; assert len(i) == 1, pid
    old = P.at[i[0], f]
    if str(old) != str(v):
        P.at[i[0], f] = v
        log.append(dict(date=TODAY, table="products", id=pid, field=f, old=old, new=v, reason=why, evidence=ev))

def cset(name, f, v, why, ev):
    i = C.index[C.company == name]; assert len(i) == 1, name
    old = C.at[i[0], f]
    if str(old) != str(v):
        C.at[i[0], f] = v
        log.append(dict(date=TODAY, table="companies", id=name, field=f, old=old, new=v, reason=why, evidence=ev))

def cadd(row, why, ev):
    global C
    r = {k: "" for k in C.columns}; r.update(row)
    C = pd.concat([C, pd.DataFrame([r])], ignore_index=True)
    log.append(dict(date=TODAY, table="companies", id=row["company"], field="(new row)", old="", new=row["company"], reason=why, evidence=ev))

def crename(old, new, why, ev):
    for pid in P.product_id[P.company == old]:
        pset(pid, "company", new, why, ev)
        pset(pid, "vendor_raw", new, why, ev)
    cset(old, "company", new, why, ev)

def country_of(co):
    r = C[C.company == co]
    return r.country.iloc[0] if len(r) else ""

def attribute(pid, co, ev, level="B: checked against maker docs / listings (round 2)"):
    pset(pid, "company", co, "ChatGPT review finding, re-checked", ev)
    pset(pid, "vendor_raw", co, "same", ev)
    pset(pid, "country", country_of(co) or "Not yet tagged", "country from the company row (HQ rule unchanged)", ev)
    pset(pid, "vendor_verification", level, "re-checked", ev)
    pset(pid, "vendor_evidence", ev, "re-checked", ev)

def confirm(pid, ev):
    pset(pid, "vendor_verification", "B: checked against maker docs / listings (round 2)", "ChatGPT review finding, re-checked", ev)
    pset(pid, "vendor_evidence", ev, "re-checked", ev)

INAV = "https://github.com/iNavFlight/inav/blob/b006087bf26a12f3f7df478af4c6170d16b22755/src/main/target/"
RF = "https://github.com/rotorflight/rotorflight-targets/blob/1d9cb4dc6f85c7895c2b089f4b8aa776ca3d3bd3/configs/"
AP = "https://github.com/ArduPilot/ardupilot/blob/b0af1735b8fec3d00458d8347d5ef2a9ffe43b83/libraries/AP_HAL_ChibiOS/hwdef/"

# ---- new companies (only where the maker is confirmed and no row exists)
cadd(dict(company="Intel", local_name="Intel Corporation", country="United States", category="maker",
          atlas_role="Drone dev-kit maker; Aero Flight Controller shipped in the Intel Aero RTF drone (discontinued)",
          confidence="High", confidence_original="High",
          evidence="Intel Aero Flight Controller (STM32F427) shipped as part of the Intel Aero Ready to Fly drone; PX4 target intel_aerofc-v1; discontinued (PX4 v1.11 last support).",
          evidence_link="https://docs.px4.io/v1.12/en/complete_vehicles/intel_aero.html", hq_basis="well-known HQ (Santa Clara, CA)",
          sources="Open-source FC census (GitHub); PX4 docs"), "AEROFC_V1 maker confirmed", "https://docs.px4.io/v1.12/en/complete_vehicles/intel_aero.html")
cadd(dict(company="HelioRC", country="Not yet tagged", category="maker", atlas_role="FC board brand (Helio Spring, IMU-F); development stopped",
          confidence="Medium", confidence_original="Medium",
          evidence="GetFPV lists Manufacturer: HelioRC for Helio Spring IMU-F boards (country of manufacture China). HQ not confirmed.",
          evidence_link="https://www.getfpv.com/discontinued/helio-spring-imu-f-aio-flight-controller-32khz-osd-butterflight.html",
          sources="Open-source FC census (GitHub); retailer listing"), "HELIOSPRING maker confirmed",
     "https://www.getfpv.com/discontinued/helio-spring-imu-f-aio-flight-controller-32khz-osd-butterflight.html")

# ---- attributions (level D -> company)
attribute("board:ATLASCONTROL", "AtlasFlight (Atlas Control)", "hwdef README links 'AtlasFlight documentation' <" + AP + "Atlas-Control/README.md>; ChatGPT cites docs.atlascontrol.pro calling it Ukrainian-made (not re-opened, country left untagged)")
for pid in ["board:BRAHMAH7", "board:BRAHMAF722"]:
    attribute(pid, "Darkmatter", "INAV board IDs DMH7/DMF7 <" + INAV + "BRAHMA_H7/target.h>; Robu.in sells 'Darkmatter BRAHMA' FCs 'Made in India'")
for pid in ["board:ASGARD32F4", "board:ASGARD32F7"]:
    attribute(pid, "Airbot", "Unmanned Tech shop: 'The Asgard series from Airbot' <https://www.unmannedtechshop.co.uk/products/asgard32-f7-aio-flight-controller-4x-35a-blheli32>")
attribute("board:FIREWORKSV2", "Airbot", "myFPVstore / Banggood: 'Airbot OMNIBUS Fireworks V2' <https://myfpvstore.com/fpv-electronics/flight-controllers/airbot-omnibus-fireworks-v2-flight-controller>")
attribute("board:SMARTAPPRO", "Sky-Drones", "Sky-Drones SmartAP PRO user guide; sUAS News: Sky-Drones releases SmartAP 3.2 Pro <https://suasnews.com/2017/06/smartap-releases-3-2-pro-autopilot>")
attribute("board:AEROFCV1", "Intel", "PX4 docs: Intel Aero Ready to Fly Drone, target intel_aerofc-v1 <https://docs.px4.io/v1.12/en/complete_vehicles/intel_aero.html>")
attribute("board:HELIOSPRING", "HelioRC", "GetFPV: Manufacturer HelioRC <https://www.getfpv.com/discontinued/helio-spring-imu-f-aio-flight-controller-32khz-osd-butterflight.html>")

# ---- name corrections (opaque firmware IDs -> brand)
crename("GSKY", "Goosky", "Rotorflight ID GSKY = Goosky brand (GOOSKY_F4MINI / F701)", "https://rotorquest.com/products/goosky-f701-elrs-rotorflight-flybarless-unit-w-built-in-elrs-receiver-dawn-blue")
cset("Goosky", "local_name", "Shenzhen Goosky Innovation Technology Co., Ltd. (per ChatGPT-cited gooskyrc.com; not re-opened)", "registered name candidate", "https://www.gooskyrc.com/Content/3026076.html")
crename("FWRF", "Flywing", "Rotorflight ID FWRF = Flywing (Rotorflight docs + retailer brand)", "https://pkaighin.github.io/Rotorflight-Docs/docs/Controllers/flywingf405heli")
cset("FDRC", "local_name", "FlyDragon brand (sold as Steam / SteamRC FlyDragon)", "retailers list FlyDragon under SteamRC; legal maker not confirmed", "https://helidirect.com/products/rotorflight-flydragon-gyroscope-built-in-elrs-receiver")

# ---- confirmations (level C -> B)
for pid in ["board:GOOSKYF701", "board:GOOSKYF4MINI"]:
    confirm(pid, "Rotorflight manufacturer_id GSKY; retailer brand Goo-sky <https://rotorquest.com/products/goosky-f701-elrs-rotorflight-flybarless-unit-w-built-in-elrs-receiver-dawn-blue>")
for pid in ["board:FLYWINGHELI405", "board:FLYWINGHELI405M"]:
    confirm(pid, "Rotorflight docs 'Flywing Heli405' targets FLYWING_HELI405/M; retailers brand Flywing <https://pkaighin.github.io/Rotorflight-Docs/docs/Controllers/flywingf405heli>")
for pid in ["board:FLYDRAGONPRO42688", "board:FLYDRAGONPRO6000", "board:FLYDRAGONV1", "board:FLYDRAGONV2", "board:FLYDRAGONV22"]:
    confirm(pid, "Rotorflight config manufacturer_id FDRC <" + RF + "FDRC-FLYDRAGON_V2.config>; FlyDragon FBL sold by SteamRC <https://helidirect.com/products/rotorflight-flydragon-gyroscope-built-in-elrs-receiver>")
confirm("board:CUAVNORA", "CUAV store: Nora series designed by CUAV (ChatGPT source) + hwdef 'CUAV-Nora'")
confirm("board:CUAVX7", "CUAV store: X7 series designed by CUAV (ChatGPT source) + hwdef 'CUAV-X7'")
confirm("board:CUAVPIXHACKV3", "PX4 docs list CUAV Pixhack v3 (FMUv3) <https://docs.px4.io/main/en/flight_controller/autopilot_pixhawk_standard>")
confirm("board:DROTEKP3PRO", "PX4 docs: Pixhawk 3 Pro designed by Drotek and PX4 <https://docs.px4.io/main/en/flight_controller/pixhawk3_pro>")
confirm("board:JHEMCUGSF405ARX2", "Variant of JHEMCU GSF405A (confirmed in sample); jhemcu.com = Shenzhen Jinhang Electronic Co., Ltd")
for pid in ["board:SKYVIPERV2450", "board:SKYVIPERF412REV1", "board:SKYVIPERJOURNEY"]:
    confirm(pid, "ArduPilot docs: SkyRocket SkyViper drones run ArduPilot <https://ardupilot.org/copter/docs/skyrocket.html>; drone-integrated FC")
confirm("board:JUMPERXIAKE800", "Jumper XiaKe800 VTOL ships a PIX-based tailored FC; ArduPilot forum thread on the hwdef <https://discuss.ardupilot.org/t/jumper-xiake-800-flight-controller/93380>")

# ---- notes on rejected / unconfirmed findings
pset("board:FENIXF405", "notes", "Not reclassified: ChatGPT suggested not_a_product, but Rotorflight lists it under FOSS and Airbot sells a 'Fenix' FC line; maker unresolved.", "ChatGPT finding rejected", "https://www.betaflight.com/docs/wiki/boards/current/AIRBOTSUPERF4")
pset("board:FISHDRONEF4", "notes", "ChatGPT proposed 'FishDroneTeam' from the Betaflight archive page; could not be re-checked, left unattributed.", "ChatGPT finding not confirmed", "https://betaflight.com/docs/wiki/boards/archive/FISHDRONEF4")

# ---- registry-only flag (board ID reserved in ArduPilot, no config file in any firmware)
fw = P.firmware.fillna("")
reg = fw.str.contains("registry") & ~fw.str.contains(r"ArduPilot \+|PX4|Betaflight|INAV|Rotorflight", regex=True) & P.source.str.startswith("Open-source")
P["registry_only"] = reg.map({True: "True", False: "False"})
log.append(dict(date=TODAY, table="products", id="(all)", field="registry_only (new column)", old="", new=f"{int(reg.sum())} rows True",
                reason="registry IDs are reservations, not confirmed products; count them separately", evidence="Tools/AP_Bootloader/board_types.txt"))

# ---- n_products recount (delta) for touched companies
def counts(df): return df[df.duplicate_of.isna() | (df.duplicate_of == "")].groupby("company").size()
P0 = pd.read_csv(f"{W}/fc_master_products.csv", dtype=str)
ren = {"GSKY": "Goosky", "FWRF": "Flywing"}
c_old = counts(P0.assign(company=P0.company.replace(ren))); c_new = counts(P)
for name in set(c_old.index) | set(c_new.index):
    d = int(c_new.get(name, 0)) - int(c_old.get(name, 0))
    if d and (C.company == name).any():
        i = C.index[C.company == name][0]
        cset(name, "n_products", str(int(float(C.at[i, "n_products"] or 0)) + d), "recount after round-2 attributions", "")

# ---- decision for every ChatGPT row
g = pd.read_csv(G, dtype=str)
DEC = {"board:FISHDRONEF4": "not applied (source could not be re-checked)", "board:FENIXF405": "rejected (Airbot Fenix line suggests a real product)"}
g["decision"] = [DEC.get(p, "applied") for p in g.product_id]
g["note"] = ["country left untagged (HQ rule: phone code + address must agree)" if (isinstance(c, str) and c and p in
             {"board:ATLASCONTROL", "board:GOOSKYF701", "board:GOOSKYF4MINI"}) else "" for p, c in zip(g.product_id, g.proposed_country)]

P.to_csv(f"{W}/fc_master_products.csv", index=False)
C.to_csv(f"{W}/fc_master_companies.csv", index=False)
pd.concat([L, pd.DataFrame(log)], ignore_index=True).to_csv(f"{W}/vendor_verification_changelog_{TODAY}.csv", index=False)
g.to_csv(f"{W}/gpt_review_decisions_{TODAY}.csv", index=False)
cen = P[P.source.str.startswith("Open-source") & (P.duplicate_of.isna() | (P.duplicate_of == ""))]
print(len(log), "round-2 changes;", len(C), "companies; registry_only", int(reg.sum()))
print(cen.vendor_verification.str[0].value_counts().to_string())
print(g.decision.value_counts().to_string())
