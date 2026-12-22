import pandas as pd, numpy as np, statsmodels.api as sm, warnings
from scipy import stats
warnings.filterwarnings('ignore')
exec(open('code/05_confidence_intervals.py').read().split('rows=[]')[0])
rng=np.random.default_rng(88)
pool_dates=pd.concat([ai.disclosure_date,ctl.disclosure_date])
# 1. randomisation test, pooled set, year-matched
def rand_test(dates,a,b,c,B=10000,series=None):
    F=(window_sums(a,b)[c] if series is None else series[::-1].rolling(b-a+1,min_periods=b-a+1).sum()[::-1].shift(-a))
    dates=pd.DatetimeIndex(pd.to_datetime(dates)).sort_values(); v=F.reindex(dates); ok=v.notna().values; dates=dates[ok]
    excl=set(t+pd.Timedelta(days=k) for t in dates for k in range(-(b-a)-7,(b-a)+8))
    base=F.dropna(); base=base[~base.index.isin(list(excl))]; ym=base.groupby(base.index.year).mean()
    d=v.values[ok]-ym.reindex(dates.year).values; m=d.mean()
    yrs=dates.year.values; null=np.zeros(B)
    for y in np.unique(yrs):
        pv=(base[base.index.year==y]-ym[y]).values; k=(yrs==y).sum(); null+=pv[rng.integers(0,len(pv),(B,k))].sum(1)
    null/=len(d); p=(np.abs(null)>=abs(m)).mean()
    neg_share_placebo=np.mean([(base[base.index.year==y]-ym[y]<0).mean() for y in yrs])
    return dict(n=len(d),est=m,p_rand=p,share_neg=(d<0).mean(),share_neg_placebo=neg_share_placebo)
for c in ('eth_on_exch','btc_on_exch'):
    print('RAND pooled',c,{k:round(v,3) for k,v in rand_test(pool_dates,0,7,c).items()})
# 2. no-controls version for pooled set
D='data/raw'
import os; END=pd.Timestamp(os.environ.get('SAMPLE_END','2026-12-20'))  # last day of the sample
cm=pd.read_csv(f'{D}/market_coinmetrics_daily.csv',parse_dates=['date'])
for a_,c in (('eth','eth_on_exch'),('btc','btc_on_exch')):
    raw=(np.log(cm[cm.asset==a_].set_index('date').SplyExNtv).diff()*1e4).reindex(AR.index)
    raw=raw.clip(raw.quantile(.005),raw.quantile(.995))
    r=rand_test(pool_dates,0,7,c,series=raw); print('NOCTRL pooled',c,round(r['est'],1),'p_rand',r['p_rand'])
# 3. G per row and all 6-outcome tests for first five rows
R=pd.read_csv('out/ci_events.csv'); main=R[R.set.isin(['AI-enabled disclosures','  attacks only','Non-AI incidents','Pooled AI + non-AI','Crypto hacks >=100M'])]
print(main[main.p<0.05][['set','outcome','est','lo','hi','p']].round(3).to_string())
print(R.groupby(['set','win']).G.max().to_string())
print(main[main.outcome.isin(['btc_active_addr','dex_volume'])&(main.set=='Pooled AI + non-AI')][['outcome','est','lo','hi','p']].round(1).to_string())
# 4. FTX leave-one-out naive vs recomputed already: report both
r_all=analyse(bore,1,7,'btc_on_exch'); r_ex=analyse(bore[bore!=pd.Timestamp('2022-11-08')],1,7,'btc_on_exch')
print('bore all',round(r_all['est'],1),'excl FTX recomputed',round(r_ex['est'],1),'naive',round((r_all['est']*10+353)/9,1))
# 5. standard event study: same clusters, no same-year baseline
def standard(dates,a,b,c,path):
    A=pd.read_csv(path,index_col=0,parse_dates=True); s=A[c][::-1].rolling(b-a+1,min_periods=b-a+1).sum()[::-1].shift(-a)
    d=pd.DatetimeIndex(pd.to_datetime(dates)).sort_values(); v=s.reindex(d).dropna(); g=clusters(pd.Series(v.index)); G=len(set(g)); m=v.mean()
    se=np.sqrt(G/(G-1)*(pd.Series(v.values-m).groupby(g).sum()**2).sum())/len(v); t=stats.t.ppf(.975,G-1); return f'{m:+.0f} [{m-t*se:+.0f},{m+t*se:+.0f}]'
import os
for f in ('out/abnormal_daily.csv','out/abnormal_daily_nowins.csv'):
    if os.path.exists(f): print('STANDARD',f,{c:standard(pool_dates,0,7,c,f) for c in ('btc_on_exch','eth_on_exch')})
