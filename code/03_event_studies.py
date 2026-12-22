import pandas as pd, numpy as np, statsmodels.api as sm, warnings
warnings.filterwarnings('ignore')
rng=np.random.default_rng(2027)
D='data/raw'
import os; END=pd.Timestamp(os.environ.get('SAMPLE_END','2026-12-20'))  # last day of the sample
AR=pd.read_csv('out/abnormal_daily.csv',index_col=0,parse_dates=True)
ai=pd.read_csv('lists/set_i_ai_enabled_disclosures.csv',parse_dates=['disclosure_date'])
ctl=pd.read_csv('lists/set_ii_non_ai_incidents.csv',parse_dates=['disclosure_date'])
h=pd.read_csv(f'{D}/hacks_defillama.csv',parse_dates=['date'])
le=pd.read_csv('lists/extra_exchange_events_not_in_paper.csv',parse_dates=['date']); ev=pd.read_csv('lists/sets_iv_v_incidents_2026.csv',parse_dates=['date'])
cols=['btc_on_exch','eth_on_exch','stable_supply','tvl_lending','btc_active_addr','dex_volume']
def Fw(a,b):
    k=b-a+1; return AR[::-1].rolling(k,min_periods=k).sum()[::-1].shift(-a)
def est(F,c,dates,B=5000):
    d=pd.DatetimeIndex(dates); s=F[c].dropna(); v=s.reindex(d).dropna(); n=len(v)
    yrs=v.index.year.values; byyear={y:s[s.index.year==y].values for y in np.unique(yrs)}
    null=np.zeros(B)
    for y in np.unique(yrs):
        k=(yrs==y).sum(); null+=byyear[y][rng.integers(0,len(byyear[y]),(B,k))].sum(1)
    null/=n; m=v.mean(); dev=null-null.mean()
    p=(np.abs(dev)>=abs(m-null.mean())).mean()
    lo,hi=m-null.mean()-np.quantile(dev,.975), m-null.mean()-np.quantile(dev,.025)
    return dict(n=n,mean=m,adj=m-null.mean(),lo=lo,hi=hi,p=p)
hk=h[(h.amount_usd>=1e8)&(h.date>='2019-06-01')].date
print('hacks>=100M n',len(hk),'CEX among them',(h[(h.amount_usd>=1e8)&(h.date>='2019-06-01')].target_type=='CEX').sum())
whole=le[le.customers_whole=='yes'].date; bore=le[le.customers_whole=='no'].date
sets=[('AI-enabled disclosures',ai.disclosure_date,(0,7)),('  attacks only',ai[~ai.event_type.isin(['report_salience','advisory'])].disclosure_date,(0,7)),
 ('Non-AI incidents',ctl.disclosure_date,(0,7)),('Pooled AI + non-AI',pd.concat([ai.disclosure_date,ctl.disclosure_date]),(0,7)),
 ('Crypto hacks >=100M',hk,(1,7)),('Crypto hacks >=100M d0',hk,(0,7)),
 ('Made whole',whole,(1,7)),('Bore losses',bore,(1,7)),('Bore excl FTX',bore[bore!=pd.Timestamp('2022-11-08')],(1,7)),
 ('Made whole d0',whole,(0,7)),('Bore losses d0',bore,(0,7)),('Made whole 14',whole,(1,14)),('Bore 14',bore,(1,14)),
 ('DeFi 2026',ev[ev.crypto_custody=='defi'].date,(1,3)),('Exchange 2026',ev[ev.crypto_custody=='exchange'].date,(1,7)),('Self-custody',ev[ev.crypto_custody=='self_custody'].date,(1,7)),('Self-custody 13',ev[ev.crypto_custody=='self_custody'].date,(1,3))]
rows=[]
for nm,d,(a,b) in sets:
    F=Fw(a,b)
    for c in cols:
        r=est(F,c,d); r.update(set=nm,outcome=c,win=f'{a}-{b}'); rows.append(r)
