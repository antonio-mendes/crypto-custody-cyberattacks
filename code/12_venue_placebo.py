# Own-history placebo for 11_venue_panel.py. For each hacked exchange: constant-price change in reserves from day -1
# to day k minus the peer median, for every start day at least 21 days from any hack in the panel, and the same for
# peers' combined reserves. Also the path of the excess beyond the theft, and per-event detail on tokens and theft timing.
import pandas as pd, numpy as np, io, contextlib
src=open('code/11_venue_panel.py').read()
with contextlib.redirect_stdout(io.StringIO()): exec(src)
T1=T[~T.token.isin(OWN)&(T.date>='2022-12-15')]
q=T1.set_index(['cex','token','date']).sort_index()
base=T1.assign(p=T1.usd/T1.quantity)[['cex','token','date','usd','p']]
def growth(k):  # change over [t-1, t+k] at prices of t-1, indexed by t; missing token at the end counts as zero only if the venue still reports
    e=T1[['cex','token','date','quantity']].copy(); e['date']-=pd.Timedelta(days=k+1)
    m=base.merge(e,on=['cex','token','date'],how='left'); m['v1']=m.p*m.quantity.fillna(0)
    a=m.groupby(['date','cex'])[['usd','v1']].sum(); rep=e.groupby(['date','cex']).size().rename('n'); a=a.join(rep,how='inner')
    a=a[a.usd>=5e7]; a.index=a.index.set_levels(a.index.levels[0]+pd.Timedelta(days=1),level=0); return a
evd=pd.DatetimeIndex(sorted(set(pd.to_datetime(R.date))))
rows=[]
for k in (3,7,14):
    a=growth(k); g=(a.v1/a.usd-1).unstack(); u=a.usd.unstack(); v=a.v1.unstack()
    for _,r in h[h.cex.notna()].iterrows():
        t=r.date
        if t not in g.index or r.cex not in g or pd.isna(g.loc[t,r.cex]): continue
        hit=set(h[(h.date-t).abs()<=pd.Timedelta(days=21)].cex.dropna())
        peers=[c for c in g.columns if c not in hit and abs(g.loc[t,c])<.6]
        ex=g[r.cex]-g[peers].median(axis=1); w=ex[(ex.index>=t-pd.Timedelta(days=400))&(ex.index<=t+pd.Timedelta(days=400))].dropna()
        own_ev=h[h.cex==r.cex].date; near=np.min([np.abs((w.index-d).days) for d in own_ev],axis=0); pl=w[near>21]
        th=r.amount_usd/u.loc[t,r.cex]; e=ex[t]
        # combined reserves of the peers, change in USD bn at fixed prices, against its own history
        pc=[c for c in peers if u[c].notna().loc[t-pd.Timedelta(days=180):t].mean()>.95]
        cl=g[pc].where(g[pc].abs()<.6); tot=(cl*u[pc]).sum(axis=1)/u[pc].where(cl.notna()).sum(axis=1)*100; tp=tot.loc[t-pd.Timedelta(days=200):t-pd.Timedelta(days=22)].dropna()
        rows.append(dict(event=r['name'],date=t.date(),k=k,theft=-100*th,excess=100*e,beyond=100*(e+th),n_pl=len(pl),sd_pl=100*pl.std(),p_low=(pl<=e).mean(),p_low_net=(pl<=e+th).mean(),peers_pct=tot[t],peers_bn=tot[t]/100*u.loc[t,pc].sum()/1e9,peers_p_high=(tp>=tot[t]).mean()))
Q=pd.DataFrame(rows); Q.to_csv('out/venue_placebo.csv',index=False); print(Q.round(2).to_string(index=False))
