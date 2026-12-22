# Sensitivity of the hacked-exchange results (Table 7) and of the news-defined events (Table 2b).
# Snapshots are stamped 00:00 UTC, so the day-0 snapshot precedes a hack later that day, and day k is k minus a fraction days after it.
import pandas as pd, numpy as np, io, contextlib
src=open('code/11_venue_panel.py').read()
with contextlib.redirect_stdout(io.StringIO()): exec(src)
# lowest and highest reported theft, USD m (press and DefiLlama; sources in lists/hacked_exchange_panel.csv)
THEFT={'HTX':(13.6,30),'BingX':(43,52),'Phemex':(69,85),'Bybit':(1400,1500),'Bitget':(352,387.5),'Binance':(6300,6360)}
rows=[]
for r in L[L.core].itertuples():
    t=r.date; hit=set(h[(h.date-t).abs()<=pd.Timedelta(days=21)].cex.dropna()); main=h[(h.cex==r.cex)&(h.date==t)].amount_usd.iloc[0]
    for base in ((-1,-2) if r.cex=='BingX' else (-1,-2,0)):  # BingX was hacked at 20:00 UTC on the day before its DefiLlama date
        bt=t+pd.Timedelta(days=base); w=T[(T.date>=bt)&(T.date<=t+pd.Timedelta(days=14))&~T.token.isin(OWN)]
        b=w[w.date==bt]; b=b.assign(p=b.usd/b.quantity)[['cex','token','p','usd']]; m=w[['date','cex','token','quantity']].merge(b,on=['cex','token']); m['v']=m.quantity*m.p
        x=m.pivot_table(index='date',columns='cex',values='v',aggfunc='sum').reindex(pd.date_range(bt,t+pd.Timedelta(days=14))); full=b[b.cex==r.cex].usd.sum()
        for k in (7,8,14):
            y=x.loc[:t+pd.Timedelta(days=k)]; ok=y.notna().all()&(y.iloc[0]>=5e7)&(y.pct_change().abs().max()<.6); peers=[c for c in ok[ok].index if c not in hit]
            q=y.iloc[-1]/y.iloc[0]-1; pc=q[peers]; wt=y.iloc[0][peers]
            for nm,v in (('median',pc.median()),('mean',pc.mean()),('weighted',(pc*wt).sum()/wt.sum()),('none',0)):
                e=(q[r.cex]-v)*y.iloc[0][r.cex]
                for tn,th in (('main',main),('low',THEFT[r.cex][0]*1e6),('high',THEFT[r.cex][1]*1e6)):
                    rows.append(dict(cex=r.cex,base=base,k=k,peers=nm,theft=tn,beyond_pp=100*(e+th)/full,beyond_bn=(e+th)/1e9))
Z=pd.DataFrame(rows); Z.to_csv('out/sensitivity_venues.csv',index=False)
pd.set_option('display.width',220)
g=lambda d:d.groupby('cex',sort=False).beyond_pp
for k in (7,8,14):
    f=Z[Z.k==k]
    print(f'\nk={k} beyond the theft, pp'); print(pd.DataFrame({'main':g(f[(f.base==-1)&(f.peers=='median')&(f.theft=='main')]).first(),**{f'base{b}':g(f[(f.base==b)&(f.peers=='median')&(f.theft=='main')]).first() for b in (-2,0)},**{p:g(f[(f.base==-1)&(f.peers==p)&(f.theft=='main')]).first() for p in ('mean','weighted','none')},'theft_low':g(f[(f.base==-1)&(f.peers=='median')&(f.theft=='low')]).first(),'theft_high':g(f[(f.base==-1)&(f.peers=='median')&(f.theft=='high')]).first(),'min':g(f).min(),'max':g(f).max(),'bn_min':f.groupby('cex').beyond_bn.min(),'bn_max':f.groupby('cex').beyond_bn.max()}).round(1).to_string())
# reopening: change from the last snapshot before reopening to the next ones, relative to peers
print('\nreopening'); pp=pd.DataFrame(paths)
# HTX: TRX reopened on the evening of 24 Nov (between snapshots 2 and 3), USDT early on 25 Nov (after snapshot 3)
for c,d,a in (('HTX','2023-11-22',3),('Bitget','2026-09-24',4),('Binance','2026-10-29',3)):
    y=pp[(c,d)]; print(c,'suspended snapshots',y.loc[1:a].round(2).tolist(),'| next 4',y.loc[a+1:a+4].round(2).tolist(),'| step at reopening',round(y[a+1]-y[a],2))
