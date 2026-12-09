"""Vendor-row re-run step for fc_capability_levels_clean.csv (formerly the v3 build): re-run of the 76 vendor-doc rows under rules 1-5.
Rule 1 same structured fields; 2 open config first; 3 silence -> Unresolved (C2-C3);
4 split lumped product lines (unknown variant -> lowest tier + flag); 5 config-dependent -> lower bound + flag.
2026-11-14: this step is already applied in fc_capability_levels_clean.csv; its log is merged into
fc_capability_levels_changelog.csv. Usage: python build_capability_levels.py SRC OUT LOG"""
import pandas as pd, sys
SRC, OUT, LOG = sys.argv[1], sys.argv[2], sys.argv[3]
d = pd.read_csv(SRC)
for c in ['can_count','redundancy_statement','source_type','c_status','c_range','rerun_flag','rerun_url']:
    d[c] = pd.NA
U = 'Unresolved'
# (imu, can, statement, source_type, c_level, c_status, flag, url)
R = {}
def s(pid, imu, can, stmt, st, lvl, status, flag='', url='', name=None):
    R[(pid, name)] = dict(imu_count=imu, can_count=can, redundancy_statement=stmt, source_type=st,
                          c_level=lvl, c_status=status, rerun_flag=flag, rerun_url=url)
RES, LBC, UNR = 'resolved', 'lower bound (config-dependent)', 'unresolved (no IMU/CAN spec published)'
# --- C1 FPV rows: unchanged tier, fields filled
for pid in ['s5:040','s5:064','s5:065']:
    s(pid, None, None, 'none stated', 'marketing', 'C1', RES, 'Betaflight-class FPV; tier from firmware family')
s('s5:072', 1, 0, 'single IMU (BMI270)', 'open config (Betaflight RRIOT_F722)', 'C1', RES)
# --- silent rows -> Unresolved
silent = {'s5:032':'ACSL AP3','usa:003':'Abaco VSM','s6:037':'Airelectronics U-Pilot','s6:030':'Arctic RAVN AR32FC',
 'usa:001':'BAE HFLCC','s5:006':'Beijing Chuangheng portfolio','s5:007':'Beijing Xiangyi','s6:021':'SwiftCore',
 'usa:002':'CMC FCC','s6:046':'Carbonix','s6:042':'Veronte LM','s5:012':'Feilizhikong','s6:047':'Synapse',
 's5:014':'Huizhou K9','s5:026':'Jaywing','s5:046':'Lihai','s6:022':'Moog Tern','s6:026':'Myson MKF7',
 's5:018':'Yingfei KFC300','tp:003':'SkyPulse Helios','s6:025':'Terra DFC','tp:002':'Tobas','s6:006':'VECTOR-300',
 's6:038':'V-Cortex','s5:049':'XDrone','s5:022':'Yifei Finix','s6:023':'Zuppa NavGati'}
for pid in silent:
    s(pid, None, None, 'not published', 'marketing', U, UNR, 'searched 2026-11-13: no IMU count or CAN spec')
s('s5:025', None, None, 'not published (PX4/ArduPilot compatible)', 'marketing', U, UNR, 'navigation firmware confirmed -> floor C2',
  'https://www.indiandefensenews.in/2025/11/bharath-components-unveils-indigenous.html')
s('s6:040', None, None, 'dual ARM clusters + dual DSPs; channel redundancy not stated', 'trade press', U, UNR,
  'processor count is not sensor/channel redundancy')
s('tp:001', None, 2, 'not published', 'marketing', U, UNR, 'CAN=2 known; IMU count unknown')
s('s6:028', None, 1, 'dual GNSS + dual compass; single "industrial-grade IMU" wording, count not stated', 'retailer/marketing', U, UNR,
  'likely single IMU -> probably C2', 'https://zbotic.in/product/vk-v9-ag-flight-controller/')
s('s6:031', None, None, 'triple redundant avionics (trade press, not vendor)', 'trade press', U, UNR,
  'secondary-source claim only; was C3')
