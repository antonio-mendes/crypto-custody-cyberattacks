# LaTeX tables for the manuscript, written from the CSV files in out/
import pandas as pd, numpy as np, os
os.makedirs('manuscript/tables',exist_ok=True)
sg=lambda v,d=0:('$-$' if round(v,d)<0 else '')+f'{abs(round(v,d)):,.{d}f}'
ci=lambda r,d=0:f"{sg(r.est,d)} [{sg(r.lo,d)}, {sg(r.hi,d)}]"
def w(n,rows): open(f'manuscript/tables/{n}.tex','w').write('\n'.join(rows)+'\n')
# Table: event studies
C=pd.read_csv('out/ci_events.csv'); A=pd.read_csv('out/attention_events.csv'); cols=['btc_on_exch','eth_on_exch','stable_supply','tvl_lending']; out=[]
def row(lab,d): x=d.set_index('outcome').loc[cols]; return lab+f" & {int(x.n.iloc[0])} ({int(x.G.iloc[0])}) & "+' & '.join(ci(r) for r in x.itertuples())+r' \\'
out.append(r'\multicolumn{6}{l}{\emph{(a) Listed events}}\\')
for s,l in [('AI-enabled disclosures','AI-enabled'),('  attacks only',r'\quad attacks only'),('Non-AI incidents','Non-AI incidents'),('Pooled AI + non-AI','Pooled'),('Crypto hacks >=100M',r'Crypto hacks $\geq$ \$100M'),('  at exchanges',r'\quad at exchanges')]: out.append(row(l,C[C.set==s]))
out.append(r'\midrule\multicolumn{6}{l}{\emph{(b) Events defined by news attention}}\\')
for nm in ('cyber news','crypto-hack news'):
    for q,l in ((.90,'top 10\\%'),(.95,'top 5\\%'),(.99,'top 1\\%')): out.append(row((nm[0].upper()+nm[1:]+', '+l),A[(A.news==nm)&(A.q==q)&(A.win=='0-7')]))
w('events',out)
# Table: weekly shocks
R=pd.read_csv('out/shock_table.csv'); r=R[R.start=='2021-01']; out=[]
N={'ransomware':'Ransomware posts','kev':'KEV additions','hacks_n':'Cryptoasset incidents','composite':'Composite','news_cyber':'Cyber news','crypto_news':'Crypto-hack news'}
Yn={'btc_on_exch':'BTC on exch.','eth_on_exch':'ETH on exch.','stable_supply':'Stablecoin supply','stable_share':'Stablecoin share','tvl_lending':'Lending TVL','defi_tvl':'DeFi TVL','cex_reserves':'Exchange reserves','btc_active':'BTC active addr.'}
for s,l in N.items():
    c=[l]
    for y in cols:
        for h in (1,4): z=r[(r.shock==s)&(r.outcome==y)&(r.h==h)].iloc[0]; c.append(f"{sg(z.b,2)} ({sg(z.t,1)})")
    out.append(' & '.join(c)+r' \\')
w('shocks',out)
z=R.merge(R[R.start=='2022-01'][['shock','outcome','h','b','t']],on=['shock','outcome','h'],suffixes=('','_22')); z=z[(z.start=='2021-01')&(z.t.abs()>1.96)]
w('significant',[f"{N[a.shock]} & {Yn[a.outcome]} & {a.h} & {sg(a.b,2)} & {sg(a.t,1)} & {a.q:.2f} & {sg(a.b_22,2)} & {sg(a.t_22,1)} \\\\" for a in z.itertuples()])
# Table: hacked exchanges
V=pd.read_csv('out/venue_panel.csv'); P=pd.read_csv('out/venue_placebo.csv'); Q2=pd.read_csv('out/venue_placebo_pre.csv'); out=[]
for core in (True,False):
    if not core: out.append(r'\midrule')
    for a in V[(V.k==7)&(V.core==core)].itertuples():
        b=V[(V.date==a.date)&(V.k==14)&(V.event==a.event)].iloc[0]; q=P[(P.date==a.date)&(P.event==a.event)].set_index('k')
        f=lambda x:'$<$0.01' if x<.01 else f'{x:.2f}'
        # below the line no coins left tracked wallets, so the theft is not added back: change and p refer to the excess
        s=Q2[(Q2.date==a.date)&(Q2.cex==a.cex)].set_index('k'); pc='p_sym' if core else 'p_excess'; v7,v14=(sg(a.beyond_theft,1),sg(b.beyond_theft,1)) if core else ('--',sg(b.excess,1))
        out.append(f"{a.cex}, {pd.Timestamp(a.date):%b %Y} & {a.base_bn:.1f} & {sg(a.theft,1) if core else '--'} & {sg(a.excess,1)} & {v7} & {f(s[pc][7])} & {v14} & {f(s[pc][14])} & {sg(q.peers_pct[7],1)} ({f(q.peers_p_high[7])}) \\\\")
w('venues',out)
# Table: gross flows
G=pd.read_csv('out/gross_flows.csv'); out=[]
for s,l in [('Pooled AI + non-AI','Pooled disclosures'),('Crypto hacks >=100M',r'Crypto hacks $\geq$ \$100M'),('at exchanges',r'\quad at exchanges')]:
    x=G[G.set==s].set_index('outcome').loc[['btc_out','btc_in','eth_out','eth_in']]; out.append(l+' & '+' & '.join(ci(r,1) for r in x.itertuples())+r' \\')
w('flows',out)
