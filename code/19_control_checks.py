# Checks on the aggregate tests: controls dated before the event only,
# alternative definitions of the weekly shock, and no winsorising for hacks, news spikes and gross flows.
import io, contextlib, re
import pandas as pd, numpy as np, statsmodels.api as sm
from scipy import stats
q=contextlib.redirect_stdout
src1=open('code/01_abnormal_changes.py').read(); src5=open('code/05_confidence_intervals.py').read(); s13=open('code/13_attention_events.py').read()
def residuals(controls,wins):
    ns={}; code=src1[:src1.index('AR={}')].replace("NOWINS='--no-winsor' in sys.argv",f'NOWINS={not wins}')
    with q(io.StringIO()): exec(code,ns)
    Y,X=ns['Y'],ns['X']; keep={'main':list(X),'noFG':[c for c in X if c!='fg'],'pre':[c for c in X if c not in ('rb','re','vix','tb','fg')]}[controls]; o={}
    for c in Y:
        d=pd.concat([Y[c],Y[c].shift(1).rename('l1'),X[keep]],axis=1).dropna(); o[c]=sm.OLS(d[c],sm.add_constant(d.drop(columns=c))).fit().resid.reindex(Y.index)
    return pd.DataFrame(o)
exec(src5[:src5.index('rows=[]')])
AT=None; body=s13[s13.index("import sys; sys.path"):s13.index('R=pd.DataFrame(rows)')]
out=[]
for ctl_ in ('main','noFG','pre'):
    for wins in (True,False):
        AR=residuals(ctl_,wins)
        for nm,d,(a,b) in sets:
            if nm.strip() in ('Pooled AI + non-AI','Crypto hacks >=100M','at exchanges'):
                for c in cols[:4]: r=analyse(d,a,b,c); out.append(dict(ctl=ctl_,wins=wins,set=nm.strip(),outcome=c,**{k:r[k] for k in ('n','G','est','lo','hi','p')}))
        ns=dict(globals()); exec(body,ns)
        for r in ns['rows']:
            if r['win']=='0-7': out.append(dict(ctl=ctl_,wins=wins,set=f"{r['news']} {r['q']}",**{k:r[k] for k in ('outcome','n','G','est','lo','hi','p')}))
E1=pd.DataFrame(out); E1.to_csv('out/control_checks_events.csv',index=False)
E1['s']=E1.apply(lambda r:f"{r.est:+.0f} [{r.lo:+.0f},{r.hi:+.0f}]"+('*' if r.p<.05 else ''),axis=1)
pd.set_option('display.width',260); pd.set_option('display.max_rows',300)
print(E1[E1.outcome.isin(cols[:4])].pivot(index=['set','ctl','wins'],columns='outcome',values='s').to_string())
# gross flows without winsorising, and with lagged returns only
s10=open('code/10_gross_flows.py').read(); s10=s10[:s10.index('R=pd.DataFrame(rows)')]; clip="; AR=AR.apply(lambda s:s.clip(s.quantile(.005),s.quantile(.995)))"; assert clip in s10
for nm,code in (('main',s10),('no winsor',s10.replace(clip,'')),('pre-event controls',s10.replace('for l in range(4)]+[R0[a].abs().rename(f\'abs{a}\') for a in g]','for l in range(1,4)]'))):
    ns={}
    with q(io.StringIO()): exec(code,ns)
    f=pd.DataFrame(ns['rows']); f=f[f.set.isin(['Pooled AI + non-AI','Crypto hacks >=100M','at exchanges'])]; f['s']=f.apply(lambda r:f"{r.est:+.1f} [{r.lo:+.1f},{r.hi:+.1f}]",axis=1); print('\nflows',nm); print(f.pivot(index='set',columns='outcome',values='s').to_string())
