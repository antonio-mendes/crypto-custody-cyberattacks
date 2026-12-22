# Checks on "beyond the theft" (Table 7).
# Reserves change by - theft - net withdrawals + coins the exchange brings in from outside its tracked wallets.
# (1) path in USD bn by coin group; (2) refill of the stolen coins, which bounds the net withdrawals from above;
# (3) exchange tokens dropped only at their issuer; (4) p values with one peer rule and pre-hack days only.
import pandas as pd, numpy as np, io, contextlib
src=open('code/11_venue_panel.py').read()
with contextlib.redirect_stdout(io.StringIO()): exec(src)
pd.set_option('display.width',250); pd.set_option('display.max_columns',40)
ETHF={'ETH','WETH','STETH','WSTETH','METH','CMETH','WBETH','WEETH','RETH','BETH','EETH'}; ST={'USDT','USDC','USDE','DAI','FDUSD','USD1','TUSD','USDS','PYUSD','BUSD'}
grp=lambda t:'ETH' if t.upper() in ETHF else 'stable' if t.upper() in ST else 'BTC' if t.upper() in {'BTC','WBTC','BTCB'} else 'other'
C7=L[L.core]
def tok(t,cex,own,lo=-1,hi=14):
    w=T[(T.cex==cex)&(T.date>=t+pd.Timedelta(days=lo))&(T.date<=t+pd.Timedelta(days=hi))&~T.token.isin(own)]
    b=w[w.date==t-pd.Timedelta(days=1)]; p=(b.usd/b.quantity).set_axis(b.token); w=w[w.token.isin(p.index)]
    return w.assign(v=w.quantity*w.token.map(p)/1e9,d=(w.date-t).dt.days).pivot_table(index='d',columns='token',values='v',aggfunc='sum').fillna(0)
print('(1) change since day -1, USD bn at fixed prices')
for r in C7.itertuples():
    x=tok(r.date,r.cex,OWN); d=x-x.loc[-1]; g=d.T.groupby(grp).sum().T; g['total']=g.sum(axis=1); print('\n',r.cex,r.date.date(),'base',round(x.loc[-1].sum(),2)); print(g.loc[[k for k in (0,1,2,3,4,5,6,7,8,10,14) if k in g.index]].round(3).to_string())
    print('   largest token moves by day 1:',d.loc[1].sort_values().head(6).round(3).to_dict())
print('\n(3) exchange tokens dropped only at the issuer')
ISS={'Binance':{'BNB'},'Bitget':{'BGB'},'OKX':{'OKB'},'Gate':{'GT'},'HTX':{'HT','HTX'},'Kucoin':{'KCS'},'KuCoin':{'KCS'},'Crypto.com':{'CRO'},'Bitfinex':{'LEO'},'MEXC':{'MX'},'Bitmart':{'BMX'},'BitMart':{'BMX'},'Swissborg':{'CHSB','BORG'},'SwissBorg':{'CHSB','BORG'},'WOO X':{'WOO'}}
print(sorted(T.cex.unique())); T0=T.copy()
def own_only(T): 
    m=np.zeros(len(T),bool)
    for c,s in ISS.items(): m|=((T.cex==c)&T.token.isin(s)).values
    return T[~m]
TT=own_only(T0); sv=OWN
def paths_for(TX,own):
    global T,OWN; T,OWN=TX,own; o={}
    for r in C7.itertuples():
        x=index(r.date); hit=set(h[(h.date-r.date).abs()<=pd.Timedelta(days=21)].cex.dropna()); th=h[(h.cex==r.cex)&(h.date==r.date)].amount_usd.iloc[0]
        q=x/x.loc[-1]-1; o[r.cex]={(k,'pp' ):100*(q[r.cex][k]-q[[c for c in usable(x,k) if c not in hit]].loc[k].median()+th/x[r.cex][-1]) for k in (2,3,4,7,14)}|{('base','bn'):x[r.cex][-1]/1e9}
    return pd.DataFrame(o).T
print('all dropped'); print(paths_for(T0,sv).round(1).to_string()); print('issuer only'); print(paths_for(TT,set()).round(1).to_string()); T,OWN=T0,sv
print('\n(4) one peer rule, pre-hack days')
T1=T[~T.token.isin(OWN)]; piv={}
base=T1.assign(p=T1.usd/T1.quantity)[['cex','token','date','usd','p']]
lev=T1.groupby(['date','cex']).usd.sum().unstack().asfreq('D')
def growth(k):
    e=T1[['cex','token','date','quantity']].copy(); e['date']-=pd.Timedelta(days=k+1)
    m=base.merge(e,on=['cex','token','date'],how='left'); m['v1']=m.p*m.quantity.fillna(0); a=m.groupby(['date','cex'])[['usd','v1']].sum(); a=a.join(e.groupby(['date','cex']).size().rename('n'),how='inner'); a=a[a.usd>=5e7]
    g=(a.v1/a.usd-1).unstack().asfreq('D'); g.index+=pd.Timedelta(days=1); return g
