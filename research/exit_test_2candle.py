"""Exit-rule test: 1-candle vs 2-consecutive-5m-close VWAP exit, replayed on Yahoo 1m for every Phase 2 fill."""
import csv, pickle, re, os, sys
from datetime import date, time, datetime, timedelta
import pandas as pd, numpy as np
src=open('replay_2026-11-06.py').read().replace('if __name__ == "__main__":\n    main()','')
ns={'__name__':'rp'}; exec(compile(src,'rp','exec'),ns)
prep_day,vwap_series,to_5m,last_bar_in_bucket,calc_costs=[ns[k] for k in('prep_day','vwap_series','to_5m','last_bar_in_bucket','calc_costs')]

def sim(side,entry,stop,target,lab0,td,day,nconf):
    vw=vwap_series(td); f5=to_5m(td); cnt=0
    for lab,row in f5[f5.index>lab0].iterrows():
        try: last1=last_bar_in_bucket(td,lab)
        except KeyError: continue
        dt=lab+pd.Timedelta(minutes=5); hi,lo,c=float(row.High),float(row.Low),float(row.Close); v=float(vw.loc[last1])
        if side=='long':
            if lo<=stop: return stop,last1,'STOP'
            if hi>=target: return target,last1,'TARGET_2R'
            against=c<v; inprof=c>entry
        else:
            if hi>=stop: return stop,last1,'STOP'
            if lo<=target: return target,last1,'TARGET_2R'
            against=c>v; inprof=c<entry
        cnt=cnt+1 if against else 0
        if cnt>=nconf: return c,dt,'VWAP_CROSS'
        if dt.time()>=time(13,30) and not inprof: return c,dt,'TIME_STOP_1:30'
        if dt.time()>=time(15,15) or lab.time()>=time(15,10):
            t=pd.Timestamp(datetime.combine(day,time(15,15)),tz='Asia/Calcutta')
            return (float(td.loc[t,'Close']),t,'SQUARE_OFF') if t in td.index else (float(td.iloc[-1].Close),td.index[-1],'SQUARE_OFF')
    return float(td.iloc[-1].Close),td.index[-1],'SQUARE_OFF'

rows=[r for r in csv.DictReader(open('../ledger.csv')) if r['date']>='2026-11-04' and r['symbol']!='PHASE2_START' and not r['exit_reason'].startswith('UNFILLED')]
cache={}; out=[]; missing=[]
import yfinance as yf
for r in rows:
    d=date.fromisoformat(r['date']); sym=r['symbol']+'.NS'; qty=int(float(r['qty']))
    led=float(r['pnl'])
    if d<date(2026,11,5):
        out.append(dict(r=r,base=led,alt=led,note='pre-rulebook trade (old 9:15/4%-stop rules, no VWAP exit): held at ledger value in both')); continue
    m=re.search(r'filled (\d\d):(\d\d)',r['exit_reason']); setup=r['exit_reason'][5]
    if r['date'] not in cache:
        p=f"raw_1m_{r['date']}.pkl"; cache[r['date']]=pickle.load(open(p,'rb')) if os.path.exists(p) else {}
    raw=cache[r['date']]; df=raw.get(sym)
    if df is None or prep_day(df,d).empty:
        try:
            df=yf.download(sym,start=d,end=d+timedelta(days=1),interval='1m',progress=False,auto_adjust=False)
            if isinstance(df.columns,pd.MultiIndex): df.columns=df.columns.get_level_values(0)
            df.index=df.index.tz_convert('Asia/Calcutta')
        except Exception as e: df=None
    td=prep_day(df,d) if df is not None and len(df) else pd.DataFrame()
    if td.empty: missing.append(f"{r['date']} {r['symbol']}"); out.append(dict(r=r,base=None,alt=None,note='DATA MISSING')); continue
    ns['DAY']=d
    fill=pd.Timestamp(datetime.combine(d,time(int(m[1]),int(m[2]))),tz='Asia/Calcutta'); lab0=fill-pd.Timedelta(minutes=5)
    e,s_,t_=float(r['entry']),float(r['stop']),float(r['target'])
    res={}
    for k,n in(('base',1),('alt',2)):
        px,et,why=sim(r['side'],e,s_,t_,lab0,td,d,n)
        gross=(px-e)*qty if r['side']=='long' else (e-px)*qty
        res[k]=round(gross-calc_costs(r['side'],qty,e,px)['total'],2); res[k+'_x']=(round(px,2),str(et)[11:16],why)
    out.append(dict(r=r,**res,note=''))
def stats(vals):
    eq=100000;pk=eq;dd=0
    for v in vals: eq+=v;pk=max(pk,eq);dd=max(dd,pk-eq)
    w=sum(v>0 for v in vals); return round(sum(vals),2),w,len(vals),round(dd,2)
ok=[o for o in out if o['base'] is not None]
print('LEDGER',stats([float(o['r']['pnl']) for o in ok]))
print('BASE  ',stats([o['base'] for o in ok]))
print('ALT   ',stats([o['alt'] for o in ok]))
print('missing',missing)
for o in out:
    r=o['r']; flag='' if o['base'] is None or abs(o['base']-float(r['pnl']))<0.05 else ' <-BASE≠LEDGER'
    ch='' if o['base'] is None or o['base']==o['alt'] else ' **CHANGED**'
    print(r['date'],r['symbol'],r['side'],'ledger',r['pnl'],'base',o['base'],o.get('base_x'),'alt',o['alt'],o.get('alt_x'),o['note'],flag,ch)
pickle.dump(out,open('exit_test_2candle_results.pkl','wb'))
