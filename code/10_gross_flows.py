# Gross exchange inflows and outflows (Coin Metrics) after each event set.
# Exchange-held supply nets withdrawals at one venue against deposits at another; gross outflows do not.
# Outcome: log daily flow in coins, residualised on its trailing 28-day mean (ending the day before), a weekend-aware
# day-of-week pattern, BTC and ETH returns (lags 0-3) and absolute returns. Estimate: mean abnormal log flow x 100
# over the window, relative to the same calendar year, with the clustering of 05_confidence_intervals.py.
import statsmodels.api as sm
src=open('code/05_confidence_intervals.py').read(); exec(src[:src.index('rows=[]')])
cm=pd.read_csv(f'{D}/market_coinmetrics_daily.csv',parse_dates=['date']); cm=cm[cm.date<=END]
g={a:cm[cm.asset==a].set_index('date').asfreq('D') for a in ('btc','eth')}
R0={a:np.log(g[a].PriceUSD).diff()*100 for a in g}; idx=AR.index
X=pd.concat([R0[a].shift(l).rename(f'{a}{l}') for a in g for l in range(4)]+[R0[a].abs().rename(f'abs{a}') for a in g],axis=1).reindex(idx)
X=pd.concat([X,pd.get_dummies(idx.dayofweek,prefix='d',drop_first=True).set_index(idx).astype(float)],axis=1)
F={}
for a in g:
    for c in ('FlowOutExNtv','FlowInExNtv'):
        y=np.log(g[a][c].where(g[a][c]>0))*100; d=pd.concat([y.rename('y'),y.shift(1).rolling(28,min_periods=20).mean().rename('m')],axis=1).reindex(idx).join(X).dropna()
        F[f'{a}_{c[4:-5].lower()}']=sm.OLS(d.y,sm.add_constant(d.drop(columns='y'))).fit().resid.reindex(idx)
AR=pd.DataFrame(F); AR=AR.apply(lambda s:s.clip(s.quantile(.005),s.quantile(.995)))
rows=[]
for nm,d,(a,b) in sets:
    if nm in ('Made whole','Bore losses','Bore excl FTX'): continue
    for c in AR:
        r=analyse(d,a,b,c); k=b-a+1; rows.append(dict(set=nm.strip(),win=f'{a}-{b}',outcome=c,n=r['n'],G=r['G'],**{q:r[q]/k for q in ('est','lo','hi','mde')},p=r['p']))
R=pd.DataFrame(rows); R.to_csv('out/gross_flows.csv',index=False)
R['s']=R.apply(lambda r:f"{r.est:+.1f} [{r.lo:+.1f},{r.hi:+.1f}] p={r.p:.2f}",axis=1)
print('mean abnormal log flow x100 over the window'); print(R.pivot(index=['set','win','n'],columns='outcome',values='s').to_string())
