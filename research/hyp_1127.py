import pickle, sys
from datetime import date, timedelta
import pandas as pd, numpy as np
exec(open('replay_2026-11-19.py').read().split("ns['NIFTYBEES']=None")[0].replace('2026, 11, 19','2026, 11, 27').replace('2026,11,19','2026,11,27'))
SYMS=[x+'.NS' for x in N50]+['ZYDUSLIFE.NS','MCX.NS','BSE.NS','PRESTIGE.NS','SCHAEFFLER.NS','^NSEI','NIFTYBEES.NS']
DAY=date(2026,11,27)
raw=pickle.load(open('raw_1m_2026-11-27.pkl','rb'))
if False:
    for s in SYMS:
        try: df=ns['fetch_1m_chunked'](s,DAY-timedelta(days=22),DAY)
        except Exception as e: print('ERR',s,e); continue
        if df.empty: print('EMPTY',s); continue
        df.index=df.index.tz_convert('Asia/Calcutta') if df.index.tz is not None else df.index.tz_localize('UTC').tz_convert('Asia/Calcutta')
        raw[s]=df
    pickle.dump(raw,open('raw_1m_2026-11-27.pkl','wb'))
prep_day=ns['prep_day']; vwap_series=ns['vwap_series']
nb=prep_day(raw['NIFTYBEES.NS'],DAY); nbv=vwap_series(nb)
def nifty_dir(last1):
    x=nb[nb.index<=last1]
    if x.empty: return None
    c=float(x.iloc[-1]['Close']); v=float(nbv.loc[x.index[-1]])
    return 'long' if c>v else 'short' if c<v else None
ns['nifty_dir']=nifty_dir
tn=prep_day(raw['^NSEI'],DAY)
print('NSEI last',tn.index[-1], 'vol sum',tn.Volume.sum(), 'NB last',nb.index[-1])
FILLED_Y={'HDFCBANK.NS','SCHAEFFLER.NS'}
rel={};A=[];B=[];frames={};out={}
for s,df in raw.items():
    if s in('^NSEI','NIFTYBEES.NS'):continue
    rv=ns['relative_volume'](df,DAY); rel[s]=rv; td=prep_day(df,DAY); frames[s]=td
    if td.empty: out[s]='NO DATA';continue
    if not rv['passed']: out[s]=f"FILTERED RV={rv['rv']:.2f}x";continue
    if s in FILLED_Y and rv['rv']<5: out[s]=f"SKIP filled 26 Nov, RV={rv['rv']:.2f}x<5";continue
    a=ns['setup_a_signal'](s,td,tn); b=ns['setup_b_signal'](s,td,tn)
    if a:A.append(a)
    if b:B.append(b)
    if not a and not b: out[s]=f"passed RV={rv['rv']:.2f}x, no trigger"
sigs=[('A',x['time'],x) for x in A]+[('B',x['time'],x) for x in B]
sigs.sort(key=lambda z:(z[1],z[0]))
for k,t,x in sigs: print('SIG',k,x['sym'],x['side'],t.time(),round(x['entry'],2),round(x['stop'],2))
trades=[];eq=101625.5;taken=set();losses=0;day=0.0
for k,t,x in sigs:
    s=x['sym']
    if s in taken: continue
    if len(trades)>=2 or losses>=2 or day<=-2000:
        out[s]=f"SIGNAL but day cap (Setup{k} {x['side']} @{x['entry']:.2f} {t.time()})";taken.add(s);continue
    ex=ns['simulate_exit'](x,frames[s]); q=x['qty']
    g=round((ex['exit']-x['entry'])*q if x['side']=='long' else (x['entry']-ex['exit'])*q,2)
    c=ns['calc_costs'](x['side'],q,x['entry'],ex['exit']); net=round(g-c['total'],2)
    eq=round(eq+net,2);day=round(day+net,2);taken.add(s)
    if net<0:losses+=1
    trades.append({**x,**ex,'gross':g,'costs':c,'net':net,'equity_after':eq})
    out[s]=f"TRADED Setup{k}"

for k,t,x in sigs:
    s=x['sym']
    if 'day cap' not in out.get(s,''): continue
    ex=ns['simulate_exit'](x,frames[s]); q=x['qty']
    g=round((ex['exit']-x['entry'])*q if x['side']=='long' else (x['entry']-ex['exit'])*q,2)
    c=ns['calc_costs'](x['side'],q,x['entry'],ex['exit'])
    print('HYP',s,k,x['side'],t.time(),q,round(x['entry'],2),round(ex['exit'],2),ex['exit_time'].time(),ex['exit_reason'],round(g-c['total'],2))