# --- resolved C2 / config-dependent
s('s6:002', 1, None, 'single-string (redundant variant is separate product)', 'datasheet', 'C2', RES)
s('s6:001', None, 2, 'triple gyros/accels optional (Elite MAX)', 'datasheet', 'C2', LBC, 'C3 when redundancy option fitted')
s('s6:014', 1, None, 'single high-grade tactical IMU', 'datasheet', 'C2', RES, 'medium confidence')
s('s6:036', 2, 0, '2x ICM-42688-P; no native CAN (CAN needs Flight Core add-on)', 'datasheet + vendor forum', 'C2', LBC,
  'C3-capable with Flight Core / CAN carrier', 'https://forum.modalai.com/topic/1560/can-device-support')
s('s5:019', 1, None, 'single IMU; external IMU optional (sold separately)', 'user manual', 'C2', LBC,
  'C3 only with external IMU added', 'https://manuals.online/topxgun/controllers/t1/user-manual/1t5gq')
s('s6:048', None, None, 'A3: single IMU set (redundancy is A3 Pro)', 'datasheet', 'C2', RES, name='A3 flight controller')
s('s6:048', 3, None, 'A3 Pro: triple modular redundancy', 'datasheet', 'C3', RES, name='A3 Pro flight controller')
# --- C3 rows
c3 = {'s6:017':'Skynode GX','s6:015':'Skynode S','s6:016':'Skynode X','s6:019':'RasCore Air','s6:034':'Boundary.AI',
 's6:003':'Athena Redundant','s6:039':'IMMC','s6:008':'Veronte 4x','s6:013':'Veronte DRx','s5:042':'GD-K6X',
 's6:009':'Honeywell CFBW','s6:007':'MP2128 3X','s5:047':'Nepar','s6:044':'Schiebel','s6:041':'Nuobashi quad',
 's6:043':'SKELDAR','s6:027':'VK V7 Pro','s6:032':'wePilot3000'}
for pid in c3:
    s(pid, None, None, None, 'datasheet', 'C3', RES)   # statement kept from redundancy_evidence below
s('s6:011', 3, 2, '3 IMUs, 2 isolated CAN buses', 'hardware manual', 'C3', RES, '', 'https://manuals.embention.com/1x/en/009/technical/index.html')
s('s6:029', 3, 2, 'triple IMU, dual baro', 'open config (PX4/ArduPilot)', 'C3', RES)
s('s6:012', 3, None, 'triple IMU, dual baro, dual CPU, CAN hub', 'retailer/marketing', 'C3', RES, '',
  'https://rees52.com/products/jiyi-kplusplus-v2-flight-controller-kit-delhi')
for pid, why in {'s5:005':'redundancy not quantified','s6:035':'no source URL','s6:024':'triplex CPU claimed by reseller',
                 's6:005':'"physical and logical redundancy" not quantified','s6:004':'"physical and logical redundancy" not quantified'}.items():
    s(pid, None, None, None, 'marketing', 'C3', RES, 'low confidence: '+why)

