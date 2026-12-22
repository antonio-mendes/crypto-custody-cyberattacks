import pandas as pd, numpy as np, statsmodels.api as sm, sys, warnings
warnings.filterwarnings('ignore')
D='data/raw'; rng=np.random.default_rng(7)
import os; END=pd.Timestamp(os.environ.get('SAMPLE_END','2026-12-20'))  # last day of the sample
cm=pd.read_csv(f'{D}/market_coinmetrics_daily.csv',parse_dates=['date'])
b=cm[cm.asset=='btc'].set_index('date'); e=cm[cm.asset=='eth'].set_index('date')
st=pd.read_csv(f'{D}/stablecoins_total_daily.csv',parse_dates=['date']).set_index('date').total_circulating_usd
cat=pd.read_csv(f'{D}/defi_tvl_by_category_daily.csv',parse_dates=['date']).pivot(index='date',columns='category',values='tvl_usd')
cex=pd.read_csv(f'{D}/cex_reserves_daily.csv',parse_dates=['date']).pivot(index='date',columns='cex',values='reserves_usd')
bal=[c for c in cex if cex[c].first_valid_index()<=pd.Timestamp('2022-12-31')]
cexb=cex[bal].loc['2023-01-01':].interpolate(limit=3).sum(axis=1,min_count=len(bal))
fr=pd.read_csv(f'{D}/macro_fred_daily.csv',parse_dates=['date']).pivot(index='date',columns='series',values='value')
fg=pd.read_csv(f'{D}/crypto_fear_greed_daily.csv',parse_dates=['date']).set_index('date').fear_greed
dex=pd.read_csv(f'{D}/dex_volume_daily.csv',parse_dates=['date']).set_index('date').dex_volume_usd
# DefiLlama stocks are stamped 00:00 UTC, so the value dated t is the end of day t-1. Coin Metrics days are dated by the day
# that ends. Moving DefiLlama stocks back one day aligns both (checked: undated, TVL follows the previous day's prices).
st,cat,cexb=[s.set_axis(s.index-pd.Timedelta(days=1)) for s in (st,cat,cexb)]
idx=pd.date_range('2019-01-01',END)
dl=lambda s: (np.log(s.reindex(idx).where(lambda x:x>0)).diff()*1e4)  # bps
Y=pd.DataFrame({
 'btc_on_exch':dl(b.SplyExNtv),'eth_on_exch':dl(e.SplyExNtv),
 'stable_supply':dl(st),
 'stable_share':dl(st.reindex(idx)/(st.reindex(idx)+b.CapMrktCurUSD.reindex(idx)+e.CapMrktCurUSD.reindex(idx))),
 'tvl_lending':dl(cat['Lending']),'tvl_yield':dl(cat['Yield']+cat['Yield Aggregator']),'tvl_liq_staking':dl(cat['Liquid Staking']),
 'cex_reserves_bal':dl(cexb),'btc_active_addr':dl(b.AdrActCnt),'dex_volume':dl(dex)},index=idx)
# winsorize 0.5%
import sys
NOWINS='--no-winsor' in sys.argv  # unwinsorised robustness check
if not NOWINS: Y=Y.apply(lambda s:s.clip(s.quantile(.005),s.quantile(.995)))
rb=dl(b.PriceUSD); re=dl(e.PriceUSD); vix=fr.VIXCLS.reindex(idx).ffill().diff(); tb=fr.DTB3.reindex(idx).ffill().diff(); dfg=fg.reindex(idx).ffill().diff()
X=pd.DataFrame({'rb':rb,'re':re,'vix':vix,'tb':tb,'fg':dfg})
for l in (1,2,3): X[f'rb{l}']=rb.shift(l); X[f're{l}']=re.shift(l)
X=pd.concat([X,pd.get_dummies(idx.dayofweek,prefix='d',drop_first=True).set_index(idx).astype(float)],axis=1)
AR={}
for c in Y:
    d=pd.concat([Y[c],X],axis=1).dropna()
    m=sm.OLS(d[c],sm.add_constant(d.drop(columns=c))).fit()
    AR[c]=m.resid.reindex(idx); print(f'{c:18s} n={len(d)} R2={m.rsquared:.3f} sd_resid={m.resid.std():.1f}bps start={d.index[0].date()}')
AR=pd.DataFrame(AR); AR.to_csv('out/abnormal_daily_nowins.csv' if NOWINS else 'out/abnormal_daily.csv')
ai=pd.read_csv('lists/set_i_ai_enabled_disclosures.csv',parse_dates=['disclosure_date'])
ctl=pd.read_csv('lists/set_ii_non_ai_incidents.csv',parse_dates=['disclosure_date'])
h=pd.read_csv(f'{D}/hacks_defillama.csv',parse_dates=['date'])
sets={'AI_all':ai.disclosure_date,'AI_attacks':ai[~ai.event_type.isin(['report_salience','advisory'])].disclosure_date,
      'AI_agentic':ai[ai.event_type.isin(['ai_operated_intrusion','ai_malware'])].disclosure_date,
      'nonAI_cyber':ctl.disclosure_date,'crypto_hack_100m':h[(h.amount_usd>=1e8)&(h.date>='2019-06-01')].date}
FWD={k:AR[::-1].rolling(k+1,min_periods=int(0.8*(k+1))+1).sum()[::-1] for k in (3,7,14)}
def car(col,dates,k,pre=0):
    v=FWD[k][col].reindex(pd.DatetimeIndex(dates)).values
    return v[~np.isnan(v)]
rows=[]
for name,dates in sets.items():
    dates=pd.to_datetime(dates); dates=dates[(dates>='2019-06-01')&(dates<=END)]
    for col in AR:
        valid=AR[col].dropna().index
        for k in (3,7,14):
            c=car(col,dates,k)
            if len(c)<4: continue
            lo=max(valid[0],dates.min()-pd.Timedelta(days=30)); pool=valid[(valid>=lo)&(valid<=valid[-1]-pd.Timedelta(days=k))]
            pv=FWD[k][col].reindex(pool).dropna().values; pl=pv[rng.integers(0,len(pv),(5000,len(c)))].mean(axis=1)
            p=(np.abs(pl-pl.mean())>=abs(c.mean()-pl.mean())).mean()
            rows.append(dict(set=name,outcome=col,k=k,n=len(c),mean_car_bps=c.mean(),median=np.median(c),share_neg=(c<0).mean(),t=c.mean()/(c.std(ddof=1)/np.sqrt(len(c))),p_placebo=p))
R=pd.DataFrame(rows); R.to_csv('out/event_study.csv',index=False)
pd.set_option('display.width',250); pd.set_option('display.max_rows',500)
for k in (7,14):
    print(f'\n=== CAR[0,+{k}] mean bps (placebo p) ===')
    r=R[R.k==k].assign(cell=lambda d:d.mean_car_bps.round(0).astype(int).astype(str)+' ('+d.p_placebo.round(2).astype(str)+')')
    print(r.pivot(index='outcome',columns='set',values='cell').reindex(AR.columns).to_string())
print(R[R.k==7].groupby('set').n.max())
print('share p<0.10:',(R.p_placebo<0.10).mean().round(3),' of',len(R))
# per-event detail for AI set
det=pd.DataFrame({c:[AR[c].reindex(pd.date_range(t,t+pd.Timedelta(days=7))).sum() for t in ai.disclosure_date] for c in ['btc_on_exch','eth_on_exch','stable_supply','tvl_lending']},index=ai.disclosure_date.dt.date).round(0)
det['event']=ai.event.str[:45].values; print(det.to_string())