g1=growth(0); g1.index-=pd.Timedelta(days=0)   # one-day change ending on day t
rows=[]
for k in (7,14):
    g=growth(k); jump=(g1.abs()>=.6).astype(float)[::-1].rolling(k+1,min_periods=1).max()[::-1].reindex(g.index)>0
    gap=lev.isna().astype(float)[::-1].rolling(k+2,min_periods=1).max()[::-1].shift(1).reindex(g.index)>0
    bad=pd.DataFrame(False,index=g.index,columns=g.columns)
    for r in h[h.cex.notna()].itertuples():
        if r.cex in bad: bad.loc[(bad.index>=r.date-pd.Timedelta(days=21))&(bad.index<=r.date+pd.Timedelta(days=21)),r.cex]=True
    gg=g.where(~jump&~gap&~bad)
    for r in L.itertuples():
        th=h[(h.cex==r.cex)&(h.date==r.date)].amount_usd.iloc[0]/lev.loc[r.date-pd.Timedelta(days=1),r.cex]
        med=gg.drop(columns=r.cex).median(axis=1); ex=g[r.cex]-med; w=ex.where(~bad[r.cex]&~jump[r.cex]).dropna()
        pre=w[(w.index>=r.date-pd.Timedelta(days=400))&(w.index<=r.date-pd.Timedelta(days=22+k))]; sym=w[(w.index>=r.date-pd.Timedelta(days=400))&(w.index<=r.date+pd.Timedelta(days=400))]; b=ex[r.date]+th
        rows.append(dict(cex=r.cex,date=r.date.date(),core=r.core,k=k,beyond=100*b,n_pre=len(pre),p_pre=(pre<=b).mean(),n_sym=len(sym),p_sym=(sym<=b).mean(),excess=100*ex[r.date],p_excess=(sym<=ex[r.date]).mean()))
Z=pd.DataFrame(rows); Z.to_csv('out/venue_placebo_pre.csv',index=False); print(Z.round(3).to_string(index=False))
print('\n(5) do the tracked wallets move? share of reserves whose quantity equals the previous day')
def same(c):
    a=T0[T0.cex==c].pivot_table(index='date',columns='token',values='quantity').asfreq('D'); u=T0[T0.cex==c].pivot_table(index='date',columns='token',values='usd').asfreq('D').shift(1); d=a.diff().abs()/a.shift(1); return u.where(d<1e-4).sum(axis=1)/u.sum(axis=1)
SM=pd.DataFrame({c:same(c) for c in T0.cex.unique()})
fz=pd.DataFrame({r.cex+' '+str(r.date.date()):dict(year_before=SM[r.cex].loc[r.date-pd.Timedelta(days=365):r.date-pd.Timedelta(days=1)].mean(),**{f'd{k}':SM[r.cex].get(r.date+pd.Timedelta(days=k)) for k in range(0,11)}) for r in L.itertuples()}).T; print(fz.round(2).to_string())
print('\n(6) peers whose tracked wallets move (mean share unchanged < 0.5 in the year before)')
for r in C7.itertuples():
    x=index(r.date); hit=set(h[(h.date-r.date).abs()<=pd.Timedelta(days=21)].cex.dropna()); th=h[(h.cex==r.cex)&(h.date==r.date)].amount_usd.iloc[0]; q=x/x.loc[-1]-1; m=SM.loc[r.date-pd.Timedelta(days=365):r.date].mean()
    o=[]
    for k in (1,2,3,4,7,8,14):
        a=[c for c in usable(x,k) if c not in hit]; b=[c for c in a if m[c]<.5]; o.append((k,len(a),round(100*(q[r.cex][k]-q[a].loc[k].median()+th/x[r.cex][-1]),1),len(b),round(100*(q[r.cex][k]-q[b].loc[k].median()+th/x[r.cex][-1]),1)))
    print(r.cex,'(day, n peers, beyond; n moving peers, beyond)',o)
V=R[R.core&R.k.isin([7,14])]
for k in (7,14):
    for nm,v in (('all six',V[V.k==k]),('without BingX, Phemex',V[(V.k==k)&~V.cex.isin(['BingX','Phemex'])])):
        for c in ('excess','beyond_theft'): n=len(v); m=v[c].mean(); e=stats.t.ppf(.975,n-1)*v[c].std(ddof=1)/n**.5; print(k,nm,c,f'{m:.1f} [{m-e:.1f}, {m+e:.1f}]')
