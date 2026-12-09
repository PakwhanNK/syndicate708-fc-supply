import pandas as pd, re, glob, os, hashlib
SRC='/mnt/user-data/uploads/Industry Capstone/data/faa_registrations'
def period(n):
    s=n.lower()
    for pat,fmt in [(r"(\d{4})q(\d)-(\d{4})q(\d)","{0}Q{1}-{2}Q{3}"),(r"(\d{4})q(\d)q(\d)","{0}Q{1}-Q{2}"),(r"(\d{4})q(\d)","{0}Q{1}")]:
        m=re.match(pat,s)
        if m: return fmt.format(*m.groups())
def rtype(sheet):
    s=sheet.lower()
    return 'part107' if ('107' in s) else 'recreational'
std={'country':r'coun', 'state':r'state', 'city':r'city','postal_code':r'postal','count':r'number|count','calendar_year':r'calendar','months':r'month'}
frames=[];log=[]
for f in sorted(glob.glob(SRC+'/*.xlsx')):
    n=os.path.basename(f)
    for sh,d in pd.read_excel(f,sheet_name=None,dtype=str).items():
        cols={}
        for c in d.columns:
            for k,p in std.items():
                if re.search(p,str(c).lower()) and k not in cols.values(): cols[c]=k; break
        d=d.rename(columns=cols)[list(cols.values())]
        d['count']=pd.to_numeric(d['count'],errors='coerce')
        d=d[d['count'].notna()]
        d['period']=period(n); d['registrant_type']=rtype(sh); d['source_file']=n; d['sheet']=sh
        h=hashlib.md5(pd.util.hash_pandas_object(d[['country','state','city','postal_code','count']].fillna(''),index=False).values.tobytes()).hexdigest()
        frames.append(d); log.append(dict(file=n,sheet=sh,type=rtype(sh),rows=len(d),total=int(d['count'].sum()),content_hash=h[:10]))
m=pd.concat(frames,ignore_index=True)
L=pd.DataFrame(log); print(L.to_string())
m.to_pickle('merged.pkl')

# ---- clean-up and outputs (run after the merge above) ----
import numpy as np
m['sheet_label_swapped_fix']=m.source_file=='2020q3registrations.xlsx'
k=m.sheet_label_swapped_fix
m.loc[k,'registrant_type']=m.loc[k,'registrant_type'].map({'recreational':'part107','part107':'recreational'})  # FAA swapped labels
m=m[~((m.source_file=='2021q1registrations.xlsx')&(m.sheet=='349'))]  # copy of the P107 sheet
order=['2015Q4-2018Q3','2018Q4-2019Q1','2019Q1-Q2','2019Q2-Q3','2019Q3-Q4','2020Q1-Q2','2020Q3','2020Q4','2021Q1','2021Q2','2021Q3','2021Q4','2022Q1','2022Q2','2022Q4','2023Q1','2023Q2','2023Q3']
flags={'2018Q4-2019Q1':'duplicate: same totals as 2015Q4-2018Q3 file','2019Q3-Q4':'duplicate: same totals as 2019Q2-Q3 file',
 '2020Q3':'FAA sheet labels swapped; corrected','2021Q1':'recreational sheet is a copy of Part 107; recreational missing',
 '2023Q1':'basis change: totals fall sharply (likely active/non-expired only); not comparable to 2015-2022',
 '2023Q2':'incomplete or different basis (very small totals); exclude','2023Q3':'basis change: likely active registrations; not comparable to 2015-2022'}
m['period']=pd.Categorical(m.period,order,ordered=True)
m['is_us']=m.country.str.strip().eq('United States')
nat=m.groupby(['period','registrant_type'],observed=True).agg(total=('count','sum')).reset_index()
nat['us_total']=m[m.is_us].groupby(['period','registrant_type'],observed=True)['count'].sum().values
nat['quality_flag']=nat.period.astype(str).map(flags).fillna('ok')
nat['use_in_trend']=nat.quality_flag.isin(['ok','FAA sheet labels swapped; corrected'])
nat['unit']=np.where(nat.registrant_type=='part107','drones (each aircraft registered)','recreational flyers (one registration per person)')
st=m[m.is_us].groupby(['period','registrant_type','state'],observed=True)['count'].sum().reset_index()
st['quality_flag']=st.period.astype(str).map(flags).fillna('ok')
nat.to_csv('faa_uas_registrations_national_by_period.csv',index=False)
st.to_csv('faa_uas_registrations_us_state_by_period.csv',index=False)
m.drop(columns='is_us').to_csv('faa_uas_registrations_merged.csv.gz',index=False,compression='gzip')
