import pickle, sys
from datetime import date, timedelta, datetime
import pandas as pd, numpy as np
exec(open('replay_2026-11-19.py').read().split("ns['NIFTYBEES']=None")[0].replace('2026, 11, 19','2026, 12, 4').replace('2026,11,19','2026,12,4'))
ns['POS_CAP']=100000.0  # Phase 3
EXTRA='HEROMOTOCO ONGC IOC OIL HPCL PAYTM COALINDIA NMDC WELCORP SUNPHARMA TATACHEM TATASTEEL APLAPOLLO LUPIN TATACONSUM BAJAJ-AUTO TMPV DRREDDY HDFCAMC ADANIGREEN COFORGE LICI MANAPPURAM ABCAPITAL HAL POWERGRID TATAPOWER KEC BPCL INDIGO ADANIENT M&M MARUTI EICHERMOT ASHOKLEY ICICIBANK NTPC TCS HINDPETRO HCLTECH INFY RELIANCE BSE TRENT ITC BHARTIARTL DLF MAXHEALTH ABB ADANIPORTS POONAWALLA IGIL SBIN BAJFINANCE MAXHEALTH APOLLOHOSP DRREDDY GRASIM ULTRACEMCO MCX ANGELONE KAYNES CIPLA PNB CANBK HDFCLIFE VOLTAS TECHM AMBUJACEM'.split()
SYMS=list(dict.fromkeys([x+'.NS' for x in N50+EXTRA]))+['^NSEI','NIFTYBEES.NS']
DAY=date(2026,12,4)
now=pd.Timestamp.now(tz="Asia/Calcutta")
cut=pd.Timestamp("2026-12-04 15:16",tz="Asia/Calcutta")
raw={}
for s in SYMS:
    try: df=ns['fetch_1m_chunked'](s,DAY-timedelta(days=22),DAY)
    except Exception as e: print('ERR',s,e); continue
    if df.empty: print('EMPTY',s); continue
    df.index=df.index.tz_convert('Asia/Calcutta') if df.index.tz is not None else df.index.tz_localize('UTC').tz_convert('Asia/Calcutta')
    raw[s]=df[df.index<cut]
pickle.dump(raw,open(f'raw_1m_2026-12-04.pkl','wb'))
prep_day=ns['prep_day']; vwap_series=ns['vwap_series']
nb=prep_day(raw['NIFTYBEES.NS'],DAY); nbv=vwap_series(nb)
def nifty_dir(last1):
    x=nb[nb.index<=last1]
    if x.empty: return None
    c=float(x.iloc[-1]['Close']); v=float(nbv.loc[x.index[-1]])
    return 'long' if c>v else 'short' if c<v else None
ns['nifty_dir']=nifty_dir
tn=prep_day(raw['^NSEI'],DAY)
print('run',now,'cut',cut,'NSEI last',tn.index[-1],float(tn.iloc[-1].Close),'NB last',nb.index[-1],float(nb.iloc[-1].Close),'NB vwap',round(float(nbv.iloc[-1]),3))
FILLED_Y={'TRENT.NS','CIPLA.NS','BEL.NS'}
BAN={'AMBUJACEM.NS','APLAPOLLO.NS'}
rel={};A=[];B=[];frames={};out={}
for s,df in raw.items():
    if s in('^NSEI','NIFTYBEES.NS'):continue
    rv=ns['relative_volume'](df,DAY); rel[s]=rv; td=prep_day(df,DAY); frames[s]=td
    if td.empty: out[s]='NO DATA';continue
    if not rv['passed']: out[s]=f"FILTERED RV={rv['rv']:.2f}x";continue
    if s in BAN: out[s]=f"SKIP F&O ban, RV={rv['rv']:.2f}x";continue
    if s in FILLED_Y and rv['rv']<5: out[s]=f"SKIP filled 3 Dec, RV={rv['rv']:.2f}x<5";continue
    a=ns['setup_a_signal'](s,td,tn); b=ns['setup_b_signal'](s,td,tn)
    if a:A.append(a)
    if b:B.append(b)
    if not a and not b: out[s]=f"passed RV={rv['rv']:.2f}x, no trigger"
