import re,pandas as pd
norm=lambda s: re.sub(r'[^A-Z0-9]','',str(s).upper())
x=pd.read_pickle('x.pkl')
G='/mnt/user-data/uploads/Industry Capstone/data/'
b=pd.read_csv(G+'global_census/global_fc_boards_hq.csv',low_memory=False)
keys=set(b.board_key.dropna().map(norm))
def base(s):
    s=str(s).upper()
    s=re.sub(r'[_ -]?(ELRS|FRSKY|FLYSKY|DSM|SPEKTRUM|US|INTL|OSD)\b','',s)
    s=re.sub(r'[_ -]?(ELRS|FRSKY|FLYSKY|DSM|US|INTL)$','',s)
    return norm(s)
dev=re.compile(r'^(STM32\w+|NUCLEO\w+|CUSTOM)$')
y=x[~x.board_in_census].copy()
y['base_key']=y.board.map(base)
y['status']='new board'
y.loc[y.base_key.isin(keys),'status']='radio/region variant of census board'
y.loc[y.board.str.upper().str.match(dev)|(y.manufacturer_id=='CUST'),'status']='dev board / homebrew (exclude)'
y.loc[y.source.str.startswith('Paparazzi')&y.maker.isin(['BetaFPV','CubePilot','Holybro','Matek','T-Motor','Pixhawk open standard']),'status']='Paparazzi port of known board'
# fuzzy: base key is prefix/contained in a census key
k=sorted(keys)
def near(bk):
    if len(bk)<5: return ''
    h=[kk for kk in k if bk in kk or (len(kk)>=6 and kk in bk)]
    return '; '.join(h[:4])
y['near_census_keys']=y.base_key.map(near)
print(y.status.value_counts())
print(y[y.status=='new board'][['source','board','manufacturer_id','maker','near_census_keys']].to_string())
y.to_pickle('y.pkl')
