import pandas as pd, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
D='data'
plt.rcParams.update({'pdf.fonttype':42,'ps.fonttype':42,'mathtext.fontset':'stix','font.serif':['Liberation Serif'],'font.size':8,'font.family':'serif','axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.6,'legend.frameon':False})
MD={'CreationDate':None,'Creator':None,'Producer':None}
m=pd.read_csv(f'{D}/cyber_panel_monthly.csv',parse_dates=['month']).set_index('month').loc['2022-10':'2026-10']
cm=pd.read_csv(f'{D}/market_coinmetrics_daily.csv',parse_dates=['date'])
b=cm[cm.asset=='btc'].set_index('date'); e=cm[cm.asset=='eth'].set_index('date')
fig,ax=plt.subplots(1,2,figsize=(4.8,1.9))
for c,l,ls,col in [('ransomware_victims_posted','Ransomware leak-site posts','-','k'),('kev_added','KEV additions','--','k'),('nvd_cves_published','CVEs published',':','k'),('crypto_hacks_defillama_n','Cryptoasset incidents','-','0.6')]:
    s=m[c].rolling(3).mean().loc['2023-01':]; ax[0].plot(s.index,s/m.loc['2023',c].mean()*100,ls,color=col,lw=1.0,label=l)
ax[0].set_yscale('log'); ax[0].set_ylim(45,1500); ax[0].set_yticks([50,100,200,400,800]); ax[0].set_yticklabels(['50','100','200','400','800']); ax[0].minorticks_off()
ax[0].set_ylabel('Index, 2023 mean = 100',fontsize=7); ax[0].set_title('(a) Incident and vulnerability counts',fontsize=8); ax[0].legend(fontsize=6,loc='upper left',handlelength=2.4)
ax[0].set_xticks(pd.to_datetime(['2023','2024','2025','2026'])); ax[0].set_xticklabels(['2023','2024','2025','2026'])
for s,l,ls in [(b,'BTC','-'),(e,'ETH','--')]:
    x=(s.SplyExNtv/s.SplyCur*100).loc['2021-01':'2026-11-14']; ax[1].plot(x.index,x,ls,color='k',lw=1.0,label=l)
ax[1].axvline(pd.Timestamp('2025-01-01'),color='0.6',lw=.6,ls=':'); ax[1].set_ylabel('% of supply',fontsize=7)
ax[1].set_title('(b) Supply held on exchanges',fontsize=8); ax[1].legend(fontsize=6)
ax[1].set_xticks(pd.to_datetime(['2021','2022','2023','2024','2025','2026'])); ax[1].set_xticklabels(['2021','22','23','24','25','26'])
for a in ax: a.tick_params(axis='x',labelsize=7)
plt.tight_layout(pad=.4); plt.savefig('fig1.pdf',metadata=MD); plt.close()
cex=pd.read_csv(f'{D}/cex_reserves_daily.csv',parse_dates=['date']).pivot(index='date',columns='cex',values='reserves_usd')
fig,ax=plt.subplots(1,2,figsize=(4.8,1.75),sharey=True)
for a,(nm,t,st) in zip(ax,[('Bybit','2025-02-21',1.46e9),('Binance','2026-10-29',6.36e9)]):
    t=pd.Timestamp(t); w=cex.loc[t-pd.Timedelta(days=1):t+pd.Timedelta(days=16)]
    own=w[nm]; oth=w.drop(columns=nm).dropna(axis=1,how='any').sum(axis=1)
    ratio=(own/own.iloc[0])/(oth/oth.iloc[0])*100; x=(ratio.index-t).days
    a.plot(x,ratio,'-k',lw=1.1); lvl=100*(1-st/own.iloc[0]); a.axhline(lvl,color='0.5',lw=.7,ls=':'); a.text(16,lvl+1.2,'theft only',fontsize=6,color='0.4',ha='right')
    a.axhline(100,color='0.8',lw=.5); a.set_title(f'{nm}, {t.date()}',fontsize=8); a.set_xlabel('Days from incident',fontsize=7); a.set_xticks([0,4,8,12,16])
ax[0].set_ylabel('Reserves vs other\nexchanges (day $-1$ = 100)',fontsize=6.5)
plt.tight_layout(pad=.4); plt.savefig('fig2.pdf',metadata=MD); plt.close()
