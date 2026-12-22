# News-defined events with 14, 21 and 28 days between kept days (Table 2b uses 21)
CODE=open('code/13_attention_events.py').read().split("R=pd.DataFrame(rows)")[0]; out=[]
for gap in (14,21,28):
    exec(CODE.replace('>21',f'>{gap}')); d=pd.DataFrame(rows); out.append(d[(d.win=='0-7')&d.outcome.isin(['btc_on_exch','eth_on_exch'])].assign(gap=gap))
o=pd.concat(out); o.to_csv('out/sensitivity_news.csv',index=False); print(o[['news','q','gap','outcome','n','est','lo','hi','p']].round(2).to_string(index=False)); print('significant falls:',(o.hi<0).sum(),'of',len(o),'lowest est',o.est.min())