# --- splits (rule 4): pid -> list of (new product name, overrides)
SPLIT = {
 's5:062': [('Galicia (Galychyna) v2 / v3 FPV FC', dict(c_level='C1')), ('Lviv v1 / v1.3 FPV FC (discontinued)', dict(c_level='C1'))],
 'tp:004': [('Apex autopilot (STM32H743)', {}), ('Radian F405 / H743', {}), ('Vector M.2', {})],
 's5:008': [('PALADIN V2', {}), ('PALADIN V3', {}), ('PALADIN Titan V4', {}), ('DRACO', {})],
 's6:010': [('Kestrel Autopilot v2.4', {}), ('Kestrel Autopilot v3.1', {})],
 's6:020': [('AP10.1 Automatic Control System', dict(can_count=1)), ('AP10.2 Mini', {})],
 's6:018': [('DCS 2 Default (ArduPilot hwdef Airvolute-DCS2)', dict(imu_count=2, can_count=2, source_type='open config (ArduPilot hwdef)')),
            ('DCS 2 Pixhawk v6X variant', dict(imu_count=3, source_type='datasheet')),
            ('DCS 2 FPV variant (CubePilot Cube)', dict(imu_count=3, source_type='datasheet'))],
 's5:038': [('YACS / YACS II attitude control (FAZER R)', dict(imu_count=1, c_level='C2', c_status=RES,
             redundancy_statement='three gyros + one accelerometer = one sensor set', source_type='vendor tech page')),
            ('FAZER R AP / G2 automatic flight system', {})],
}
base_split = {'s5:062': dict(c_status=RES, source_type='marketing', rerun_flag='Betaflight-class FPV'),
              'tp:004': dict(c_level=U, c_status=UNR, source_type='marketing', rerun_flag='variant spec not published'),
              's5:008': dict(c_level=U, c_status=UNR, source_type='retailer', rerun_flag='V2/V3/V4 share core params; IMU count not published'),
              's6:010': dict(c_level=U, c_status=UNR, source_type='datasheet', rerun_flag='"sensors cross-check each other"; no IMU count'),
              's6:020': dict(c_level=U, c_status=UNR, source_type='datasheet', rerun_flag='IMU count not published'),
              's6:018': dict(c_level='C3', c_status=RES, rerun_flag='', rerun_url='https://github.com/ArduPilot/ardupilot/tree/master/libraries/AP_HAL_ChibiOS/hwdef/Airvolute-DCS2'),
              's5:038': dict(c_level=U, c_status=UNR, source_type='vendor press release', rerun_flag='autopilot sensor set not published')}

log, rows = [], []
vend = d.c_basis.str.startswith('lower bound', na=False)
for i, r in d.iterrows():
    if not vend[i]:
        rows.append(r); continue
    pid = r.product_id
    if pid in SPLIT:
        for k, (nm, ov) in enumerate(SPLIT[pid]):
            n = r.copy(); n['product'] = nm; n['product_id'] = f'{pid}{"abcd"[k]}'
            for f, v in {**base_split[pid], **ov}.items(): n[f] = v
            if pd.isna(n['redundancy_statement']): n['redundancy_statement'] = r.redundancy_evidence if pd.notna(r.redundancy_evidence) else 'not published'
            rows.append(n); log.append((pid, r['product'], r.c_level, n['product_id'], nm, n['c_level'], n['c_status'], 'split (rule 4)'))
        continue
    key = (pid, r['product']) if (pid, r['product']) in R else (pid, None)
    if key not in R:
        raise SystemExit(f'no rule for {pid} {r["product"]}')
    n = r.copy()
    for f, v in R[key].items():
        if f in ('imu_count', 'can_count') and v is None: continue
        n[f] = v
    if pd.isna(n['redundancy_statement']): n['redundancy_statement'] = r.redundancy_evidence if pd.notna(r.redundancy_evidence) else 'not published'
    if R[key]['rerun_url']: n['rerun_url'] = R[key]['rerun_url']
    rows.append(n)
    if n['c_level'] != r.c_level or R[key]['c_status'] != RES:
        log.append((pid, r['product'], r.c_level, pid, r['product'], n['c_level'], n['c_status'], 'rerun rule 1-5'))
o = pd.DataFrame(rows).reset_index(drop=True)
o['c_range'] = o.c_level.map({'C1':'C1','C2':'C2','C3':'C3',U:'C2-C3'})
o.loc[o.c_status == LBC, 'c_range'] = 'C2 (C3 if configured)'
o.loc[o.c_basis.str.startswith('lower bound', na=False), 'c_basis'] = 'vendor docs (re-run v3)'
o.to_csv(OUT, index=False)
pd.DataFrame(log, columns=['old_id','old_product','old_level','new_id','new_product','new_level','new_status','change']).to_csv(LOG, index=False)
print(o.c_level.value_counts().to_dict())
v = o[o.c_basis == 'vendor docs (re-run v3)']
print('vendor rows', len(v), v.c_level.value_counts().to_dict(), v.c_status.value_counts().to_dict())
print('changes', len(log))
