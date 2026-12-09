import pandas as pd
E,Q,P='EmuFlight','QUICKSILVER','Paparazzi UAV'
# product, raw targets, source, maker, maker_in_master, hq_candidate, hq_evidence, mcu, notes
R=[
('BeeBrain BL','BEEBRAIN_BL',E,'NewBeeDrone',True,'','','F4','whoop AIO'),
('BeeBrain BL V2','BEEBRAIN_BL_V2_WHOOP_US/INTL; NBDBBBLV2',E,'NewBeeDrone',True,'','','F4',''),
('BeeBrain BL V3','BEEBRAIN_BL_V3_WHOOP_US/INTL; NBDBBBLV3',E,'NewBeeDrone',True,'','','F4',''),
('BeeBrain Pro','BEEBRAIN_PRO; _DSM_US/INTL; _FRSKY_US/INTL',E,'NewBeeDrone',True,'','','F4',''),
('BeeBrain Lite','BEEBRAIN_LITE; BEEBRAIN_LITED',E,'NewBeeDrone',True,'','','F4','LITED likely DSM variant'),
('Hummingbird F4 1S','HMBF41S_FRSKY_US/INTL; NBDHMBF41S',E,'NewBeeDrone',True,'','','F4',''),
('Hummingbird F4 Pro','HMBF4PRO_US/INTL; NBDHMBF4PRO',E,'NewBeeDrone',True,'','','F4',''),
('SucceX Mini F4','IFLIGHT_SUCCEX_MINI_F4',E,'iFlight',True,'','','F4',''),
('EMAX F411','EMAXF411',E,'EMAX',True,'','','F411',''),
('STRIX Binary F10','STRIXF10',E,'HelioRC',True,'','target.h: "STRIX Binary F10 by Helio" (MANUFACTURER_ID HESP)','F7',''),
('Fury F7','FURYF7',E,'Diatone',True,'','','F7',''),
('T-Motor F4 HD','TMOTORF4HD',E,'T-Motor',True,'','','F4',''),
('IF F4 Mini','IFF4_MINI',E,'FPV Model',True,'','','F4','manufacturer_id FPVM'),
('FPVCycle F710','FPVCYCLEF710',E,'TUNERC (FPVCycle brand)',True,'','','F7','FPVCycle F401 already in census under TUNERC'),
('Alienwhoop F7','ALIENWHOOPF7',E,'Alienwhoop',True,'','','F7',''),
('CLRacing F7 Dual','CLRACINGF7DUAL',E,'CLRACING LLC',True,'','','F7','dual-gyro version of CLRacing F7'),
('Mode2 FLUX','MODE2FLUX',E,'Mode2 (MOD2)',False,'','MANUFACTURER_ID MOD2 not in Betaflight manufacturer list; maker not identified','F4','NEW MAKER, unidentified'),
('Spektrum F400','SPEKTRUMF400',E,'Spektrum (Horizon Hobby)',False,'United States (candidate)','Spektrum is a Horizon Hobby brand; HQ not checked under phone+address rule','F4','NEW MAKER'),
('KISS FC V2 F7','KISSFCV2F7',E,'Flyduino (KISS)',False,'Germany (candidate)','Retail listings name Flyduino as manufacturer; EU responsible party is meilon GmbH (retailer, Remagen DE); Flyduino address not found','F7','NEW MAKER; KISS boards normally run closed KISS firmware'),
('FullSpeed F411','FULLSPEEDF411',E,'FullSpeed',False,'','target uses MANUFACTURER_ID CUST; brand not verified','F411','NEW MAKER, unverified'),
('JB F4','jbardwellf4',Q,'CLRACING LLC',True,'','','F405','Joshua Bardwell-branded board'),
('Cross F4','crossf4',Q,'Happymodel',True,'','','F411','could be a CrazyBee variant; check'),
('TBS Wing AIO','tbs_wing_aio',Q,'TBS (Team BlackSheep)',True,'','','H743',''),
('BH F405 V2','bhf405v2 (staging)',Q,'Brotherhobby Co., Ltd',True,'','manufacturer_id BROT (not defined in manufacturers.yaml)','F405','staging only; attribution by code'),
('LYI F722D','lyif722d',Q,'LYI Innovation',False,'China (candidate)','QUICKSILVER manufacturer URL is a WeChat article (mp.weixin.qq.com); no address/phone','F722','NEW MAKER'),
('Fractal SP8 AIO','sp8aio',Q,'Fractal Engineering',False,'','Store and US resellers (Pyrodrone, RaceDayQuads) found; founder location not stated','AT32F435','NEW MAKER; 1S whoop AIO co-developed with QUICKSILVER lead dev'),
('Apogee v1.0','apogee_1.0_chibios',P,'Drotek (ENAC design)',True,'','Paparazzi wiki: Drotek sells Apogee v1.0; code copyright ENAC','STM32F4','fixed-wing autopilot'),
('Chimera v1.0','chimera_1.0',P,'ENAC',False,'France (candidate)','ENAC UAV lab released Chimera (Paparazzi blog); ENAC is the French civil aviation university','STM32F7','NEW MAKER (university lab)'),
('Tawaki v1.x','tawaki_1.0; tawaki_1.1',P,'ENAC',False,'France (candidate)','ENAC chibios board files','STM32F7','NEW MAKER (university lab)'),
('Tawaki v2.0','tawaki_2.0',P,'ENAC',False,'France (candidate)','ENAC chibios board files; wiki lists Tawaki v2.01 as new','STM32H7','NEW MAKER (university lab)'),
('Lisa/M v2.x','lisa_m_2.0/2.1_chibios',P,'1BitSquared',False,'United States (candidate)','1BitSquared LLC; Eugene-Springfield, Oregon per 2014 press; also runs a German store','STM32F1','NEW MAKER'),
('Lisa/MX v2.1','lisa_mx_2.1_chibios',P,'1BitSquared',False,'United States (candidate)','as above','STM32F4','NEW MAKER'),
('Lisa/MX-S v1.0','lisa_mxs_1.0_chibios',P,'1BitSquared',False,'United States (candidate)','as above','STM32F4','NEW MAKER'),
('Lisa/S','lisa_s (legacy code)',P,'1BitSquared',False,'United States (candidate)','Lisa/S co-designed with TU Delft MAVLab, sold by 1BitSquared','STM32F1','NEW MAKER; legacy'),
('Bebop / Bebop 2','bebop; bebop2',P,'Parrot',False,'France (candidate)','Parrot drones with integrated Linux autopilot (P7 SoC)','Parrot P7 (Linux)','NEW MAKER; drone with built-in FC, not a sold board'),
('Disco','disco',P,'Parrot',False,'France (candidate)','as above','Parrot P7 (Linux)','NEW MAKER; fixed-wing drone with built-in FC'),
('KroozSD','krooz_sd (legacy code)',P,'Krooz',False,'','Paparazzi wiki page has no maker address; same brand as KROOZX (Betaflight census board with no vendor)','STM32F4','NEW MAKER, unidentified; legacy'),
('NavStik v1.0','navstik_1.0 (legacy code)',P,'NavStik Autonomous Systems',False,'India (candidate)','Venture Center (Pune) startup listing; founder IIT-Bombay alumnus; company later became NavStik Labs (FlytOS)','STM32F4','NEW MAKER; legacy, discontinued'),
('Lia v1.1','lia_1.1_chibios',P,'(open design, Paparazzi project)',None,'','Lisa/M derivative; no company','STM32F1','open design, not a company'),
('Lisa/L','lisa_l (legacy code)',P,'(open design, Paparazzi project)',None,'','archived board','STM32F1','open design, not a company'),
]
df=pd.DataFrame(R,columns=['product','raw_targets','source','maker','maker_in_master','hq_country_candidate','hq_evidence','mcu','notes'])
df['c_level_rule']=df.source.map({E:'C1 (Betaflight-family firmware, no stored missions)',Q:'C1 (Betaflight-family firmware, no stored missions)',P:'C2 lower bound (navigation firmware; IMU count/CAN not checked)'})
df['hq_tagged']=False  # HQ rule: needs phone code + address; none checked yet
df.to_csv('/mnt/user-data/outputs/census_expansion_new_boards_2026-11-16.csv',index=False)
# all extracted rows with status
y=pd.read_pickle('y.pkl'); x=pd.read_pickle('x.pkl')
x=x.merge(y[['board','source','status','base_key','near_census_keys']],on=['board','source'],how='left')
x['status']=x.status.fillna('already in census')
x.drop(columns=['board_key']).to_csv('/mnt/user-data/outputs/census_expansion_all_targets_2026-11-16.csv',index=False)
print(len(df)); print(df.groupby(['source','maker_in_master'],dropna=False).size())
nm=df[df.maker_in_master==False].maker.unique(); print(len(nm),list(nm))
print(x.groupby('source').size())
