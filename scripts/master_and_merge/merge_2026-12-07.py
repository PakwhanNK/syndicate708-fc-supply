"""Merge pass 2026-12-07.

Applies to the master files and the US drone-maker list:
  1. Nov 30 Bloomberg/Capital IQ log + Dec 2 vendor press-release log -> one links table
  2. Freefly conflict resolved (co-developed)
  3. Drone Dominance vendor sourcing (drone_dominance_vendors_fc_2026-12-07.csv)
  4. 8 verified US makers from us_maker_candidates_check_2026-11-19 (+ Perennial as review)
  5. Nov 16 census expansion (40 boards, 11 makers) with HQ checks done 2026-12-07

Inputs are read from IN (a copy of the Drive data folder); outputs go to OUT.
Original master files are copied to OUT/master/_pre_merge_2026-12-07/ first.
"""
import pandas as pd, numpy as np, re, shutil, sys, os

IN, OUT = sys.argv[1], sys.argv[2]
TODAY = '2026-12-07'
os.makedirs(f'{OUT}/master/_pre_merge_{TODAY}', exist_ok=True)
os.makedirs(f'{OUT}/sourcing', exist_ok=True)
os.makedirs(f'{OUT}/master/tier_test_2026-11-13', exist_ok=True)
for f in ['fc_master_companies.csv', 'fc_master_products.csv']:
    shutil.copy(f'{IN}/master/{f}', f'{OUT}/master/_pre_merge_{TODAY}/{f}')
shutil.copy(f'{IN}/master/tier_test_2026-11-13/fc_capability_levels_clean.csv',
            f'{OUT}/master/_pre_merge_{TODAY}/fc_capability_levels_clean.csv')

log = []  # changelog rows
def note(file, key, field, old, new, why):
    log.append(dict(file=file, key=key, field=field, old=old, new=new, reason=why))

def append_text(old, add):
    old = '' if pd.isna(old) else str(old)
    if add in old:
        return old
    return (old + ' ' + add).strip() if old else add

# ------------------------------------------------------------------ 1. links table
term = pd.read_csv(f'{IN}/sourcing/fc_sourcing_terminal_log_2026-11-30.csv')
web = pd.read_csv(f'{IN}/sourcing/fc_vendor_customers_web_2026-12-02.csv')
ddp = pd.read_csv(f'{OUT}/sourcing/drone_dominance_vendors_fc_2026-12-07.csv')

TYPE_MAP = {
    'merchant_fc': 'merchant_fc', 'merchant_fc (retrofit kits)': 'merchant_fc',
    'merchant_fc_or_autonomy': 'merchant_fc', 'in_house': 'in_house', 'whole_platform': 'whole_platform',
    'subsystem_bought': 'subsystem_bought', 'autonomy_bought': 'autonomy_bought',
    'autonomy_licensed': 'autonomy_licensed', 'software_licensed': 'software_licensed',
    'partnership': 'partnership', 'crewed_outsourced': 'crewed_outsourced',
    'candidate_vendor': 'candidate_vendor', 'reclassify_as_supplier': 'supplier_side',
    'contract_manufacturing': 'contract_manufacturing', 'none_disclosed': 'none_disclosed',
    'unknown': 'unknown', 'merchant_components': 'merchant_components',
}
links = []
for _, r in term.iterrows():
    links.append(dict(buyer=r.company, buyer_country=r.country, supplier=r.counterparty,
        item=r.component, sourcing_type=TYPE_MAP.get(r.sourcing_type, r.sourcing_type) if pd.notna(r.sourcing_type) else 'none_disclosed',
        is_fc_link=None, confidence=r.confidence, evidence=r.note, source=f'{r.source_db}: {r.source_doc}',
        source_date=r.source_date, origin='fc_sourcing_terminal_log_2026-11-30'))
for _, r in web.iterrows():
    links.append(dict(buyer=r.customer_or_partner, buyer_country=r.customer_country, supplier=r.vendor,
        item=r['product'], sourcing_type=TYPE_MAP.get(r.sourcing_type, r.sourcing_type) if pd.notna(r.sourcing_type) else 'volume_proxy_or_none',
        is_fc_link=None, confidence=r.confidence, evidence=r.note, source=r.source, source_date=r.date,
        origin='fc_vendor_customers_web_2026-12-02'))
