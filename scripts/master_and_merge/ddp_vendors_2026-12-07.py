"""Drone Dominance per-vendor quantities + FC sourcing (2026-12-07).

Sources: DDP leaderboard (vendor-data.js, current as of 2026-09-10) as tabulated by
drone-warfare.com and FlightBrief; Gauntlet II projected allocations (DDP results 2026-09-15);
company releases for Neros reallocated bonus; FC sourcing from Inside Unmanned Systems
vendor profiles, vendor press releases and the project's own US maker list.
"""
import pandas as pd, sys

OUT = sys.argv[1]

L = 'https://drone-warfare.com/research/drone-dominance-program/'
IUS = 'https://insideunmannedsystems.com/gauntlet-phase-1-americas-new-champions-of-fpv-warfare/'

rows = [
 # gauntlet, track, rank, vendor, units, units_basis, shipped, accepted, us_made, fc_source, fc_vendor, fc_conf, fc_evidence, fc_url
 ('G1','FPV',1,'Skycutter',2560,'ordered (base)',1280,0,'no (UK/Ukraine; SkyFall Shrike 10-F)','unknown','possibly Auterion (Skynode S)','low',
  'Same Shrike airframe that SkyFall ships to Ukraine with Auterion Skynode S; DDP variant redesigned without Chinese parts, FC not named','https://auterion.com/auterion-and-skyfall-to-ship-50000-shrike-strike-drones-to-ukraines-front-lines/'),
 ('G1','FPV',2,'Neros Technologies',2400,'ordered (base)',2400,2400,'yes','in-house','Neros','high',
  'Neros designs its own flight computer (project US list, 2026-11-19)','https://neros.tech'),
 ('G1','FPV',2,'Neros Technologies',2000,'bonus order 1',2000,640,'yes','in-house','Neros','high','as above',''),
 ('G1','FPV',2,'Neros Technologies',800,'bonus order 2 (reallocated, 2026-09-30)',None,None,'yes','in-house','Neros','high','as above','https://droneintelligence.ai/insights/drone-dominance-gauntlet-ii'),
 ('G1','FPV',3,'Perennial Autonomy (was Napatree)',2320,'ordered (base)',1160,120,'unclear (warheads in OK; Merops built in Germany)','unknown','','',
  'No FC named in any profile','https://insideunmannedsystems.com/component-shortages-slow-fpv-deliveries-from-drone-dominance-gauntlet-1-winners/'),
 ('G1','FPV',4,'ModalAI',2240,'ordered (base)',2240,2080,'yes','in-house','ModalAI (VOXL 2 Mini)','high',
  'Seeker Vision on its own VOXL 2 Mini autopilot',IUS),
 ('G1','FPV',5,'Auterion',2160,'ordered (base)',1120,520,'yes','in-house','Auterion (Skynode)','high',
  'SLM-10 reference drone on its own Skynode',IUS),
 ('G1','FPV',6,'Ukrainian Defense Drones',2000,'ordered (base)',2000,2000,'no (Ukraine)','in-house','UDD','medium',
  'Makes its own FCs, ESCs, radios and VTXs; PCBs produced locally',IUS),
 ('G1','FPV',7,'Griffon Aerospace',1920,'ordered (base)',1920,1920,'yes','unknown','','',
  'Scourge (with Kinetic Frames); NDAA-compliant; FC not named',IUS),
 ('G1','FPV',8,'Nokturnal AI',1840,'ordered (base)',1840,920,'design from Denmark (Renegade UxS Nightmare)','unknown','','',
  'Airframe is Renegade UxS Nightmare; FC not named',IUS),
 ('G1','FPV',9,'Halo Aeronautics (HUSH Aerospace + By Light)',1760,'ordered (base)',1760,880,'yes (HUSH, Tupelo MS)','unknown','','',
  'Perses FPV; FC not named',IUS),
 ('G1','FPV',10,'Ascent AeroSystems',1600,'ordered (base)',1600,1120,'yes','outsourced','CubePilot (Pixhawk Cube)','low',
  'US list tags Ascent outsourced (Cube) from its Spirit line; DDP entry (likely Spirit) not confirmed','https://insideunmannedsystems.com/gauntlet-phase-1-americas-new-champions-of-fpv-warfare/'),
 ('G1','FPV',11,'Farage Precision',1520,'ordered (base)',760,760,'no (built by Thunder Tiger, Taiwan)','unknown','possibly Auterion (Thunder Tiger JV)','low',
  'Thunder Tiger runs AuterionOS in its Taiwan program; DDP drone FC not named','https://www.armyrecognition.com/news/army-news/2026/taiwan-delivers-1-520-fpv-attack-drones-for-u-s-drone-dominance-program-to-reduce-reliance-on-china'),
 ('G2','Close Quarters Battle',1,'Neros Technologies',8000,'projected allocation',None,None,'yes','in-house','Neros','high','as above',L),
 ('G2','Close Quarters Battle',2,'Orqa US',7000,'projected allocation',None,None,'US arm of Croatian Orqa (Florida plant)','in-house','Orqa','medium',
  'Orqa is itself an FC maker (boards in the census)',L),
 ('G2','Close Quarters Battle',3,'XTEND',6000,'projected allocation ($40.5M)',None,None,'US arm of Israeli XTEND (Tampa plant)','outsourced','ModalAI (VOXL 2)','low',
  'XTEND adopted ModalAI VOXL 2 across its drones in 2023; STRIKER FC not confirmed','https://dronelife.com/2023/07/12/new-drones-will-advance-human-and-machine-collaboration-xtend-and-modalai-partner/'),
 ('G2','Close Quarters Battle',4,'Vector',5000,'projected allocation',None,None,'yes (Bluffdale UT)','unknown','','','Hammer FPV; FC not named',L),
 ('G2','Close Quarters Battle',5,'ModalAI',4000,'projected allocation',None,None,'yes','in-house','ModalAI','high','as above',L),
 ('G2','Deep Strike',1,'Perennial Autonomy (was Napatree)',8000,'projected allocation',None,None,'unclear','unknown','','','as above',L),
 ('G2','Deep Strike',2,'Hyperscale',7000,'projected allocation',None,None,'unknown','unknown','','','No public company details',L),
 ('G2','Deep Strike',3,'Neros Technologies',6000,'projected allocation',None,None,'yes','in-house','Neros','high','as above',L),
 ('G2','Deep Strike',4,'Skycutter',5000,'projected allocation',None,None,'no (UK/Ukraine)','unknown','possibly Auterion (Skynode S)','low','as above',L),
 ('G2','Deep Strike',5,'Swarm Defense Technologies',4000,'projected allocation (min. order, $25M)',None,None,'yes (Auburn Hills MI)','in-house','Swarm Defense','medium',
  'Builds its own FCs, ESCs and firmware','https://interestingengineering.com/military/4000-attack-drones-swarm-control-us-military'),
]
cols = ['gauntlet','track','rank','vendor','units','units_basis','shipped_2026_09_10','accepted_2026_09_10','us_made',
        'fc_source','fc_vendor','fc_confidence','fc_evidence','fc_source_url']
d = pd.DataFrame(rows, columns=cols)
d['units_source'] = L
d.to_csv(OUT, index=False)

# summary
def share(sub):
    t = sub.units.sum()
    g = sub.groupby('fc_source').units.sum()
    return t, g
for gname in ['G1','G2']:
    s = d[d.gauntlet==gname]
    t, g = share(s)
    print(gname, 'total', t)
    for k,v in g.items(): print(f'   {k:12} {v:7,.0f}  {v/t:5.1%}')
    nn = s[~s.vendor.str.startswith('Neros')]
    t2, g2 = share(nn)
    print('   excl. Neros', t2, {k: f'{v:,.0f} ({v/t2:.0%})' for k,v in g2.items()})
    us = s[s.us_made.str.startswith('yes')]
    print('   US-made units', us.units.sum())
