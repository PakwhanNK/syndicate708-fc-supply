import pandas as pd
from statsmodels.stats.proportion import proportion_confint as ci
s=pd.read_csv('sample30.csv',dtype=str)
P=pd.read_csv('/home/claude/fix/fc_master_products.csv',dtype=str).set_index('product_id')
res={'board:SWANK1':('wrong','hwdef: "Swan-K1 (HWing) from Foxtech"; Swan is the airframe (HEQ); fixed to Foxtech'),
 'board:BCUBEF745V2':('not confirmed','README links only an AliExpress listing; no source names RCtoSky'),
 'board:CSKYAVEGALITER03':('not confirmed','registry ID name only; CSKY company / Russia HQ not confirmed'),
 'board:SAGEATF4':('not confirmed','INAV target name only; no maker page found')}
notes={'board:MROM10053':'registry prefix AP_HW_mRo-; likely a GPS peripheral','board:PIXHAWK6X':'hwdef: "for the HolybroV6X hardware"',
'board:CUBEREDSECONDARYIO':'Cube Red sold by CubePilot','board:SKYDROIDS3':'README: resellers linked from SKYDROID',
'board:CUBESOLO':'hwdef: "hex CUBE Black in a 3DR Solo"','board:SIYIUNIFC6PICO':'README: resellers linked from SIYI',
'board:SKYSTARSF405HD':'GetFPV lists Manufacturer: SkyStars','board:JFB200':'README: "JFB-200 flight controller of JAE"',
'board:HUMMINGBIRDFC305H7':'Hummingbird = NewBeeDrone brand; Betaflight sibling board','board:PIXSURVEYA1':'ArduPilot wiki: sold via makeflyeasy.com',
'board:CBUH7LCSTAMP':'README names CBUnmanned','board:MATEKH7A3WING':'hwdef: "Matek H7A3-Wing"','board:AIRLINK':'ArduPilot wiki Sky-Drones AIRLink',
'board:FLYSPARKF4V4':'Tindie: designed by FlySpark in India','board:F35LIGHTNING':'hwdef: "Furious FPV F35 Lightning"',
'board:IFLIGHTBLITZATF435':'iFlight shop page','board:CUAVNORA':'hwdef: "for CUAV-Nora"','board:OMNIBUSF4PROONE':'Omnibus = Airbot line',
'board:FMURT1062V1':'NXP i.MX RT1062 FMU reference (registry)','board:JHEMCUGSF405A':'hwdef "JHEMCU GSF405A"; retailers',
'board:BLUEBERRYF435WING':'INAV board identifier "BlueBerry"','board:GREENSIGHTMICROBLUE':'registry prefix GreenSight_',
'board:JHEMJHEF405':'README: produced by JHEMCU','board:AOCODARCF7MINI':'Betaflight sibling under SJET (= Aocoda-RC)',
'board:VIMDRONESMOSAICX5':'registry prefix; VimDrones also holds IDs 5820-5829','board:ATOMRCF405NAVI':'Betaflight files AtomRC boards under SKZO SkyZone'}
s['check']=[res.get(p,('confirmed',''))[0] for p in s.product_id]
s['check_evidence']=[res[p][1] if p in res else notes.get(p,'') for p in s.product_id]
s['final_company']=[P.company.get(p,'') for p in s.product_id]
s['final_level']=[P.vendor_verification.get(p,'') for p in s.product_id]
s.to_csv('/home/claude/fix/vendor_sample30_check_2026-11-13.csv',index=False)
n=len(s)
for lab in ['confirmed','wrong']:
    k=(s.check==lab).sum(); lo,hi=ci(k,n,method='wilson'); print(lab,k,n,round(k/n,3),round(lo,3),round(hi,3))
k=(s.check!='confirmed').sum(); print('not confirmed or wrong',k, [round(x,3) for x in ci(k,n,method='wilson')])
print(pd.crosstab(s.final_level,s.check))