L = pd.DataFrame(links)

# Freefly resolution
m = L.buyer.eq('Freefly Systems')
L.loc[m, 'sourcing_type'] = 'co_developed'
L.loc[m, 'evidence'] = ('RESOLVED 2026-12-07: co-developed. Astro runs a Freefly-designed and -built version of Auterion '
                        'Skynode (Freefly knowledge base); Alta 6/8 used Freefly\'s own Synapse FC. Master list and US list now agree.')
L.loc[m, 'source'] = 'freeflysystems.com/knowledge-base/what-flight-controller-does-astro-use; auterion.com (Freefly CEO quote)'
note('fc_sourcing_links', 'Freefly Systems', 'sourcing_type', 'merchant_fc', 'co_developed', 'Freefly KB: Freefly-built licensed Skynode')

for _, r in ddp.drop_duplicates(['vendor', 'fc_source', 'fc_vendor']).iterrows():
    st = {'in-house': 'in_house', 'outsourced': 'merchant_fc', 'unknown': 'unknown'}[r.fc_source]
    L.loc[len(L)] = dict(buyer=r.vendor, buyer_country=r.us_made, supplier=(r.fc_vendor if pd.notna(r.fc_vendor) and r.fc_vendor else '(not found)'),
        item='FC on Drone Dominance FPV', sourcing_type=st, is_fc_link=True, confidence=r.fc_confidence if pd.notna(r.fc_confidence) else '',
        evidence=r.fc_evidence, source=r.fc_source_url, source_date='2026', origin='drone_dominance_vendors_fc_2026-12-07')

FC_TYPES = {'merchant_fc', 'in_house', 'co_developed', 'whole_platform', 'supplier_side', 'candidate_vendor'}
L['is_fc_link'] = L.apply(lambda r: True if r.is_fc_link is True else (r.sourcing_type in FC_TYPES and 'FC' in str(r.item) or r.sourcing_type in {'merchant_fc', 'co_developed'}), axis=1)
L.to_csv(f'{OUT}/sourcing/fc_sourcing_links_{TODAY}.csv', index=False)

# ------------------------------------------------------------------ 2-4. US drone-maker list
us = pd.read_csv(f'{IN}/sourcing/us_drone_makers_required_tier_2026-11-19.csv')
F = 'us_drone_makers_required_tier'
def upd(firm, **kw):
    idx = us.index[us.firm == firm]
    assert len(idx) == 1, firm
    i = idx[0]
    for k, v in kw.items():
        old = us.at[i, k]
        if k in ('review_note', 'fc_source_evidence') and kw.get('_append', True):
            v = append_text(old, v)
        if str(old) != str(v):
            us.at[i, k] = v
            note(F, firm, k, old, v, kw.get('_why', 'merge 2026-12-07'))

DDP_NOTE = lambda s: f'Drone Dominance: {s}.'
upd('Freefly Systems', fc_source='co-developed',
    fc_source_evidence='Confirmed 2026-12-07: Astro runs a Freefly-designed and -built version of Auterion Skynode (Freefly KB).',
    fc_source_url='https://freeflysystems.com/knowledge-base/what-flight-controller-does-astro-use',
    review_note='Freefly conflict resolved 2026-12-07 (co-developed, not merchant).')
upd('Red Cat Holdings', fc_source='mixed (mostly in-house)',
    fc_source_evidence='FANG FPV line uses Unusual Machines Brave FC ($800k order, Oct 2025); Teal Black Widow FC stays in-house.',
    review_note='Changed in-house -> mixed 2026-12-07 (vendor press release).')
upd('Exyn Technologies', fc_source='outsourced',
    fc_source_evidence='Buys the whole airframe (DJI M210, then Easy Aerial Osprey) and adds its own autonomy; FC comes with the airframe.',
    review_note='Whole-platform buyer (Capital IQ + Exyn PR, 2026-11-30 pass).')
i = us.index[us.firm == 'Auterion'][0]
for k, v in dict(list_status='keep', required_tier='>=C2', fc_source='in-house', uas_groups='G1', G1=True,
                 market_orientation='military',
                 fc_source_evidence='Builds its own SLM-10 drone on its own Skynode; Drone Dominance Gauntlet I #5 (2,160 ordered).',
                 fc_source_url='https://insideunmannedsystems.com/gauntlet-phase-1-americas-new-champions-of-fpv-warfare/',
                 review_note='Moved from "not an FC buyer" to keep 2026-12-07: now fields its own drone (SLM-10). Also the main merchant FC vendor.').items():
    note(F, 'Auterion', k, us.at[i, k], v, 'Auterion fields SLM-10 drone'); us.at[i, k] = v
