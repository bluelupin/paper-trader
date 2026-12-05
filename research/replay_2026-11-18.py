import sys, pickle, re
sys.path.insert(0,'.')
import importlib.util
src=open('replay_2026-11-06.py').read()
src=src.replace('DAY = date(2026, 11, 6)','DAY = date(2026, 11, 18)')
src=src.replace('long_ok = close > or_hi and close > vwap_now and rs > 0','nd = nifty_dir(last1); long_ok = nd=="long" and close > or_hi and close > vwap_now and rs > 0')
src=src.replace('short_ok = close < or_lo and close < vwap_now and rs < 0','short_ok = nd=="short" and close < or_lo and close < vwap_now and rs < 0')
src=src.replace('if stock_side is None or nif_side is None or stock_side != nif_side:','if stock_side is None:')
src=src.replace('        if not (touched and closed_trend):\n            continue\n','        if not (touched and closed_trend):\n            continue\n        if nifty_dir(last1) != side:\n            continue\n',1)
src=src.replace('if __name__ == "__main__":\n    main()','')
src=src.replace('START_EQUITY = 100042.83','START_EQUITY = 98450.29')
ns={'__name__':'rp'}
exec(compile(src,'rp','exec'),ns)
import pandas as pd, numpy as np
from datetime import date,time,timedelta
import yfinance as yf
N50="ADANIENT ADANIPORTS APOLLOHOSP ASIANPAINT AXISBANK BAJAJ-AUTO BAJFINANCE BAJAJFINSV BEL BHARTIARTL CIPLA COALINDIA DRREDDY EICHERMOT ETERNAL GRASIM HCLTECH HDFCBANK HDFCLIFE HINDALCO HINDUNILVR ICICIBANK INDIGO INFY ITC JIOFIN JSWSTEEL KOTAKBANK LT M&M MARUTI NESTLEIND NTPC ONGC POWERGRID RELIANCE SBILIFE SBIN SHRIRAMFIN SUNPHARMA TATACONSUM TMPV TATASTEEL TCS TECHM TITAN TRENT ULTRACEMCO WIPRO".split()
extra='DIVISLAB JUBLFOOD BPCL TATAPOWER OIL PIIND MAXHEALTH ABB BSE HINDPETRO IOC NATCOPHARM ASHOKLEY IIFL LAURUSLABS KEI POLYCAB UPL'.split()
syms=[s+'.NS' for s in N50+extra]
ns['NIFTYBEES']=None
DAY=date(2026,11,18)
raw={}
for s in syms+['^NSEI','NIFTYBEES.NS']:
    try:
        df=ns['fetch_1m_chunked'](s,DAY-timedelta(days=22),DAY)
        if df.empty: print('EMPTY',s); continue
        df.index=df.index.tz_convert('Asia/Calcutta') if df.index.tz is not None else df.index.tz_localize('UTC').tz_convert('Asia/Calcutta')
        raw[s]=df
    except Exception as e: print('ERR',s,e)
pickle.dump(raw,open('raw_1m_2026-11-18.pkl','wb'))
print('missing',[s for s in syms if s not in raw])
