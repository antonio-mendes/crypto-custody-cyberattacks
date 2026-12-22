# Reserves of hacked exchanges in constant prices, against exchanges that were not hacked, and the test of whether
# coins move to the peers. Token quantities (DefiLlama) are valued at their price on the day before the hack, so
# price moves drop out. Every hack >= USD 10m of an exchange with tracked reserves in the window is used.
import pandas as pd, numpy as np, os
D='data/raw'; END=pd.Timestamp(os.environ.get('SAMPLE_END','2026-12-20')); rng=np.random.default_rng(5)
T=pd.read_csv(f'{D}/cex_tokens_daily.csv.gz',parse_dates=['date']); T=T[T.date<=END]
# A token that vanishes from an exchange's feed for up to 14 days and then returns is a gap in the data, not a withdrawal:
# carry its last quantity forward. A token that does not return counts as zero.
def fill_gaps(T):
    out=[T]
    for c,g in T.groupby('cex',sort=False):
        q=g.pivot_table(index='date',columns='token',values='quantity',aggfunc='last'); u=g.pivot_table(index='date',columns='token',values='usd',aggfunc='last')
        f=q.ffill(limit=14).where(q.isna()&q.bfill(limit=14).notna()); f=f.stack().dropna().rename('quantity')
        if len(f): out.append(pd.concat([f,(u/q).ffill(limit=14).stack().reindex(f.index).mul(f).rename('usd')],axis=1).reset_index().assign(cex=c))
    return pd.concat(out,ignore_index=True)
T=fill_gaps(T)
h=pd.read_csv(f'{D}/hacks_defillama.csv',parse_dates=['date'])
h=h[(h.target_type=='CEX')&(h.amount_usd>=1e7)&(h.date>='2022-12-15')&(h.date<=END-pd.Timedelta(days=8))]
names=sorted(T.cex.unique(),key=len,reverse=True)
h['cex']=[next((n for n in names if n.lower() in x.lower()),None) for x in h.name]
print('hacks at exchanges:',len(h),' with tracked reserves:',h.cex.notna().sum()); print(h[['date','name','amount_usd','cex']].to_string(index=False))
OWN={'BNB','BGB','GT','OKB','HT','HTX','KCS','CRO','LEO','MX','BMX','CHSB','BORG','WBETH','BBTC','BTCB','NEXO','WOO','BTR','PT'}-{'WBETH','BBTC','BTCB'}
def index(t,lo=-1,hi=16):
    """constant-price reserves by exchange, days lo..hi; basket and prices fixed on day -1; USD"""
    w=T[(T.date>=t+pd.Timedelta(days=lo))&(T.date<=t+pd.Timedelta(days=hi))&~T.token.isin(OWN)]
    b=w[w.date==t-pd.Timedelta(days=1)]; b=b.assign(p=b.usd/b.quantity)[['cex','token','p']]
    m=w.merge(b,on=['cex','token']); m['v']=m.quantity*m.p
    x=m.pivot_table(index='date',columns='cex',values='v',aggfunc='sum').reindex(pd.date_range(t+pd.Timedelta(days=lo),t+pd.Timedelta(days=hi)))
    x.index=(x.index-t).days; return x
def usable(x,days):  # continuously reporting, >= USD 50m, no one-day data break above 60%
    y=x.loc[-1:days]; ok=y.notna().all()&(y.iloc[0]>=5e7)&(y.pct_change().abs().max()<.6); return ok[ok].index