upd('Ascent AeroSystems', review_note=DDP_NOTE('Gauntlet I #10, 1,600 ordered; DDP drone FC not confirmed'))
upd('HUSH Aerospace', review_note='Alias: Halo Aeronautics (JV with By Light). ' + DDP_NOTE('Gauntlet I #9 as Halo, 1,760 ordered'))
upd('Zepher, Inc.', foreign_parent='Heven AeroTech (Israel)', review_note='Parent Heven AeroTech builds in Winchester VA.')
upd('Griffon Aerospace', review_note=DDP_NOTE('Gauntlet I #7, 1,920 ordered and accepted; Scourge FPV; FC not named'))
upd('Nokturnal AI', review_note=DDP_NOTE('Gauntlet I #8, 1,840 ordered; airframe is Renegade UxS Nightmare (Danish design)'))
upd('Neros Technologies', review_note=DDP_NOTE('G1 2,400 + 2,000 + 800 bonus; G2 14,000 projected'))
upd('ModalAI, Inc.', review_note=DDP_NOTE('G1 #4, 2,240 ordered; G2 CQB #5, 4,000 projected'))

cand = pd.read_csv(f'{IN}/sourcing/us_maker_candidates_check_2026-11-19.csv')
new_rows = {
 'Vector (Vector Defense Inc.)': dict(firm='Vector Defense Inc.', firm_display='Vector', uas_groups='G1', G1=True, G2=False, G3=False,
     market_orientation='military', required_tier='C1 likely (FPV)', fc_source='unknown', list_status=f'added {TODAY}',
     review_note=DDP_NOTE('Gauntlet II CQB #4, 5,000 projected; Hammer FPV')),
 'Swarm Defense Technologies': dict(firm='Swarm Defense Technologies', uas_groups='G1', G1=True, G2=False, G3=False,
     market_orientation='military', required_tier='C1 likely (FPV)', fc_source='in-house',
     fc_source_evidence='Builds its own FCs, ESCs and firmware', list_status=f'added {TODAY}',
     review_note=DDP_NOTE('Gauntlet II Deep Strike #5, 4,000 minimum order ($25M)')),
 'AG3 Labs': dict(firm='AG3 Labs', uas_groups='G1', G1=True, G2=False, G3=False, market_orientation='military',
     required_tier='C1 likely (FPV)', fc_source='unknown', list_status=f'added {TODAY}',
     review_note='SPADE FPV; entered Gauntlet II via Mountain Horse (integrator, excluded).'),
 'GreenSight': dict(firm='GreenSight', uas_groups='G1', G1=True, G2=False, G3=False, market_orientation='dual_use',
     required_tier='>=C2', fc_source='in-house', fc_source_evidence='Also an FC maker (UltraBlue / MicroBlue boards in the census).',
     list_status=f'added {TODAY}', review_note='DDP Gauntlet I entrant; golf/farm drones built in Boston.'),
 'EagleNXT (AgEagle)': dict(firm='EagleNXT (AgEagle)', uas_groups='G1', G1=True, G2=False, G3=False, market_orientation='dual_use',
     required_tier='>=C2', fc_source='in-house', fc_source_evidence='eBee autopilot came in-house with the 2021 senseFly acquisition (AgEagle 10-K).',
     list_status=f'added {TODAY}', review_note='Allen TX eBee VISION line opened May 2026; Swiss line continues.'),
 'Purple Rhombus': dict(firm='Purple Rhombus', uas_groups='G2', G1=False, G2=True, G3=False, market_orientation='military',
     required_tier='>=C2', fc_source='unknown', list_status=f'added {TODAY}', review_note='Grackle Group 2 UAS; Blue UAS cleared.'),
 'Envision Technology': dict(firm='Envision Technology', market_orientation='military', required_tier='>=C2', fc_source='unknown',
     list_status=f'added {TODAY}', review_note='PROTEUS DK40 drone kit (Army PBAS); Blue UAS cleared. US production medium confidence.'),
 'Colsa': dict(firm='Colsa', market_orientation='military', required_tier='>=C2', fc_source='unknown',
     list_status=f'added {TODAY}', review_note='CDS-100 Crest / CDU-300 Talon on Blue UAS; designs and assembles in Huntsville.'),
 'Perennial Autonomy': dict(firm='Perennial Autonomy', uas_groups='G1', G1=True, G2=False, G3=False, market_orientation='military',
     required_tier='C1 likely (FPV)', fc_source='unknown', list_status='review: US airframe production unconfirmed',
     review_note='Alias Napatree Technology. ' + DDP_NOTE('G1 #3, 2,320 ordered; G2 Deep Strike #1, 8,000 projected') +
                 ' Merops made in Germany; warheads in McAlester OK.'),
}
add = []
for cname, row in new_rows.items():
    c = cand[cand.candidate == cname].iloc[0]
    assert not us.firm.str.lower().eq(row['firm'].lower()).any(), row['firm']
    row = {**row, 'firm_display': row.get('firm_display', row['firm']), 'evidence': c.evidence, 'url': c.source_url,
           'basis': f'us_maker_candidates_check_2026-11-19 ({c.verdict}; {c.us_production})', 'operating_status': 'active'}
    add.append(row)
    note(F, row['firm'], '(new row)', '', row['list_status'], f'candidate check verdict: {c.verdict}')
