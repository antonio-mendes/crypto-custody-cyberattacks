# News shares from GDELT without days on which GDELT's own coverage failed.
# From 3 October 2026 GDELT reports a small fraction of its usual number of articles (often under 5,000 a day, against
# about 130,000), so shares after that date reflect which few sources were read. The news series end on 2 October 2026.
# Before that, a day is dropped if its total article count is below half the median of the preceding 365 days.
import pandas as pd
NEWS_END=pd.Timestamp('2026-10-02')
def daily_news(path='data/raw/gdelt_news_volume_daily.csv'):
    g=pd.read_csv(path,parse_dates=['date']); g=g[g.date<=NEWS_END]
    t=g.groupby('date').total_articles.max().asfreq('D'); ok=(t>=.5*t.rolling(365,min_periods=90).median().shift(1).bfill())
    return g.pivot_table(index='date',columns='series',values='share_per_10k').asfreq('D').where(ok.where(t.notna(),False))
def add_weekly(p):  # weekly means over valid days, weeks (Monday start) with at least four of them
    w=daily_news().resample('W-MON',label='left',closed='left'); m=w.mean().where(w.count()>=4).add_prefix('gdelt_').add_suffix('_per10k')
    p=p.copy()
    for c in m: p[c]=m[c].reindex(p.index)
    return p
if __name__=='__main__':
    P=daily_news()['cyberattack']['2019':]; print('valid days',P.notna().sum(),'dropped',P[P.isna()].index.year.value_counts().sort_index().to_dict())
