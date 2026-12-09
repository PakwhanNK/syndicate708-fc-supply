import json, pandas as pd, sys, os
HERE=os.path.dirname(os.path.abspath(__file__)); BASE=os.path.dirname(HERE)
sys.path.insert(0,HERE); from vendor_map import M
os.chdir(BASE)
d=json.load(open('px4_flightreview_raw_2026-11-17.json'))
cnt=d['cnt']; 
# substring corrections (all-time)
fix=dict(cnt)
fix['PX4_FMU_V5']=cnt['PX4_FMU_V5']-cnt['PX4_FMU_V5X']
fix['PX4_FMU_V6X']=cnt['PX4_FMU_V6X']-cnt['PX4_FMU_V6XRT']
fix['MICOAIR_H743']=cnt['MICOAIR_H743']-cnt['MICOAIR_H743_V2']
fix['CUBEPILOT_CUBEORANGE']=cnt['CUBEPILOT_CUBEORANGE']-cnt['CUBEPILOT_CUBEORANGEPLUS']
fix['PX4_FMU_V4']=cnt['PX4_FMU_V4']-cnt['PX4_FMU_V4PRO']
fix.pop('cuav_nora',None)
total=d['total']; sitl=fix.pop('PX4_SITL')
real_total=total-sitl
a=pd.DataFrame(d['agg'],columns=['hw','logs','logs_ge60s','hours','configs','fw_vtol_logs'])
a=a[~a.hw.isin(['PX4_SITL','sitl','(blank)','Unknown'])]
a.loc[a.hw=='cuav_nora','hw']='CUAV_NORA'; a.loc[a.hw=='cuav_x7pro','hw']='CUAV_X7PRO'
a=a.groupby('hw',as_index=False).sum()
n=a.logs.sum()
a['recent_share']=a.logs/n
a['alltime_logs']=a.hw.map(fix)
for col,i in [('fc_maker',0),('hq',1),('c_level',2),('note',3)]:
    a[col]=a.hw.map(lambda h:M.get(h,('(unmapped)','?','Unknown',''))[i])
a['alltime_share']=a.alltime_logs/real_total
a=a.sort_values('logs',ascending=False)
a.to_csv('px4_flightreview_board_counts_2026-11-17.csv',index=False)
print('recent n (non-SITL):',n,' all-time non-SITL:',real_total,' covered by queried names:',sum(v for v in fix.values()), round(sum(fix.values())/real_total,3))
print(a.head(25)[['hw','fc_maker','c_level','logs','recent_share','alltime_logs','alltime_share','fw_vtol_logs']].to_string(index=False))
# vendor level
def vend(m):
    if m.startswith('Holybro (Pixhawk') or m.startswith('Holybro (Pixhawk 4)'): return 'Pixhawk open standard (mostly Holybro)'
    return m.split(' (')[0]
a['vendor']=a.fc_maker.map(vend)
v=a.groupby('vendor').agg(recent_logs=('logs','sum'),alltime_logs=('alltime_logs','sum'),boards=('hw','count')).sort_values('recent_logs',ascending=False)
v['recent_share']=v.recent_logs/n; v['alltime_share']=v.alltime_logs/real_total
v.to_csv('px4_flightreview_vendor_shares_2026-11-17.csv')
print(v.head(20).round(3).to_string())
cl=a.groupby('c_level').logs.sum()/n; print(cl.round(3))
hq=a.groupby('hq').logs.sum().sort_values(ascending=False)/n; print(hq.round(3).head(10))