us = pd.concat([us, pd.DataFrame(add)], ignore_index=True)
us.to_csv(f'{OUT}/sourcing/us_drone_makers_required_tier_{TODAY}.csv', index=False)

# ------------------------------------------------------------------ 5. master companies/products
comp = pd.read_csv(f'{IN}/master/fc_master_companies.csv')
prod = pd.read_csv(f'{IN}/master/fc_master_products.csv')
cl = pd.read_csv(f'{IN}/master/tier_test_2026-11-13/fc_capability_levels_clean.csv')
FC = 'fc_master_companies'
def cupd(company, add_evidence=None, add_source=None, **kw):
    idx = comp.index[comp.company == company]
    assert len(idx) == 1, company
    i = idx[0]
    if add_evidence:
        new = append_text(comp.at[i, 'evidence'], add_evidence)
        note(FC, company, 'evidence', '(appended)', add_evidence, 'merge 2026-12-07'); comp.at[i, 'evidence'] = new
    if add_source:
        old = '' if pd.isna(comp.at[i, 'sources']) else comp.at[i, 'sources']
        if add_source not in old:
            comp.at[i, 'sources'] = (old + '; ' + add_source).strip('; ')
            comp.at[i, 'n_sources'] = (0 if pd.isna(comp.at[i, 'n_sources']) else comp.at[i, 'n_sources']) + 1
    for k, v in kw.items():
        note(FC, company, k, comp.at[i, k], v, 'merge 2026-12-07'); comp.at[i, k] = v

VP = 'Vendor press releases (2026-12-02)'
BB = 'Bloomberg / Capital IQ pass (2026-11-30)'
DD = 'Drone Dominance leaderboard (2026-09)'
cupd('Freefly Systems', atlas_role='Drone OEM, co-developed FC (Freefly-built licensed Auterion Skynode) + own Synapse on older Alta',
     add_evidence='Resolved 2026-12-07: Freefly KB says Astro runs a Freefly-designed and -built version of Auterion Skynode, so co-developed rather than merchant.',
     add_source='Freefly knowledge base')
cupd('Rotor Riot', atlas_role='FC maker (Blue UAS listed); brand of Unusual Machines (UMAC)',
     add_evidence=('Parent Unusual Machines (NYSE American: UMAC, also owns Fat Shark). Named FC customers: Red Cat FANG FPV '
                   '(Brave FC, $800k order), Dynamic Aerospace Systems, Strategic Logix (primary supplier). UMAC says it supplies '
                   'Drone Dominance vendors; pipeline "a couple hundred million" through 2027 (Q3 2026 call).'),
     add_source=VP)
cupd('Auterion', add_evidence=('Also fields its own drone (SLM-10; DDP Gauntlet I #5, 2,160 ordered). Named FC customers: Freefly (co-dev), '
                              'SkyFall (50,000 Shrike with Skynode S), Watts Innovations, starcopter, Thunder Tiger (25,000 drones), C-Astral, '
                              'Airlogix; 33,000 Skynode strike kits to Ukraine via DoD ($50M).'), add_source=VP)
