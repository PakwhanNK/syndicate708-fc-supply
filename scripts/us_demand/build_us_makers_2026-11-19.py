# Builds the US drone-maker list for FC demand (2026-11-19) from us209_required_tier.csv.
# - Adds Neros (missing from Nikhil's in-scope 209).
# - Labels AV as AeroVironment (it was already in the 209 under its new short name "AV").
# - Updates FC sourcing for AeroVironment, Red Cat Holdings, Teal Drones, Neros.
# - Adds review columns (list_status, parent_in_list, review_note) for the Nikhil check-in.
#   Nothing is deleted: rows proposed for removal are flagged, not dropped.
import pandas as pd, sys
src, out = sys.argv[1], sys.argv[2]
d = pd.read_csv(src)
d.insert(1, 'firm_display', d.firm)
d['list_status'] = 'keep'; d['parent_in_list'] = ''; d['review_note'] = ''

def upd(firm, **kw):
    m = d.firm.eq(firm); assert m.sum() == 1, firm
    for k, v in kw.items(): d.loc[m, k] = v

AV_EV = ('Mixed. In-house for Raven/Puma/Wasp + Switchblade: Army made AV sole-source for "RQ-20A Puma and RQ-11B spares '
         'and flight-control system" (2019); AV GNC jobs cover autopilot hardware, PCB design, flight control algorithms on AV hardware. '
         'Outsourced for JUMP 20 / T-20 (ex-Arcturus): Collins Piccolo (unverified for current build). P550: unknown.')
upd('AV', firm_display='AeroVironment, Inc. (AV)', fc_source='mixed (mostly in-house)',
    fc_source_evidence=AV_EV,
    fc_source_url='https://www.militaryaerospace.com/rf-analog/article/14071948/unmanned-rf-and-microwave-flight-control ; https://wellfound.com/jobs/4355534-gnc-engineer-ii',
    review_note='Same firm as "AeroVironment" in other files (renamed AV in 2025). BlueHalo LLC (acquired 2025) is a separate row.')

RC_EV = ('In-house FC design on PX4 (medium). Teal One had a PX4-based FC; Teal 2 FC is "MAVLink compliant"; Red Cat (South Salt Lake) '
         'firmware roles build firmware for "flight controllers, ESCs, GPS modules"; a Teal FCC part is marked "Teal Drones Proprietary". '
         'No merchant FC (ARK, ModalAI, Cube) link found. Exact board not public.')
RC_URL = 'https://embedded.jobs/job/Firmware-Engineer-with-Red-Cat-Holdings-eb0173 ; https://redcataerial.com/solutions/teal-2/ ; https://dronedj.com/2018/10/10/teal-one-drone/'
upd('Red Cat Holdings', fc_source='in-house', fc_source_evidence=RC_EV, fc_source_url=RC_URL,
    review_note='Parent of Teal Drones (2021) and FlightWave (2024); both are also rows.')
upd('Teal Drones', fc_source='in-house', fc_source_evidence=RC_EV, fc_source_url=RC_URL,
    list_status='review: subsidiary duplicate', parent_in_list='Red Cat Holdings',
    review_note='Red Cat subsidiary making the same products (Teal 2, Black Widow). Count units once, at the Red Cat level.')
upd('FlightWave Aerospace Systems Inc.', list_status='review: subsidiary', parent_in_list='Red Cat Holdings',
    review_note='Red Cat subsidiary (Edge 130, PX4 VTOL). Separate product line, so it can stay as its own row; tag the parent.')
upd('BlueHalo LLC', parent_in_list='AV',
    review_note='Acquired by AeroVironment (2025). Already tagged "not a drone" here.')

# Out of scope for FC demand (already bucketed this way in the 11-13 tagging)
for b, s in [('consumer/toy', 'out of scope: consumer/toy'), ('not FC buyer', 'out of scope: not an FC buyer'), ('not a drone', 'out of scope: not a drone maker')]:
    m = d.bucket.eq(b) & d.list_status.eq('keep'); d.loc[m, 'list_status'] = s
m = d.firm.eq('BlueHalo LLC'); d.loc[m, 'list_status'] = 'out of scope: not a drone maker'

# Firms that left the drone business (found 2026-11-17, us-fc-by-model-batch1)
upd('Plymouth Rock Technologies', list_status='review: exited drones',
    review_note='Renamed Aether Global Innovations (2023); drone units liquidated/divested 2023.')
upd('Physical Sciences Inc.', list_status='review: exited drones',
    review_note='InstantEye Robotics closed Aug 2022; support ended June 2023.')

# Neros: not in Nikhil's in-scope 209
neros = dict(firm='Neros Technologies', firm_display='Neros Technologies', uas_groups='G1', market_orientation='military',
    morphologies="['multirotor']", G1=True, G2=False, G3=False, score=None,
    required_tier='C1', c3_indicator='', basis='searched 11-19',
    evidence='Archer: FPV strike drone on Betaflight-derived firmware (C1). Archer AI adds terminal guidance + GPS-denied position hold, so may be C2; C1 kept as lower bound.',
    url='https://job-boards.greenhouse.io/nerostechnologies/jobs/5195301007', bucket='C1', c3_sign_sub='',
    fc_source='in-house',
    fc_source_evidence='Neros designs its own flight computer, motor driver, radio and video link on "$3 microcontrollers"; US-designed PCBAs (CTO Hichwa, Relentless podcast). Jobs: flight control + radio link code on Archer, STM32, Betaflight/PX4.',
    fc_source_url='https://bulletpointpodcast.com/relentless/manufacturing-american-drones-at-scale-olaf-hichwa-neros/',
    list_status='added 2026-11-19', parent_in_list='',
    review_note='Missing from the 209. Largest US unit volume in the units file (~27k Archers: USMC 8,000; DDP Gauntlet I 4,960; Gauntlet II 14,000). El Segundo CA, founded 2023.')
d = pd.concat([d, pd.DataFrame([neros])], ignore_index=True)

# Status fields from Nikhil's DB (via us_firms_ranked): the 209 is not all "active"
if len(sys.argv) > 3:
    r = pd.read_csv(sys.argv[3])[['firm', 'operating_status', 'foreign_parent']]
    d = d.merge(r, on='firm', how='left')
    d.loc[d.firm.eq('Neros Technologies'), 'operating_status'] = 'active'
d.to_csv(out, index=False)
if 'operating_status' in d: print(d.operating_status.value_counts(dropna=False).to_string())
print(len(d), 'rows'); print(d.list_status.value_counts().to_string()); print(); print(d.fc_source.value_counts().to_string())