# weekly shocks
s2=open('code/02_local_projections.py').read()
with q(io.StringIO()): exec(s2[:s2.index("pd.set_option('display.width',220)")])
raw={'ransomware':p.ransomware_victims_posted.loc['2020-06':],'kev':p.kev_added.loc['2021-12':],'hacks_n':p.n_hacks.fillna(0).loc['2020-06':],'news_cyber':(p.gdelt_cyberattack_per10k+p.gdelt_ransomware_per10k+p.gdelt_data_breach_per10k).loc['2020-06':],'crypto_news':p.gdelt_crypto_hack_per10k.loc['2020-06':]}
def des(s,trend=True):
    x=np.log1p(s); d=pd.concat([x]+[x.shift(i).rename(f'l{i}') for i in range(1,5)],axis=1).dropna(); d.columns=['x','l1','l2','l3','l4']
    if trend: d['t']=np.arange(len(d))
    return d
def full(s,trend): d=des(s,trend); return sm.OLS(d.x,sm.add_constant(d.drop(columns='x'))).fit().resid
def recursive(s,window=None,first=26):  # one-step-ahead forecast error; past data only
    d=des(s,False); e={}
    for i in range(first,len(d)):
        a=d.iloc[max(0,i-window) if window else 0:i]; A=np.c_[np.ones(len(a)),a.drop(columns='x')]; b=np.linalg.lstsq(A,a.x.values,rcond=None)[0]; e[d.index[i]]=d.x.iloc[i]-b@np.r_[1,d.drop(columns='x').iloc[i]]
    return pd.Series(e)
DEF={'trend (main)':lambda s:full(s,True),'no trend':lambda s:full(s,False),'recursive':recursive,'rolling 104w':lambda s:recursive(s,104),'log change':lambda s:np.log1p(s).diff()}
def lpc(y,s,start,h,pre):
    s=s.reindex(Y.index)  # calendar weeks, so that lags skip nothing when a news week is missing
    dy=(Y[y].shift(-h)-Y[y].shift(1)).rename('dy'); z=[dy,s.rename('s'),s.shift(1).rename('s1'),Y[y].diff().shift(1).rename('ly'),C[['rb1','re1']]]
    if pre: z+=[C[['dvix','dtb','dfg']].shift(1)]
    else: z+=[C[['dvix','dtb','dfg']],rb.rolling(h+1).sum().shift(-h).rename('rbf'),re_.rolling(h+1).sum().shift(-h).rename('ref')]
    d=pd.concat(z,axis=1).loc[start:].dropna(); r=sm.OLS(d.dy,sm.add_constant(d.drop(columns='dy'))).fit(cov_type='HAC',cov_kwds={'maxlags':h+2}); return r.params['s'],r.tvalues['s']
re_=re; rows=[]
for nm,f in DEF.items():
    SS={k:(lambda e:e/e.std())(f(v)) for k,v in raw.items()}; c=pd.DataFrame(SS)[['ransomware','kev','hacks_n']].mean(axis=1,skipna=False); SS['composite']=c/c.std()
    for pre in (False,True):
        for k,s in SS.items():
            for y in Y:
                for h in (1,2,4,8): b,t=lpc(y,s,'2021-01',h,pre); rows.append(dict(defn=nm,pre=pre,shock=k,outcome=y,h=h,b=b,t=t))
W=pd.DataFrame(rows); W['p']=2*stats.norm.sf(W.t.abs()); W['q']=W.groupby(['defn','pre']).p.transform(stats.false_discovery_control); W.to_csv('out/control_checks_weekly.csv',index=False)
print('\nweekly: |t|>1.96 of 192, min q'); print(W.groupby(['defn','pre'],sort=False).agg(n=('t','size'),sig=('t',lambda t:(t.abs()>1.96).sum()),minq=('q','min')).round(3).to_string())
w=W[(W.t.abs()>1.96)]; print(w.round(2).to_string(index=False))

print('\nlending TVL after cyber news, by definition of the shock and start of the sample: coefficient (t) at 1, 2, 4, 8 weeks')
for nm,f in DEF.items():
    e=f(raw['news_cyber']); e=e/e.std()
    for st in ('2021-01','2022-01'): print(f'{nm:14s}',st,' '.join('{:+.2f} ({:+.1f})'.format(*lpc('tvl_lending',e,st,h,False)) for h in (1,2,4,8)))