cupd('ModalAI', add_evidence=('Also fields its own drone (Seeker Vision; DDP G1 #4 2,240, G2 CQB #5 4,000). Named FC customers: RDARS, '
                             'XTEND (VOXL 2 across its drones, 2023); VOXL 2 used by >200 integrators within a year.'), add_source=VP)
cupd('Ewing Aerospace', add_evidence='NDAA-compliant STM32H7 FC line launched for the Drone Dominance Program; PCB fab and SMT in its Ohio facility.',
     add_source='Ewing Aerospace press release (EIN Presswire)')
cupd('Lockheed Martin', add_evidence='Kestrel came with Procerus Technologies (acquired Jan 2012); C-Astral co-developed its earlier autopilot on Kestrel 2.',
     add_source=VP)
cupd('Embention (Veronte)', add_evidence='Vendor site lists a Veronte partnership with Amazon Prime Air (scope unclear).', add_source=VP)
cupd('SkyFall', atlas_role='Drone OEM, FC/autonomy from Auterion (Skynode S)',
     add_evidence='Confirmed: 50,000 Shrike drones ship with Auterion Skynode S (deliveries from July 2026, integration in Germany). UK partner Skycutter won DDP Gauntlet I with the Shrike 10-F.',
     add_source=VP)
cupd('GreenSight', add_evidence='Also a US drone maker (DDP Gauntlet I entrant); drones made in Boston.', add_source='US maker check (2026-11-19)')
cupd('Orqa', add_evidence='US arm Orqa US won DDP Gauntlet II CQB #2 (7,000 projected), built in Port Orange FL with By Light.', add_source=DD)

def newco(**kw):
    assert not comp.company.str.lower().eq(kw['company'].lower()).any(), kw['company']
    base = {c: np.nan for c in comp.columns}
    base.update(kw)
    base['n_sources'] = len(str(kw.get('sources', '')).split(';')) if kw.get('sources') else np.nan
    comp.loc[len(comp)] = base
    note(FC, kw['company'], '(new row)', '', kw.get('category'), kw.get('_why', 'merge 2026-12-07'))

newco(company='Neros Technologies', country='United States', atlas_role='Drone OEM, in-house FC (FPV)', category='inhouse',
      producer_status='confirmed', confidence='High', top_tier='Unknown (in-house)', top_tier_source='US maker list (2026-11-19)',
      group_max='G1', website='https://neros.tech', evidence='Designs its own flight computer, motor driver, radio and video link (CTO podcast, job ads). DDP G1 2,400 + 2,800 bonus; G2 14,000 projected; USMC ~8,000.',
      sources='US maker list (2026-11-19); ' + DD)
newco(company='Swarm Defense Technologies', country='United States', atlas_role='Drone OEM, in-house FC (FPV)', category='inhouse',
      producer_status='likely', confidence='Medium', top_tier='Unknown (in-house)', top_tier_source='Interesting Engineering (2026-09)',
      group_max='G1', evidence='Builds its own FCs, ESCs and firmware in Auburn Hills MI. DDP G2 Deep Strike #5, 4,000 minimum order.',
      sources='Interesting Engineering; ' + DD)
newco(company='Ukrainian Defense Drones', country='Ukraine', atlas_role='Drone OEM, in-house FC (FPV)', category='inhouse',
      producer_status='confirmed', confidence='Medium', top_tier='Unknown (in-house)', top_tier_source='Inside Unmanned Systems (2026)',
      group_max='G1', evidence='Makes its own FCs, ESCs, radios and VTXs; PCBs produced locally. DDP G1 #6, 2,000 delivered and accepted.',
      sources='Inside Unmanned Systems; ' + DD)
newco(company='Palladyne AI', country='United States', atlas_role='Candidate FC/autonomy vendor (10-K names ModalAI, ARK as competitors)',
      category='candidate', producer_status='unsure', confidence='Medium', top_tier='N/A (not an FC maker)',
      evidence='Palladyne 10-K lists ModalAI, ARK Electronics and Applied Navigation as competitors; supplies AI autonomy to Draganfly.',
      sources=BB)
