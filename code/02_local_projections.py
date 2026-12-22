import pandas as pd, numpy as np, statsmodels.api as sm, warnings
warnings.filterwarnings('ignore')
D='data/raw'
import os; END=pd.Timestamp(os.environ.get('SAMPLE_END','2026-12-20'))  # last day of the sample
p=pd.read_csv(f'{D}/panel_weekly.csv',parse_dates=['week']).set_index('week').loc[:END-pd.Timedelta(days=6)]
import sys; sys.path.insert(0,'code'); from news_data import daily_news, add_weekly, NEWS_END
p=add_weekly(p)  # news shares without days of failed GDELT coverage
# DefiLlama stocks are stamped 00:00 UTC: the value dated t is the end of day t-1. Take the end of each Sunday.
def _wk(f,col,cat_=None):
    d=pd.read_csv(f'{D}/{f}',parse_dates=['date'])
    if cat_: d=d[d.category==cat_]
    s=d.groupby('date')[col].sum(); s.index=s.index-pd.Timedelta(days=1); return s.resample('W-MON',label='left',closed='left').last().reindex(p.index)
p['defi_tvl_usd']=_wk('defi_tvl_total_daily.csv','tvl_usd'); p['stablecoin_supply_usd']=_wk('stablecoins_total_daily.csv','total_circulating_usd')
p['tvl_lending_topN']=_wk('defi_tvl_by_category_daily.csv','tvl_usd','Lending'); p['cex_reserves_top20_usd']=_wk('cex_reserves_daily.csv','reserves_usd')
cm=pd.read_csv(f'{D}/market_coinmetrics_daily.csv',parse_dates=['date'])
sc=cm.pivot(index='date',columns='asset',values='SplyCur').resample('W-MON',label='left',closed='left').last()
m=pd.read_csv(f'{D}/cyber_panel_monthly.csv',parse_dates=['month']).set_index('month')
print('--- the surge: monthly averages'); 
for a,b in [('2023','2023'),('2024','2024'),('2025','2025'),('2026-01','2026-05'),('2026-06','2026-10')]:
    print(a,b,m.loc[a:b,['ransomware_victims_posted','ransomware_active_groups','kev_added','nvd_cves_published','crypto_hacks_defillama_n']].mean().round(0).to_dict())
L=lambda s:np.log(s.where(s>0))
Y=pd.DataFrame({'btc_on_exch':L(p.btc_SplyExNtv),'eth_on_exch':L(p.eth_SplyExNtv),'stable_supply':L(p.stablecoin_supply_usd),
 'stable_share':L(p.stablecoin_supply_usd/(p.stablecoin_supply_usd+p.btc_CapMrktCurUSD+p.eth_CapMrktCurUSD)),
 'defi_tvl':L(p.defi_tvl_usd),'tvl_lending':L(p.tvl_lending_topN),'cex_reserves':L(p.cex_reserves_top20_usd),'btc_active':L(p.btc_AdrActCnt)})*100
rb=L(p.btc_PriceUSD).diff()*100; re=L(p.eth_PriceUSD).diff()*100
C=pd.DataFrame({'rb':rb,'re':re,'rb1':rb.shift(1),'re1':re.shift(1),'dvix':p.VIXCLS.diff(),'dtb':p.DTB3.diff(),'dfg':p.fear_greed.diff()})
def shock(s,lags=4):
    x=np.log1p(s); d=pd.concat([x]+[x.shift(i).rename(f'l{i}') for i in range(1,lags+1)],axis=1).dropna(); d['t']=np.arange(len(d))
    r=sm.OLS(d.iloc[:,0],sm.add_constant(d.iloc[:,1:])).fit().resid; return (r/r.std())
S=pd.DataFrame({'ransomware':shock(p.ransomware_victims_posted.loc['2020-06':]),'kev':shock(p.kev_added.loc['2021-12':]),
 'hacks_n':shock(p.n_hacks.fillna(0).loc['2020-06':]),'news_cyber':shock((p.gdelt_cyberattack_per10k+p.gdelt_ransomware_per10k+p.gdelt_data_breach_per10k).loc['2020-06':])})
S['composite']=S[['ransomware','kev','hacks_n']].mean(axis=1,skipna=False).pipe(lambda s:s/s.std())
print('shock corr:\n',S.corr().round(2))
def lp(y,s,start,H=(1,2,4,8)):
    out={}
    for h in H:
        dy=(Y[y].shift(-h)-Y[y].shift(1)).rename('dy')   # cumulative change t-1 -> t+h
        fut=pd.concat([rb.rolling(h+1).sum().shift(-h).rename('rbf'),re.rolling(h+1).sum().shift(-h).rename('ref')],axis=1)
        d=pd.concat([dy,S[s].rename('s'),S[s].shift(1).rename('s1'),Y[y].diff().shift(1).rename('ly'),C[['rb1','re1','dvix','dtb','dfg']],fut],axis=1).loc[start:].dropna()
        r=sm.OLS(d.dy,sm.add_constant(d.drop(columns='dy'))).fit(cov_type='HAC',cov_kwds={'maxlags':h+2})
        out[h]=f"{r.params['s']:+.2f} ({r.tvalues['s']:+.1f})"; n=len(d)
    return out,n
pd.set_option('display.width',220)
for start in ('2021-01','2025-01'):
  for s in ('ransomware','kev','composite','news_cyber'):
    rows={}
    for y in Y: rows[y],n=lp(y,s,start)
    print(f'\n=== LP: response (% cumulative, per 1 sd {s} shock) [coef (t)], sample from {start}, n~{n}'); print(pd.DataFrame(rows).T.rename(columns=lambda h:f'h={h}w').to_string())
# regime comparison: weekly drift in outcomes net of price, surge (2026-06+) vs before
print('\n--- regime: mean weekly change (%), residualised on returns')
for y in Y:
    d=pd.concat([Y[y].diff().rename('dy'),C[['rb','re','rb1','re1']]],axis=1).loc['2023-01':].dropna(); d['surge']=(d.index>='2026-06-01').astype(float)
    r=sm.OLS(d.dy,sm.add_constant(d.drop(columns='dy'))).fit(cov_type='HAC',cov_kwds={'maxlags':4}); print(f"{y:14s} surge dummy {r.params['surge']:+.3f} %/wk (t={r.tvalues['surge']:+.1f})  n_surge={int(d.surge.sum())}")
