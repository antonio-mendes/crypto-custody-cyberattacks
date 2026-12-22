# Full table for the weekly-shock local projections: 5 shocks x 8 outcomes x 4 horizons, with HAC t statistics,
# Benjamini-Hochberg q-values, the list of coefficients with |t| > 1.96, and the same for a sample starting in 2022.
import io, contextlib
from scipy import stats
src=open('code/02_local_projections.py').read()
with contextlib.redirect_stdout(io.StringIO()): exec(src.split("pd.set_option('display.width',220)")[0])
S['crypto_news']=shock(p.gdelt_crypto_hack_per10k.loc['2020-06':])
def coef(y,s,start,h):
    out=globals()['lp'](y,s,start,H=(h,)); raise NotImplementedError
body=src[src.index('def lp('):src.index("pd.set_option('display.width',220)")].replace("out[h]=f\"{r.params['s']:+.2f} ({r.tvalues['s']:+.1f})\"","out[h]=(r.params['s'],r.bse['s'],r.tvalues['s'],len(d))").replace('def lp(','def lpn(')
exec(body); del coef
rows=[]
for start in ('2021-01','2022-01'):
    for s in ('ransomware','kev','hacks_n','composite','news_cyber','crypto_news'):
        for y in Y:
            o,_=lpn(y,s,start)
            rows+= [dict(start=start,shock=s,outcome=y,h=h,b=v[0],se=v[1],t=v[2],n=v[3]) for h,v in o.items()]
R=pd.DataFrame(rows); R['p']=2*stats.norm.sf(R.t.abs()); R['q']=np.nan
for st in R.start.unique():
    m=R.start==st; R.loc[m,'q']=stats.false_discovery_control(R[m].p)
R.to_csv('out/shock_table.csv',index=False)
for st in R.start.unique():
    r=R[R.start==st]; print('\nsample from',st,': |t|>1.96 in',(r.t.abs()>1.96).sum(),'of',len(r),' expected',round(.05*len(r),1),' min q',r.q.min().round(3)); print(r[r.t.abs()>1.96].round(3).to_string(index=False))
    print(r.assign(c=r.b.map('{:+.2f}'.format)+' ('+r.t.map('{:+.1f}'.format)+')').pivot(index=['shock','outcome'],columns='h',values='c').to_string())
# lending TVL after cyber news: end date of the news series, and start of the sample
news=p.gdelt_cyberattack_per10k+p.gdelt_ransomware_per10k+p.gdelt_data_breach_per10k
for e in ('2025-12-29','2026-06-29','2026-09-21'):
    S['news_cyber']=shock(news.loc['2020-06':e])
    for st in ('2021-01','2022-01'): print('lending TVL, news to',e,'sample from',st,{h:(round(float(v[0]),2),round(float(v[2]),2)) for h,v in lpn('tvl_lending','news_cyber',st)[0].items()})
