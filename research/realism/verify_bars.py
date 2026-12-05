#!/usr/bin/env python3
"""Cross-check cached 1m bars used by rerun.py against a fresh Yahoo pull (read-only; writes verify_bars.csv)."""
import os, sys, time as _t
import pandas as pd, yfinance as yf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rerun
rows = []
for phase, i, r in rerun.read_ledger():
    if r['exit'] == '' or r['exit_reason'].startswith('UNFILLED'): continue
    d = pd.Timestamp(r['date']).date(); sym = rerun.YMAP.get(r['symbol'], r['symbol']) + '.NS'
    c, src = rerun.day_bars(sym, d)
    try:
        f = yf.Ticker(sym).history(start=str(d), end=str(d + pd.Timedelta(days=1)), interval='1m', auto_adjust=False)
        f.index = f.index.tz_convert('Asia/Calcutta'); f = f[f.index.time <= pd.Timestamp('15:15').time()]
    except Exception as e:
        f = pd.DataFrame()
    if f.empty:
        rows.append((r['date'], sym, len(c), 0, '', 'fresh Yahoo empty (outside ~30-day window)')); continue
    j = c.join(f, how='inner', lsuffix='_c', rsuffix='_f')
    dif = max(((j[k+'_c']-j[k+'_f']).abs().max()) for k in ('Open','High','Low','Close'))
    same = int((((j['Open_c']-j['Open_f']).abs()<0.011)&((j['Close_c']-j['Close_f']).abs()<0.011)&((j['High_c']-j['High_f']).abs()<0.011)&((j['Low_c']-j['Low_f']).abs()<0.011)).sum())
    rows.append((r['date'], sym, len(c), len(f), round(float(dif), 3), f'{same}/{len(j)} matching bars; cache bars {len(c)}, fresh {len(f)}'))
pd.DataFrame(rows, columns=['date','symbol','cached_bars','fresh_bars','max_abs_price_diff','note']).to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)),'verify_bars.csv'), index=False)
print(pd.DataFrame(rows).to_string())
