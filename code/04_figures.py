import pandas as pd, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
D='data/raw'
import os; END=pd.Timestamp(os.environ.get('SAMPLE_END','2026-12-20'))  # last day of the sample
plt.rcParams.update({'pdf.fonttype':42,'ps.fonttype':42,'mathtext.fontset':'stix','font.serif':['Liberation Serif'],'font.size':8,'font.family':'serif','axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.6,'legend.frameon':False})
MD={'CreationDate':None,'Creator':None,'Producer':None}
m=pd.read_csv(f'{D}/cyber_panel_monthly.csv',parse_dates=['month']).set_index('month').loc['2022-10':'2026-11']
cm=pd.read_csv(f'{D}/market_coinmetrics_daily.csv',parse_dates=['date'])
b=cm[cm.asset=='btc'].set_index('date'); e=cm[cm.asset=='eth'].set_index('date')
fig,ax=plt.subplots(1,2,figsize=(4.8,1.9))
for c,l,ls,col in [('ransomware_victims_posted','Ransomware leak-site posts','-','k'),('kev_added','KEV additions','--','k'),('nvd_cves_published','CVEs published',':','k'),('crypto_hacks_defillama_n','Cryptoasset incidents','-','0.6')]:
    s=m[c].rolling(3).mean().loc['2023-01':]; ax[0].plot(s.index,s/m.loc['2023',c].mean()*100,ls,color=col,lw=1.0,label=l)
ax[0].set_yscale('log'); ax[0].set_ylim(45,1500); ax[0].set_yticks([50,100,200,400,800]); ax[0].set_yticklabels(['50','100','200','400','800']); ax[0].minorticks_off()
ax[0].set_ylabel('Index, 2023 mean = 100',fontsize=7); ax[0].set_title('(a) Incident and vulnerability counts',fontsize=8); ax[0].legend(fontsize=6,loc='upper left',handlelength=2.4)
ax[0].set_xticks(pd.to_datetime(['2023','2024','2025','2026'])); ax[0].set_xticklabels(['2023','2024','2025','2026'])
for s,l,ls in [(b,'BTC','-'),(e,'ETH','--')]:
    x=(s.SplyExNtv/s.SplyCur*100).loc['2021-01':END]; ax[1].plot(x.index,x,ls,color='k',lw=1.0,label=l)
ax[1].axvline(pd.Timestamp('2025-01-01'),color='0.6',lw=.6,ls=':'); ax[1].set_ylabel('% of supply',fontsize=7)
ax[1].set_title('(b) Supply held on exchanges',fontsize=8); ax[1].legend(fontsize=6)
ax[1].set_xticks(pd.to_datetime(['2021','2022','2023','2024','2025','2026'])); ax[1].set_xticklabels(['2021','22','23','24','25','26'])
for a in ax: a.tick_params(axis='x',labelsize=7)
plt.tight_layout(pad=.4); plt.savefig('manuscript/fig1.pdf',metadata=MD); plt.close()
# Fig. 2: hacked exchange minus peer median, constant prices (out/venue_paths.csv from 11_venue_panel.py)
R=pd.read_csv('out/venue_panel.csv'); R=R[R.core&(R.k==7)]; Q=pd.read_csv('out/venue_paths.csv',header=[0,1],index_col=0)
# withdrawal suspensions in days from 00:00 UTC of the hack day (lists/hacked_exchange_panel.csv)
HALT={('HTX','2023-11-22'):(.5,2.70,16),('BingX','2024-09-20'):(-.17,1.02,16),('Phemex','2025-01-23'):(.63,1.74,16),('Bitget','2026-09-24'):(.8,4.33,8.33),('Binance','2026-10-29'):(.84,3.25,16)}  # start, first reopening, full reopening (cut at 16)
fig,ax=plt.subplots(2,3,figsize=(4.8,2.9),sharex=True,sharey=True)
for a,r in zip(ax.flat,R.itertuples()):
    y=Q[(r.cex,r.date)]; a.plot(y.index,y,'-k',lw=1.1); a.axhline(r.theft,color='0.4',lw=.8,ls=':'); a.axhline(0,color='0.8',lw=.5)
    if (r.cex,r.date) in HALT: u,v,z=HALT[(r.cex,r.date)]; a.axvspan(u,v,color='0.84',lw=0); a.axvspan(v,z,color='0.94',lw=0)
    a.set_title(f'{r.cex}, {pd.Timestamp(r.date):%b %Y} (${r.base_bn:.1f}B)',fontsize=7); a.set_xticks([0,4,8,12,16]); a.tick_params(labelsize=6.5)
for a in ax[1]: a.set_xlabel('Days from hack',fontsize=7)
for a in ax[:,0]: a.set_ylabel('Points vs peers',fontsize=7)
plt.tight_layout(pad=.4); plt.savefig('manuscript/fig2.pdf',metadata=MD); plt.close()
