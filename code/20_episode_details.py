# Figures quoted in Section 6 text: lending TVL around the four DeFi exploits, the Binance trough, and gaps in token feeds.
import pandas as pd, io, contextlib
D='data/raw'; day=lambda d,n:pd.Timestamp(d)+pd.Timedelta(days=n)
c=pd.read_csv(f'{D}/defi_tvl_by_category_daily.csv',parse_dates=['date']); l=c[c.category=='Lending'].set_index('date').tvl_usd/1e9
t=pd.read_csv(f'{D}/defi_tvl_top_protocols_daily.csv',parse_dates=['date']); a=t[t.protocol.str.contains('Aave')&(t.category=='Lending')].groupby('date').tvl_usd.sum()/1e9
m=pd.read_csv(f'{D}/market_coinmetrics_daily.csv',parse_dates=['date']); e=m[m.asset=='eth'].set_index('date').PriceUSD
print('00:00 UTC on the day of the exploit to 00:00 UTC three days later (ETH: closes of the previous days)')
for nm,d in (('Step Finance','2026-01-31'),('Drift','2026-04-01'),('Kelp DAO','2026-04-18'),('Liquid Network','2026-09-06')):
    x,y,z=[(s[day(d,k)],s[day(d,k+3)]) for s,k in ((l,0),(a,0),(e,-1))]; print(f'{nm:15s} lending {x[1]-x[0]:+.1f}bn {100*(x[1]/x[0]-1):+.1f}% | Aave {y[1]-y[0]:+.1f}bn | ETH {100*(z[1]/z[0]-1):+.1f}%')
s=open('code/18_reserve_identity.py').read()
with contextlib.redirect_stdout(io.StringIO()): exec(s[:s.index("print('(1)")])
P=pd.read_csv('out/venue_paths.csv',index_col=0,header=[0,1])
for c_,d in (('Binance','2026-10-29'),('Bybit','2025-02-21')):
    r=R[(R.cex==c_)&(R.k==7)].iloc[0]; b=P[c_].iloc[:,0].dropna()-r.theft; b.index=b.index.astype(int); print(c_,'beyond the theft, points',b.loc[0:8].round(1).to_dict(),'| bn',(b*r.base_bn/100).loc[0:8].round(1).to_dict())
x=tok(pd.Timestamp('2026-10-29'),'Binance',OWN); dd=x.diff(); print('Binance largest daily token moves, bn'); [print(k,dd.loc[k].sum().round(1),dd.loc[k][dd.loc[k].abs()>.3].round(2).to_dict()) for k in (4,5,6)]
print('unadjusted, net of theft, bn',{k:round(x.loc[k].sum()-x.loc[-1].sum()+R[(R.cex=='Binance')&(R.k==7)].theft.iloc[0]*-R[(R.cex=='Binance')&(R.k==7)].base_bn.iloc[0]/100,1) for k in (4,5,6,7)})
Q=pd.read_csv(f'{D}/cex_tokens_daily.csv.gz',parse_dates=['date']); p=Q[Q.cex=='Phemex']; b,f=p[p.date=='2025-01-22'],p[p.date=='2025-01-24']; g=b[~b.token.isin(f.token)]
print('Phemex tokens reported 22 and 24 Jan 2025',len(b),len(f),'| dropped from the feed USD m',round(g.usd.sum()/1e6,1),'share',round(100*g.usd.sum()/b.usd.sum(),1))
