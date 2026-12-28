# Tables for the short version of the paper, from the CSV files in out/ and the hacked-exchange table of script 14.
# usage: python code/22_short_version_tables.py [output folder]   (run after 14 and 21)
import os, sys, pandas as pd
O=sys.argv[1] if len(sys.argv)>1 else 'out/short_version_tables'; os.makedirs(O,exist_ok=True)
sg=lambda v,d=0:('$-$' if round(v,d)<0 else '')+f'{abs(round(v,d)):,.{d}f}'
ci=lambda r,d=0:f"{sg(r.est,d)} [{sg(r.lo,d)}, {sg(r.hi,d)}]"
def w(n,rows): open(f'{O}/{n}.tex','w').write('\n'.join(rows)+'\n')
cols=['btc_on_exch','eth_on_exch','stable_supply','tvl_lending']
C=pd.read_csv('out/ci_events.csv'); A=pd.read_csv('out/attention_events.csv'); S=pd.read_csv('out/ci_subperiods.csv')
def row(lab,d): x=d.set_index('outcome').loc[cols]; return lab+f" & {int(x.n.iloc[0])} ({int(x.G.iloc[0])}) & "+' & '.join(ci(r) for r in x.itertuples())+r' \\'
sub=lambda s,p:S[(S.set==s)&(S.period==p)]
att=lambda n,q:A[(A.news==n)&(A.q==q)&(A.win=='0-7')]
w('main_events',[
 row('Disclosures, all',C[C.set=='Pooled AI + non-AI']),
 row(r'\quad 2019--2022',sub('Pooled AI + non-AI','2019-2022')),row(r'\quad 2023--2026',sub('Pooled AI + non-AI','2023-2026')),
 r'\addlinespace',row(r'Crypto hacks $\geq$ \$100M',C[C.set=='Crypto hacks >=100M']),
 row(r'\quad 2019--2022',sub('Crypto hacks >=100M','2019-2022')),row(r'\quad 2023--2026',sub('Crypto hacks >=100M','2023-2026')),
 row(r'\quad at exchanges',C[C.set=='  at exchanges']),
 r'\addlinespace',row('Cyber-news spikes',att('cyber news',.90)),row('Crypto-hack-news spikes',att('crypto-hack news',.90))])
# hacked exchanges: the rows above the line in tables/venues, without the last column (other exchanges)
v=open('manuscript/tables/venues.tex').read().split('\\midrule')[0].strip().split('\n')
w('main_venues',[' & '.join(r.split(' & ')[:-1])+r' \\' for r in v])
# appendix: all sub-period estimates with the difference
L={'btc_on_exch':'BTC on exch.','eth_on_exch':'ETH on exch.','stable_supply':'Stablecoins','tvl_lending':'Lending TVL'}
N={'Pooled AI + non-AI':'Disclosures','Crypto hacks >=100M':r'Hacks $\geq$ \$100M','at exchanges':r'\quad at exchanges'}; out=[]
for s,l in N.items():
    for c in cols:
        z=S[(S.set==s)&(S.outcome==c)].set_index('period'); a,b,d=z.loc['2019-2022'],z.loc['2023-2026'],z.loc['difference']
        out.append(f"{l if c==cols[0] else ''} & {L[c]} & {int(a.n)} & {ci(a)} & {int(b.n)} & {ci(b)} & {ci(d)} & {d.p:.2f} \\\\")
w('subperiods',out)
