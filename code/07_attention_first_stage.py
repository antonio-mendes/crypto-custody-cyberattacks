# Attention first stage for sets (i) and (ii): GDELT news share on days 0-2 vs days -35 to -8,
# spike = top decile of the same statistic over all days in the same year. Then event study on spike dates.
import pandas as pd, numpy as np, sys
D='data/raw'
import os; END=pd.Timestamp(os.environ.get('SAMPLE_END','2026-12-20'))  # last day of the sample
import sys; sys.path.insert(0,'code'); from news_data import daily_news, add_weekly, NEWS_END
P=daily_news()
def stat(s):
    l=np.log(s.where(s>0))
    post=l.rolling(3,min_periods=2).mean().shift(-2)          # days 0..2
    pre=l.rolling(28,min_periods=14).mean().shift(8)          # days -35..-8
    return post-pre
S=pd.DataFrame({'cyber':stat(P[['cyberattack','data_breach','ransomware']].sum(axis=1,min_count=3)),'crypto':stat(P['crypto_hack']),'aiscam':stat(P.reindex(columns=['crypto_ai_scam','deepfake_scam','ai_phishing']).sum(axis=1,min_count=2))})  # aiscam: exploratory only
S=S['2019':min(END-pd.Timedelta(days=4),NEWS_END-pd.Timedelta(days=2))]
# threshold: 90th percentile of the statistic over all days in the same year
thr=S.groupby(S.index.year).quantile(.9)
ai=pd.read_csv('lists/set_i_ai_enabled_disclosures.csv',parse_dates=['disclosure_date'])
ctl=pd.read_csv('lists/set_ii_non_ai_incidents.csv',parse_dates=['disclosure_date'])
ev=pd.concat([ai.assign(set='i')[['disclosure_date','event','set']],ctl.assign(set='ii')[['disclosure_date','event','set']]])
rows=[]
for _,r in ev.iterrows():
    d=r.disclosure_date; y=d.year
    x=S.loc[d]; t=thr.loc[y]
    rows.append(dict(date=d.date(),set=r.set,event=r.event,cyber=round(x.cyber,2),cyber_spike=x.cyber>t.cyber,crypto=round(x.crypto,2),crypto_spike=x.crypto>t.crypto,ai=round(x.aiscam,2),ai_spike=x.aiscam>t.aiscam))
R=pd.DataFrame(rows); R['any_spike']=R.cyber_spike|R.crypto_spike|(R.ai_spike&(R.set=='i'))
pd.set_option('display.width',250); print(R.to_string(index=False))
print(R.groupby('set')[['cyber_spike','crypto_spike','ai_spike','any_spike']].sum())
print('median cyber logratio',R.cyber.median(),'mean',R.cyber.mean().round(2))
R.to_csv('out/attention_first_stage.csv',index=False)

# --- event study on attention subsets ---
src=open('code/05_confidence_intervals.py').read(); exec(src[:src.index('rows=[]')])
R=pd.read_csv('out/attention_first_stage.csv',parse_dates=['date'])
for nm,m in [('cyber spike',R.cyber_spike),('any spike',R.any_spike),('no spike',~R.any_spike)]:
    d=R[m].date
    for c in ['btc_on_exch','eth_on_exch','stable_supply']:
        r=analyse(d,0,7,c); print(f"{nm:12s} {c:14s} n={r['n']} G={r['G']} {r['est']:+.0f} [{r['lo']:+.0f},{r['hi']:+.0f}] p={r['p']:.2f}")

# --- main check in the paper: cyber-news spike (6 dates) vs the other 30, with a difference test ---
from scipy import stats
for c in ['btc_on_exch','eth_on_exch']:
    a=analyse(R[R.cyber_spike].date,0,7,c); b=analyse(R[~R.cyber_spike].date,0,7,c)
    diff=a['est']-b['est']; se=np.hypot(a['se'],b['se']); df=min(a['G'],b['G'])-1
    print(c,'spike',a['n'],f"{a['est']:+.0f} [{a['lo']:+.0f},{a['hi']:+.0f}]",'other',b['n'],f"{b['est']:+.0f} [{b['lo']:+.0f},{b['hi']:+.0f}]",'diff p',round(2*stats.t.sf(abs(diff/se),df),2))
