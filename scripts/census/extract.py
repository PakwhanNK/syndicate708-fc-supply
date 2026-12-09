import os,re,glob,yaml,pandas as pd
R='/home/claude/repos'
norm=lambda s: re.sub(r'[^A-Z0-9]','',str(s).upper())
rows=[]
# Betaflight unified-targets (legacy)
mf={}
for line in open(f'{R}/betaflight_unified-targets/Manufacturers.md'):
    m=re.match(r'\|([A-Z0-9]{4})\|([^|]*)\|([^|]*)\|',line)
    if m: mf[m.group(1)]=(m.group(2).strip(),m.group(3).strip())
for f in glob.glob(f'{R}/betaflight_unified-targets/configs/default/*.config'):
    b=os.path.basename(f)[:-7]; code,_,t=b.partition('-')
    txt=open(f,errors='ignore').read()
    mcu=re.search(r'^#\s*Betaflight.*?\b(STM32\w+|AT32\w+|GD32\w+)',txt,re.M)
    bn=re.search(r'^board_name\s+(\S+)',txt,re.M)
    rows.append(dict(source='Betaflight unified-targets (legacy)',board=bn.group(1) if bn else t,manufacturer_id=code,
        maker=mf.get(code,('',''))[0],maker_url=mf.get(code,('',''))[1],mcu=(mcu.group(1) if mcu else '')))
# QUICKSILVER
qm=yaml.safe_load(open(f'{R}/BossHobby_Targets/manufacturers.yaml'))
for d,st in [('targets','released'),('staging','staging')]:
    for f in glob.glob(f'{R}/BossHobby_Targets/{d}/*.yaml'):
        y=yaml.safe_load(open(f)) or {}
        code=str(y.get('manufacturer','')); info=qm.get(code,{}) or {}
        rows.append(dict(source=f'QUICKSILVER ({st})',board=y.get('name',os.path.basename(f)[:-5]),manufacturer_id=code,
            maker=info.get('name',''),maker_url=info.get('url',''),mcu=y.get('mcu','')))
# EmuFlight
for d in glob.glob(f'{R}/emuflight_EmuFlight/src/main/target/*/'):
    t=os.path.basename(d.rstrip('/'))
    th=os.path.join(d,'target.h'); txt=open(th,errors='ignore').read() if os.path.exists(th) else ''
    code=re.search(r'TARGET_MANUFACTURER_IDENTIFIER\s+"(\w+)"',txt)
    mk=open(os.path.join(d,'target.mk'),errors='ignore').read() if os.path.exists(os.path.join(d,'target.mk')) else ''
    mcu=re.search(r'(F[1-7]\d*|H7\d*|G4\d*)_TARGETS',mk)
    code=code.group(1) if code else ''
    rows.append(dict(source='EmuFlight',board=t,manufacturer_id=code,maker=mf.get(code,('',''))[0],maker_url=mf.get(code,('',''))[1],mcu=(mcu.group(1) if mcu else '')))
# Paparazzi
pap={'apogee_1.0_chibios':('Apogee v1.0','ENAC (designer); sold by Drotek','STM32F4'),
'chimera_1.0':('Chimera v1.0','ENAC','STM32F7'),'tawaki_1.0':('Tawaki v1.0','ENAC','STM32F7'),'tawaki_1.1':('Tawaki v1.1','ENAC','STM32F7'),'tawaki_2.0':('Tawaki v2.0','ENAC','STM32H7'),
'lia_1.1_chibios':('Lia v1.1','Paparazzi project (Lisa/M derivative)','STM32F1'),
'lisa_m_2.0_chibios':('Lisa/M v2.0','1BitSquared','STM32F1'),'lisa_m_2.1_chibios':('Lisa/M v2.1','1BitSquared','STM32F1'),
'lisa_mx_2.1_chibios':('Lisa/MX v2.1','1BitSquared','STM32F4'),'lisa_mxs_1.0_chibios':('Lisa/MX-S v1.0','1BitSquared','STM32F4'),
'crazyflie_2.1':('Crazyflie 2.1','Bitcraze','STM32F4'),'bebop':('Bebop','Parrot','Parrot P7 (Linux)'),'bebop2':('Bebop 2','Parrot','Parrot P7 (Linux)'),'disco':('Disco','Parrot','Parrot P7 (Linux)'),
'betafpv_aiof7':('BetaFPV AIO F7','BetaFPV','STM32F7'),'cube_orange':('Cube Orange','CubePilot','STM32H7'),'cube_orangeplus':('Cube Orange+','CubePilot','STM32H7'),'cube_orangeplus_lts':('Cube Orange+ LTS','CubePilot','STM32H7'),
'holybro_kakute_f7':('Kakute F7','Holybro','STM32F7'),'matek_f765_wing':('F765-WING','Matek','STM32F7'),'matek_h743_slim':('H743-SLIM','Matek','STM32H7'),'matek_h743_wing':('H743-WING','Matek','STM32H7'),
'pixhawk_6x':('Pixhawk 6X','Holybro','STM32H7'),'px4fmu_2.4_chibios':('Pixhawk 1 (FMUv2)','Pixhawk open standard','STM32F4'),'px4fmu_4.0_chibios':('Pixracer (FMUv4)','Pixhawk open standard','STM32F4'),'px4fmu_5.0_chibios':('Pixhawk 4 (FMUv5)','Holybro','STM32F7'),
'tmotor_aiof7':('T-Motor AIO F7','T-Motor','STM32F7')}
for k,(b,mk,mcu) in pap.items():
    rows.append(dict(source='Paparazzi UAV (current board makefiles)',board=b,manufacturer_id='',maker=mk,maker_url='',mcu=mcu,paparazzi_file=k))
# Paparazzi legacy board headers still in airborne code
for b,mk,mcu in [('Lisa/S','1BitSquared','STM32F1'),('Lisa/L','Paparazzi project','STM32F1'),('KroozSD','Krooz','STM32F4'),('Navstik v1.0','Navstik','STM32F4')]:
    rows.append(dict(source='Paparazzi UAV (legacy board code)',board=b,manufacturer_id='',maker=mk,maker_url='',mcu=mcu))
df=pd.DataFrame(rows); df['board_key']=df.board.map(norm)
df.to_csv('/home/claude/exp/raw_extract.csv',index=False)
print(df.groupby('source').agg(n=('board','size'),makers=('manufacturer_id','nunique')))
