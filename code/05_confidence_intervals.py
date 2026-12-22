import sys, pandas as pd, numpy as np
from scipy import stats
rng=np.random.default_rng(17)
D='data/raw'
import os; END=pd.Timestamp(os.environ.get('SAMPLE_END','2026-12-20'))  # last day of the sample
# usage: python code/05_confidence_intervals.py [abnormal_file] [output_file]
# e.g. out/abnormal_daily_nowins.csv out/ci_events_nowins.csv for the unwinsorised check
ARPATH=sys.argv[1] if len(sys.argv)>1 and sys.argv[1].endswith('.csv') else 'out/abnormal_daily.csv'
OUT=sys.argv[2] if len(sys.argv)>2 and sys.argv[1].endswith('.csv') else 'out/ci_events.csv'
AR=pd.read_csv(ARPATH,index_col=0,parse_dates=True)
ai=pd.read_csv('lists/set_i_ai_enabled_disclosures.csv',parse_dates=['disclosure_date'])
ctl=pd.read_csv('lists/set_ii_non_ai_incidents.csv',parse_dates=['disclosure_date'])
h=pd.read_csv(f'{D}/hacks_defillama.csv',parse_dates=['date'])
le=pd.read_csv('lists/extra_exchange_events_not_in_paper.csv',parse_dates=['date']); ev=pd.read_csv('lists/sets_iv_v_incidents_2026.csv',parse_dates=['date']); ev=ev[ev.in_set_v]
cols=['btc_on_exch','eth_on_exch','stable_supply','tvl_lending','btc_active_addr','dex_volume']
hk=h[(h.amount_usd>=1e8)&(h.date>='2019-06-01')].date
whole=le[le.customers_whole=='yes'].date; bore=le[le.customers_whole=='no'].date
FTX=pd.Timestamp('2022-11-08')
sets=[('AI-enabled disclosures',ai.disclosure_date,(0,7)),('  attacks only',ai[~ai.event_type.isin(['report_salience','advisory'])].disclosure_date,(0,7)),
 ('Non-AI incidents',ctl.disclosure_date,(0,7)),('Pooled AI + non-AI',pd.concat([ai.disclosure_date,ctl.disclosure_date]),(0,7)),
 ('Crypto hacks >=100M',hk,(1,7)),('  at exchanges',h[(h.amount_usd>=1e8)&(h.date>='2019-06-01')&(h.target_type=='CEX')].date,(1,7)),('Made whole',whole,(1,7)),('Bore losses',bore,(1,7)),('Bore excl FTX',bore[bore!=FTX],(1,7)),
 ('DeFi 2026',ev[ev.crypto_custody=='defi'].date,(1,3)),('Self-custody',ev[ev.crypto_custody=='self_custody'].date,(1,7))]
def window_sums(a,b):
    k=b-a+1; return AR[::-1].rolling(k,min_periods=k).sum()[::-1].shift(-a)
def clusters(dates,gap=14):
    d=np.sort(dates.values); lab=np.zeros(len(d),int); g=0
    for i in range(1,len(d)):
        if (d[i]-d[i-1])/np.timedelta64(1,'D')>gap: g+=1
        lab[i]=g
    order=np.argsort(np.argsort(dates.values)); return lab[order]
BASELINE=True  # compare with other windows of the same calendar year
def nw_var_mean(x,L):  # Newey-West variance of a mean of overlapping windows
    e=x-x.mean(); T_=len(e); return (e@e+2*sum((1-l/(L+1))*(e[l:]@e[:-l]) for l in range(1,min(L,T_-1)+1)))/T_**2
def analyse(dates,a,b,c,cluster_by='prox'):
    F=window_sums(a,b)[c]; dates=pd.DatetimeIndex(pd.to_datetime(dates)).sort_values()
    v=F.reindex(dates); ok=v.notna().values; dates=dates[ok]; v=v.values[ok]
    excl=set(t+pd.Timedelta(days=k) for t in dates for k in range(-(b-a)-7,(b-a)+8))
    base=F.dropna(); base=base[~base.index.isin(list(excl))]
    ymean=base.groupby(base.index.year).mean()
    dvals=v-ymean.reindex(dates.year).values if BASELINE else v
    n=len(dvals); m=dvals.mean()
    g=clusters(pd.Series(dates)) if cluster_by=='prox' else pd.Series(dates.year).factorize()[0]
    G=len(np.unique(g)); u=pd.Series(dvals-m).groupby(g).sum().values
    vb=sum((np.sum(dates.year==y)/len(dates))**2*nw_var_mean(base[base.index.year==y].values,2*(b-a+1)) for y in set(dates.year)) if BASELINE else 0  # the same-year mean is itself an estimate
    se=np.sqrt(G/(G-1)*np.sum(u**2)/n**2+vb) if G>1 else np.nan
    tc=stats.t.ppf(.975,G-1) if G>1 else np.nan
    p=2*stats.t.sf(abs(m/se),G-1) if G>1 else np.nan
    mde=(tc+stats.norm.ppf(.8))*se if G>1 else np.nan
    return dict(n=n,G=G,est=m,se=se,lo=m-tc*se,hi=m+tc*se,p=p,mde=mde,dvals=dvals,dates=dates)
rows=[]
for nm,d,(a,b) in sets:
    for c in cols:
        r=analyse(d,a,b,c); ry=analyse(d,a,b,c,'year')
        rows.append(dict(set=nm,win=f'{a}-{b}',outcome=c,n=r['n'],G=r['G'],est=r['est'],lo=r['lo'],hi=r['hi'],p=r['p'],mde=r['mde'],lo_year=ry['lo'],hi_year=ry['hi']))
R=pd.DataFrame(rows); R.to_csv(OUT,index=False)
pd.set_option('display.width',250,'display.max_rows',300)
R['s']=R.apply(lambda r:f"{r.est:+.0f} [{r.lo:+.0f},{r.hi:+.0f}] p={r.p:.3f} mde={r.mde:.0f}",axis=1)
for c in cols[:4]:
    print('\n=====',c); print(R[R.outcome==c][['set','win','n','G','s']].to_string(index=False))
main=R[R.set.isin(['AI-enabled disclosures','  attacks only','Non-AI incidents','Pooled AI + non-AI','Crypto hacks >=100M'])]  # first five rows of Table 2
print('\nmain tests',len(main),'p<0.05:',(main.p<0.05).sum())
for nm in ('DeFi 2026','Self-custody','Bore losses'):
    d=dict((s[0],s) for s in sets)[nm]
    c='tvl_lending' if nm=='DeFi 2026' else 'btc_on_exch'
    r=analyse(d[1],*d[2],c); print(nm,c,'dvals',list(zip([x.date() for x in r['dates']],r['dvals'].round(0))))
for c in ('btc_on_exch','eth_on_exch','stable_supply'):
    a_=analyse(whole,1,7,c); b_=analyse(bore,1,7,c); diff=b_['est']-a_['est']; se=np.hypot(a_['se'],b_['se']); df=min(a_['G'],b_['G'])-1
    print('diff',c,round(diff),'se',round(se),'p',round(2*stats.t.sf(abs(diff/se),df),3))
# naive excl FTX (baseline computed with FTX in the set)
r=analyse(bore,1,7,'btc_on_exch'); m=r['dates']!=FTX; print('naive bore excl FTX BTC',round(r['dvals'][m].mean(),1),'FTX',round(r['dvals'][~m][0]))