sigs=[('A',x['time'],x) for x in A]+[('B',x['time'],x) for x in B]
sigs.sort(key=lambda z:(z[1],z[0]))
for k,t,x in sigs: print('SIG',k,x['sym'],x['side'],t,round(x['entry'],2),round(x['stop'],2),x['qty'])
trades=[];eq=300000.0;taken=set()
lastbar=max(f.index[-1] for f in frames.values() if not f.empty)
for k,t,x in sigs:
    s=x['sym']
    if s in taken: continue
    openn=[tr for tr in trades if tr['open'] or tr['exit_time']>t]
    realized=sum(tr['net'] for tr in trades if not tr['open'] and tr['exit_time']<=t)
    if len(trades)>=4 or len(openn)>=3 or realized<=-2000:
        out[s]=f"SIGNAL but cap (Setup{k} {x['side']} @{x['entry']:.2f} {t})";taken.add(s);continue
    ex=ns['simulate_exit'](x,frames[s]); q=x['qty']
    isopen = ex['exit_reason'].endswith('SQUARE_OFF_15:15') and frames[s].index[-1].time()<pd.Timestamp('15:15').time()
    g=round((ex['exit']-x['entry'])*q if x['side']=='long' else (x['entry']-ex['exit'])*q,2)
    c=ns['calc_costs'](x['side'],q,x['entry'],ex['exit']); net=round(g-c['total'],2)
    taken.add(s)
    trades.append({**x,**ex,'gross':g,'costs':c,'net':net,'open':isopen})
    out[s]=f"TRADED Setup{k}"
print('--- skipped-signal what-ifs (info only)')
for k,t,x in sigs:
    if 'cap' in out.get(x['sym'],'') and x['sym'] not in [tr['sym'] for tr in trades]:
        ex=ns['simulate_exit'](x,frames[x['sym']]); q=x['qty']
        g=round((ex['exit']-x['entry'])*q if x['side']=='long' else (x['entry']-ex['exit'])*q,2)
        c=ns['calc_costs'](x['side'],q,x['entry'],ex['exit'])
        print('WHATIF',k,x['sym'],x['side'],t,round(x['entry'],2),'exit',round(ex['exit'],2),ex['exit_time'],ex['exit_reason'],'net',round(g-c['total'],2))
for t in trades: print('TRADE',t['sym'],t['side'],t['setup'],t['qty'],round(t['entry'],2),round(t['stop'],2),round(t['target'],2),'exit/last',round(t['exit'],2),t['exit_time'],'OPEN' if t['open'] else t['exit_reason'],t['gross'],round(t['costs']['total'],2),t['net'],round(rel[t['sym']]['rv'],2))
top=sorted(((v['rv'],s) for s,v in rel.items() if v['passed']),reverse=True)
print('last bar',lastbar)
print('nifty dir now',nifty_dir(nb.index[-1]), nb.index[-1])
print('passed all',[(s,round(r,2)) for r,s in top])
print('missing',[s for s in SYMS if s not in raw])
for s in ['SBIN.NS','BAJFINANCE.NS','MAXHEALTH.NS','APOLLOHOSP.NS','DRREDDY.NS','INFY.NS','TCS.NS','GRASIM.NS','ULTRACEMCO.NS','BSE.NS','BPCL.NS','KAYNES.NS','TRENT.NS','CIPLA.NS','BEL.NS']: print('OUT',s,out.get(s),round(rel.get(s,{}).get('rv',float('nan')),2) if s in rel else '')
pickle.dump({'trades':trades,'out':out,'rel':rel},open(f'replay_results_2026-12-04.pkl','wb'))
