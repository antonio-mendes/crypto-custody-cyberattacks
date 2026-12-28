# Event studies of script 05 estimated separately for events in 2019-2022 and 2023-2026.
# Same windows, same-year comparison, clusters and intervals as Table 2; only the dates are split.
# usage: python code/21_subperiods.py   (run after 01; writes out/ci_subperiods.csv)
import io,contextlib,sys
sys.argv=sys.argv[:1]
import pandas as pd, numpy as np
from scipy import stats
src=open('code/05_confidence_intervals.py').read().split('\nrows=[]')[0]   # data, event sets and analyse(), without its output
exec(src)
S={n.strip():(d,w) for n,d,w in sets}; out=[]
P=(('2019-2022',2019,2022),('2023-2026',2023,2026))
for nm in ('Pooled AI + non-AI','Crypto hacks >=100M','at exchanges'):
    d,(a,b)=S[nm]; d=pd.to_datetime(d)
    for c in cols[:4]:
        r=[]
        for lab,y0,y1 in P:
            x=analyse(d[(d.dt.year>=y0)&(d.dt.year<=y1)],a,b,c); r.append(x)
            out.append(dict(set=nm,outcome=c,period=lab,n=x['n'],G=x['G'],est=x['est'],lo=x['lo'],hi=x['hi'],p=x['p']))
        diff=r[1]['est']-r[0]['est']; se=np.hypot(r[0]['se'],r[1]['se']); df=min(r[0]['G'],r[1]['G'])-1
        out.append(dict(set=nm,outcome=c,period='difference',est=diff,lo=diff-stats.t.ppf(.975,df)*se,hi=diff+stats.t.ppf(.975,df)*se,p=2*stats.t.sf(abs(diff/se),df)))
R=pd.DataFrame(out); R.to_csv('out/ci_subperiods.csv',index=False); print(R.round(3).to_string(index=False))
