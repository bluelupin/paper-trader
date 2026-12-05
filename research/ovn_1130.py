import yfinance as yf
tk={"^NSEI":"Nifty",'^GSPC':'S&P500','^IXIC':'Nasdaq','^DJI':'Dow','^FTSE':'FTSE','^GDAXI':'DAX','^FCHI':'CAC','^STOXX50E':'Stoxx50','^N225':'Nikkei','^KS11':'Kospi','^TWII':'Taiex','^HSI':'HangSeng','000001.SS':'Shanghai','BZ=F':'Brent','CL=F':'WTI','INR=X':'USDINR','^TNX':'US10Y','GC=F':'Gold','DX-Y.NYB':'DXY','NVDA':'NVDA','INFY':'INFY ADR','WIT':'WIPRO ADR','HDB':'HDFC ADR','IBN':'ICICI ADR','ES=F':'ES fut','NQ=F':'NQ fut'}
for t,n in tk.items():
    try:
        x=yf.Ticker(t).history(period="10d",interval='1d')
        c=x.iloc[-1];p=x.iloc[-2]
        print(f"{n:10s} {t:10s} {x.index[-1]} {c.Close:.2f} {(c.Close/p.Close-1)*100:+.2f}% prev {x.index[-2].date()} {p.Close:.2f}")
    except Exception as e: print(n,'ERR',e)