rows=[]; paths={}
for _,r in h[h.cex.notna()].iterrows():
    x=index(r.date); H=[7] if r.date+pd.Timedelta(days=17)>END else [7,14]
    if r.cex not in x or x[r.cex].loc[-1:7].isna().any() or not x[r.cex].get(-1)>0: print('  no data in window:',r['name'],r.date.date()); continue
    if x[r.cex][-1]<5e7: print('  below USD 50m:',r['name'],r.date.date(),round(x[r.cex][-1]/1e6,1)); continue
    hit=set(h[(h.date-r.date).abs()<=pd.Timedelta(days=21)].cex.dropna())
    for k in H:
        peers=[c for c in usable(x,k) if c not in hit]; q=x/x.loc[-1]-1; own=q[r.cex]; pr=q[peers]
        lossd=(own*x[r.cex][-1]); theft=r.amount_usd/x[r.cex][-1]
        gap=lambda s:s.loc[k]
        plc=pr.loc[k]-pr.loc[k].median(); e=own[k]-pr.loc[k].median()
        rows.append(dict(event=r['name'],date=r.date.date(),k=k,base_bn=x[r.cex][-1]/1e9,theft=-100*theft,own=100*own[k],peer_med=100*pr.loc[k].median(),excess=100*e,beyond_theft=100*(e+theft),
            trough=100*(own.loc[0:k]-pr.loc[0:k].median(axis=1)).min(),n_peers=len(peers),rank=1+int((plc<=e).sum()),p=(1+(plc<=e).sum())/(1+len(plc)),p_net=(1+(plc<=e+theft).sum())/(1+len(plc)),
            own_loss_bn=lossd[k]/1e9,peer_change_bn=(pr.loc[k]*x.loc[-1,peers]).sum()/1e9,peer_change_pct=100*(pr.loc[k]*x.loc[-1,peers]).sum()/x.loc[-1,peers].sum()))
    paths[(r.cex,str(r.date.date()))]=100*((x[r.cex]/x[r.cex][-1])-(x[peers].div(x[peers].loc[-1])).median(axis=1))
R=pd.DataFrame(rows); R.to_csv('out/venue_panel.csv',index=False); pd.DataFrame(paths).to_csv('out/venue_paths.csv')
pd.set_option('display.width',260); print(R.round(2).to_string(index=False))
from scipy import stats
for k in (7,14):
    r=R[R.k==k]
    for c,p in (('excess','p'),('beyond_theft','p_net')):
        n=len(r); m=r[c].mean(); se=r[c].std(ddof=1)/np.sqrt(n); tc=stats.t.ppf(.975,n-1)
        print(f"k={k} {c}: n={n} mean {m:+.1f}pp [{m-tc*se:+.1f},{m+tc*se:+.1f}] median {r[c].median():+.1f} | sign test p={stats.binomtest(int((r[c]<0).sum()),n).pvalue:.3f} neg {(r[c]<0).sum()}/{n} | Fisher p={stats.combine_pvalues(r[p])[1]:.4f} | Wilcoxon p={stats.wilcoxon(r[c]).pvalue:.3f}")
    print(f"   peers: mean change {r.peer_change_pct.mean():+.2f}% , sum own loss {r.own_loss_bn.sum():.1f}bn, sum peer change {r.peer_change_bn.sum():+.1f}bn")
# Core panel: coins taken from the exchange's own wallets (lists/hacked_exchange_panel.csv)
L=pd.read_csv('lists/hacked_exchange_panel.csv',parse_dates=['date']); core={(r.cex,str(r.date.date())) for r in L[L.core].itertuples()}
R['cex']=[next(c for c in L.cex.unique() if c in e) for e in R.event]; R['core']=[(c,str(d)) in core for c,d in zip(R.cex,R.date)]; R.to_csv('out/venue_panel.csv',index=False)
print('\nCORE')
for k in (7,14):
    r=R[(R.k==k)&R.core]
    for c in ('excess','beyond_theft'):
        n=len(r); m=r[c].mean(); se=r[c].std(ddof=1)/np.sqrt(n); tc=stats.t.ppf(.975,n-1)
        print(f"k={k} {c}: n={n} mean {m:+.1f}pp [{m-tc*se:+.1f},{m+tc*se:+.1f}] median {r[c].median():+.1f} USD bn beyond {(r.beyond_theft*r.base_bn/100).round(2).tolist()} {r.cex.tolist()}")
p=pd.DataFrame(paths); print(p[[c for c in p if c in core]].round(1).to_string())
