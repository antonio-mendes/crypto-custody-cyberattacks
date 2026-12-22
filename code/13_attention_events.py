# Events defined by news attention instead of by a list. The statistic is the one in 07_attention_first_stage.py:
# log news share on days 0-2 minus its mean on days -35 to -8. A day is a candidate if it is above the q-th percentile of
# its calendar year; candidates are taken from the largest down, keeping only days more than 21 days from one already kept.
# Exploratory: the rule was set after the first results. All thresholds and both news definitions are reported.
src=open('code/05_confidence_intervals.py').read(); exec(src[:src.index('rows=[]')])
import sys; sys.path.insert(0,'code'); from news_data import daily_news, add_weekly, NEWS_END
P=daily_news()
def stat(s):
    l=np.log(s.where(s>0)); return l.rolling(3,min_periods=2).mean().shift(-2)-l.rolling(28,min_periods=14).mean().shift(8)
S={'cyber news':stat(P[['cyberattack','data_breach','ransomware']].sum(axis=1,min_count=3)),'crypto-hack news':stat(P['crypto_hack'])}
rows=[];dates={}
for nm,s in S.items():
    s=s['2019-02-10':min(END-pd.Timedelta(days=9),NEWS_END-pd.Timedelta(days=2))].dropna()
    for q in (.90,.95,.99):
        thr=s.groupby(s.index.year).transform(lambda x:x.quantile(q)); keep=[]
        for d in s[s>thr].sort_values(ascending=False).index:
            if all(abs((d-x).days)>21 for x in keep): keep.append(d)
        dates[(nm,q)]=sorted(keep)
        for c in cols:
            for w in ((0,7),(0,14)):
                r=analyse(pd.Series(keep),*w,c); rows.append(dict(news=nm,q=q,win=f'{w[0]}-{w[1]}',outcome=c,**{k:r[k] for k in ('n','G','est','lo','hi','p','mde')}))
R=pd.DataFrame(rows); R.to_csv('out/attention_events.csv',index=False)
R['s']=R.apply(lambda r:f"{r.est:+.0f} [{r.lo:+.0f},{r.hi:+.0f}] p={r.p:.2f}",axis=1)
pd.set_option('display.width',250); print(R[R.outcome.isin(cols[:4])].pivot(index=['news','q','win','n'],columns='outcome',values='s').to_string())
print('p<0.05:',(R.p<.05).sum(),'of',len(R)); print(R[R.p<.05].to_string())
for k in (('cyber news',.99),('crypto-hack news',.99)): print(k,[str(d.date()) for d in dates[k]])