newco(company='Dronesmith Technologies', country='United States', atlas_role='FC maker (Luci, 2016); likely inactive', category='maker',
      producer_status='likely', confidence='Low', top_tier='Unknown', active='likely inactive', last_product_year=2016,
      evidence='Luci developer flight controller (2016). Found via Capital IQ screen 2.', sources='Capital IQ screen 2 (2026-12-01); Medium / sUAS News')

# census expansion makers (HQ checks 2026-12-07; rule = phone code + address agree)
HQ = {
 'ENAC': ('France', 'High', 'phone +33 5 62 17 40 00 and address 7 av. Edouard Belin, Toulouse agree', 'https://www.enac.fr', 'maker',
          'University UAV lab; open Paparazzi autopilot boards (Chimera, Tawaki)'),
 'Parrot': ('France', 'High', 'phone +33 1 48 03 60 60 and address 174-178 quai de Jemmapes, Paris agree (RCS 394 149 496)', 'https://www.parrot.com', 'inhouse',
            'Drone OEM with built-in FC (Bebop, Disco on Parrot P7); Paparazzi supports them. ANAFI USA assembled in Massachusetts.'),
 'Spektrum (Horizon Hobby)': ('United States', 'High', 'Horizon Hobby: 4105 Fieldstone Rd, Champaign IL and US phone (877-504-0233) agree', 'https://www.horizonhobby.com', 'maker',
            'Spektrum F400 FC (EmuFlight target); Spektrum is a Horizon Hobby brand'),
 'Flyduino (KISS)': ('Germany', 'Medium', 'German site (flyduino.net, EUR prices); EU responsible party meilon GmbH (Remagen) is a retailer; own address/phone not found', 'https://www.flyduino.net', 'maker',
            'KISS FC line (closed KISS firmware); KISS FC V2 F7 has an EmuFlight target'),
 '1BitSquared': ('Not yet tagged', 'Low', 'Candidate US (Oregon per 2014 press; USD store + German store); site lists no address or phone', 'https://1bitsquared.com', 'maker',
            'Lisa/M, Lisa/MX, Lisa/MX-S, Lisa/S Paparazzi autopilots'),
 'LYI Innovation': ('Not yet tagged', 'Low', 'Candidate China (QUICKSILVER links a WeChat article); no address or phone', '', 'maker', 'LYI F722D'),
 'NavStik Autonomous Systems': ('Not yet tagged', 'Low', 'Candidate India (Pune startup listing); discontinued', '', 'maker', 'NavStik v1.0 (legacy); later NavStik Labs / FlytOS'),
 'Krooz': ('Not yet tagged', 'Low', 'Unidentified; same brand as KROOZX no-vendor census board', '', 'maker', 'KroozSD (legacy)'),
 'Fractal Engineering': ('Not yet tagged', 'Low', 'US resellers only; founder location not stated', '', 'maker', 'Fractal SP8 AIO (1S whoop)'),
 'Mode2': ('Not yet tagged', 'Low', 'Unidentified (MANUFACTURER_ID MOD2)', '', 'maker', 'Mode2 FLUX'),
 'FullSpeed': ('Not yet tagged', 'Low', 'Unverified brand (MANUFACTURER_ID CUST)', '', 'maker', 'FullSpeed F411'),
}
MAKER_ALIAS = {'Spektrum (Horizon Hobby)': 'Spektrum (Horizon Hobby)', 'Flyduino (KISS)': 'Flyduino (KISS)', 'Mode2 (MOD2)': 'Mode2',
               'Drotek (ENAC design)': 'Drotek', 'TUNERC (FPVCycle brand)': 'TUNERC', 'T-Motor': 'T-motor'}
for co, (ctry, conf, basis, site, cat, ev) in HQ.items():
    newco(company=co, country=ctry, atlas_role=('Drone OEM, in-house FC' if cat == 'inhouse' else 'FC board brand (open-source firmware)'),
          category=cat, producer_status='confirmed' if conf != 'Low' else 'likely', confidence=conf, top_tier=None,
          top_tier_source='Census expansion (2026-11-16)', website=site, evidence=ev, hq_basis=basis,
          sources='Open-source FC census expansion (EmuFlight / QUICKSILVER / Paparazzi, 2026-11-16)',
          _why=f'census expansion new maker; HQ {conf}')

