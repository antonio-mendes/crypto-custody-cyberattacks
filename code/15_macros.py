# numbers quoted in the text that depend on the news data
import pandas as pd, io, contextlib
b=io.StringIO()
with contextlib.redirect_stdout(b): exec(open('code/07_attention_first_stage.py').read())
A=pd.read_csv('out/attention_events.csv'); Z=pd.read_csv('out/shock_table.csv'); Z=Z[Z.start=='2021-01']; m=lambda v:f"${v:+.0f}$".replace('+','')
f=lambda d:(lambda r:f"{m(r['est'])} bp ({m(r['lo'])} to {m(r['hi'])})")(analyse(d,0,7,'eth_on_exch'))
print('spike dates',int(R.cyber_spike.sum()),R[R.cyber_spike].event.tolist())
q=dict(SPIKEETH=f(R[R.cyber_spike].date),NOSPIKEETH=f(R[~R.cyber_spike].date),ATTSIG=int((A.p<.05).sum()),ATTN=len(A),NSIG=int((Z.t.abs()>1.96).sum()))
open('manuscript/tables/macros.tex','w').write(''.join(f'\\newcommand{{\\{k}}}{{{v}}}\n' for k,v in q.items())); print(q,'min q',Z.q.min(),'incident max|t|',Z[Z.shock=='hacks_n'].t.abs().max())