R=pd.DataFrame(rows); R.to_csv('out/v5_events.csv',index=False)
pd.set_option('display.width',260,'display.max_rows',300)
R['cell']=R.apply(lambda r:f"{r.adj:+.0f} [{r.lo:+.0f},{r.hi:+.0f}] p={r.p:.2f}",axis=1)
print(R.pivot(index=['set','win'],columns='outcome',values='cell').reindex([ (s,f'{w[0]}-{w[1]}') for s,_,w in sets])[cols].to_string())
print(R.groupby('set').n.max().to_string())
main=R[R.set.isin(['AI-enabled disclosures','  attacks only','Non-AI incidents','Pooled AI + non-AI','Crypto hacks >=100M'])]
print('main tests',len(main),'p<0.10:',(main.p<0.10).sum(),'p<0.05:',(main.p<0.05).sum())
# difference whole vs bore, permutation
F=Fw(1,7)
for c in cols[:2]:
    y=F[c].reindex(le.date).values; ok=~np.isnan(y); w=(le.customers_whole=='no').values[ok]; y=y[ok]; d=y[w].mean()-y[~w].mean()
    perm=np.array([(lambda s:y[s].mean()-y[~s].mean())(rng.permutation(w)) for _ in range(5000)]); print('diff',c,round(d),'p',(np.abs(perm)>=abs(d)).mean(), 'FTX value',round(float(F[c].get(pd.Timestamp('2022-11-08')))))
print(le[le.customers_whole=='no'][['date','event','kind']].to_string())
# surge regime: weekly abnormal change; baseline 2023-2024; surge = 2025-01 onward; late = 2026-06 onward
W=AR.loc['2023-01-02':END,cols].resample('W-SUN').sum()
X=pd.DataFrame({'surge':(W.index>='2025-01-01').astype(float),'late':(W.index>='2026-06-01').astype(float)},index=W.index)
print('weeks',len(W),'surge weeks',int(X.surge.sum()),'late',int(X.late.sum()))
for c in cols:
    r1=sm.OLS(W[c],sm.add_constant(X[['surge']])).fit(cov_type='HAC',cov_kwds={'maxlags':4}); ci=r1.conf_int().loc['surge']
    r2=sm.OLS(W[c],sm.add_constant(X)).fit(cov_type='HAC',cov_kwds={'maxlags':4})
    print(f"{c:16s} surge(2025+) {r1.params['surge']:+.1f} bp/wk [{ci[0]:+.1f},{ci[1]:+.1f}] t={r1.tvalues['surge']:+.2f} | late add {r2.params['late']:+.1f} t={r2.tvalues['late']:+.2f}")
# raw shares
cm=pd.read_csv(f'{D}/market_coinmetrics_daily.csv',parse_dates=['date'])
for a in ('btc','eth'):
    s=cm[cm.asset==a].set_index('date'); x=s.SplyExNtv/s.SplyCur*100
    print(a,{d:round(float(x[d]),1) for d in ['2023-01-01','2025-01-01','2025-07-01','2026-01-01','2026-06-01',END.strftime('%Y-%m-%d')]}, 'ExNtv',{d:round(float(s.SplyExNtv[d])/1e6,2) for d in ['2025-02-20','2026-10-28']})
st=pd.read_csv(f'{D}/stablecoins_total_daily.csv',parse_dates=['date']).set_index('date').total_circulating_usd
print('stable $B',{d:round(float(st[d])/1e9,1) for d in ['2023-01-01','2025-01-01','2026-01-01','2026-06-01',END.strftime('%Y-%m-%d')]})
# Binance/Bybit vs peers
cex=pd.read_csv(f'{D}/cex_reserves_daily.csv',parse_dates=['date']).pivot(index='date',columns='cex',values='reserves_usd')
for nm,t,theft in [('Bybit','2025-02-21',1.46e9),('Binance','2026-10-29',6.36e9)]:
    t=pd.Timestamp(t); w=cex.loc[t-pd.Timedelta(days=1):t+pd.Timedelta(days=16)]; own=w[nm]; oth=w.drop(columns=nm).dropna(axis=1,how='any'); k=oth.shape[1]; oth=oth.sum(axis=1)
    oi=own/own.iloc[0]*100; pi=oth/oth.iloc[0]*100; gap=pi-oi
    print(nm,'peers',k,'base $B',round(own.iloc[0]/1e9,1),'theft share',round(theft/own.iloc[0]*100,1),'| gap by day:',{int((d-t).days):round(float(g),1) for d,g in gap.items() if (d-t).days in (0,1,2,3,5,7,10,13,16)},'max gap',round(float(gap.max()),1),'day',int((gap.idxmax()-t).days),'own',{int((d-t).days):round(float(g),1) for d,g in oi.items() if (d-t).days in (1,2,5,16)},'peers',{int((d-t).days):round(float(g),1) for d,g in pi.items() if (d-t).days in (1,2,5,16)})
    print('  day1 missing?',own.isna().sum(), own.iloc[:5].div(1e9).round(2).to_dict())