exp = pd.read_csv(f'{IN}/global_census/census_expansion_2026-11-16/census_expansion_new_boards_2026-11-16.csv')
SRC = 'Open-source FC census expansion (EmuFlight / QUICKSILVER / Paparazzi, 2026-11-16)'
FW = {'EmuFlight': 'EmuFlight', 'QUICKSILVER': 'QUICKSILVER', 'Paparazzi UAV': 'Paparazzi'}
newp, newcl = [], []
for _, r in exp.iterrows():
    maker = r.maker
    if maker.startswith('(open design'):
        company, ctry, vv = np.nan, 'No vendor', 'D: no company (no vendor evidence)'
    else:
        company = MAKER_ALIAS.get(maker, maker)
        if company == 'NavStik Autonomous Systems': pass
        hit = comp[comp.company.str.lower() == company.lower()]
        assert len(hit) == 1, (maker, company)
        company = hit.company.iloc[0]; ctry = hit.country.iloc[0]
        vv = 'A: repo vendor field' if r.source != 'Paparazzi UAV' else 'B: repo text / same-family manufacturer ID'
    pid = 'board:' + re.sub(r'[^A-Z0-9]', '', r['product'].upper())
    if pid in set(prod.product_id) or pid in {x['product_id'] for x in newp}:
        pid = pid + 'X'  # keep unique; flagged in notes
    is_c1 = str(r.c_level_rule).startswith('C1')
    newp.append(dict(product_id=pid, product=r['product'], company=company, vendor_raw=maker, country=ctry,
        product_class='Open-source firmware board', tier='T1' if is_c1 else 'T2',
        tier_detail='T1 FPV/stabilization' if is_c1 else 'T2 lower bound (navigation firmware; IMU/CAN not checked)',
        firmware=FW[r.source], mcu=r.mcu, source=SRC, source_url=None, confidence='Medium',
        notes=r.notes, vendor_verification=vv, vendor_evidence=r.hq_evidence if pd.notna(r.hq_evidence) else None, registry_only=False))
    newcl.append(dict(product_id=pid, product=r['product'], company=company, vendor_verification=vv,
        vendor_evidence=r.hq_evidence if pd.notna(r.hq_evidence) else None, registry_only=False, hq_country=ctry,
        evidence_group='Open-source census', firmware=FW[r.source], mcu=r.mcu,
        c_level='C1' if is_c1 else 'C2', c_basis='measured (firmware family)' if is_c1 else 'lower bound (navigation firmware; IMU/CAN not checked)',
        level_reason=r.c_level_rule, source_dataset=SRC, c_range='C1' if is_c1 else 'C2–C3'))
    if company is not np.nan and isinstance(company, str):
        i = comp.index[comp.company == company][0]
        for k in ['n_products', 'n_open_boards', 'fw_boards']:
            comp.at[i, k] = (0 if pd.isna(comp.at[i, k]) else comp.at[i, k]) + 1
        if SRC not in str(comp.at[i, 'sources']):
            comp.at[i, 'sources'] = (str(comp.at[i, 'sources']) + '; ' + SRC) if pd.notna(comp.at[i, 'sources']) else SRC
for x in newp: note('fc_master_products', x['product_id'], '(new row)', '', x['company'], 'census expansion 2026-11-16')

# top_tier for new census makers from their boards
for co in HQ:
    i = comp.index[comp.company == co][0]
    tiers = [x['tier'] for x in newp if x['company'] == co]
    comp.at[i, 'top_tier'] = max(tiers) if tiers else 'Unknown'

prod = pd.concat([prod, pd.DataFrame(newp)], ignore_index=True)
cl = pd.concat([cl, pd.DataFrame(newcl)], ignore_index=True)
comp.to_csv(f'{OUT}/master/fc_master_companies.csv', index=False)
prod.to_csv(f'{OUT}/master/fc_master_products.csv', index=False)
cl.to_csv(f'{OUT}/master/tier_test_2026-11-13/fc_capability_levels_clean.csv', index=False)
pd.DataFrame(log).to_csv(f'{OUT}/master/merge_changelog_{TODAY}.csv', index=False)
print('links', L.shape, '| us', us.shape, '| comp', comp.shape, '| prod', prod.shape, '| cl', cl.shape, '| changes', len(log))
