# Table 3 day-0 changes in exchange-tagged supply, and the placebo for Fig. 2:
# the same peer-relative reserve ratio computed for every other exchange in each hack window.
import pandas as pd
D='data/raw'
import os; END=pd.Timestamp(os.environ.get('SAMPLE_END','2026-12-20'))  # last day of the sample
cm=pd.read_csv(f'{D}/market_coinmetrics_daily.csv',parse_dates=['date'])
stolen={('2025-02-21','eth'):401347,('2025-02-21','btc'):0,('2026-10-29','btc'):18270,('2026-10-29','eth'):200630}
for (d,a),st in stolen.items():
    s=cm[cm.asset==a].set_index('date').SplyExNtv; ch=s.loc[d]-s.shift(1).loc[d]
    print(d,a,'net change',round(ch),'stolen',st,'stolen/fall',round(st/-ch,3) if ch<0 and st else '-','net of theft',round(ch+st))
cex=pd.read_csv(f'{D}/cex_reserves_daily.csv',parse_dates=['date']).pivot(index='date',columns='cex',values='reserves_usd')
for nm,t,days in [('Bybit','2025-02-21',4),('Binance','2026-10-29',8)]:
    t=pd.Timestamp(t); w=cex.loc[t-pd.Timedelta(days=1):t+pd.Timedelta(days=16)].dropna(axis=1,how='any')
    res={}
    for ex in w.columns:
        own=w[ex]; oth=w.drop(columns=ex).sum(axis=1); r=(own/own.iloc[0])/(oth/oth.iloc[0])*100
        res[ex]=r.iloc[1:1+days].min()
    print(nm,'lowest ratio over days 0 to',days-1); print(pd.Series(res).sort_values().round(1).head(5).to_string())
