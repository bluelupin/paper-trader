import yfinance as yf, warnings; warnings.filterwarnings("ignore")
t={"INFY.NS":"INFY","AXISBANK.NS":"AXIS","INDUSINDBK.NS":"IIB","^NSEI":"Nifty","^NSEBANK":"BankNifty","^GSPC":"S&P","^IXIC":"Nasdaq","^DJI":"Dow","^GDAXI":"DAX","^FTSE":"FTSE","^FCHI":"CAC","^STOXX":"STOXX600","^N225":"Nikkei","^KS11":"Kospi","^TWII":"Taiwan","^HSI":"HangSeng","000001.SS":"Shanghai","^AXJO":"ASX","BZ=F":"Brent","CL=F":"WTI","INR=X":"USDINR","^TNX":"US10Y","DX-Y.NYB":"DXY","ES=F":"ESfut","NQ=F":"NQfut","NVDA":"NVDA","GC=F":"Gold"}
for s,n in t.items():
    try:
        d=yf.Ticker(s).history(period="5d",interval="1d")
        i=yf.Ticker(s).history(period="1d",interval="5m")
        last=i.index[-1] if len(i) else None
        lp=i.Close.iloc[-1] if len(i) else None
        c=d.Close
        print(f"{n:9} prevC {c.iloc[-2]:.2f} lastD {c.iloc[-1]:.2f} ({(c.iloc[-1]/c.iloc[-2]-1)*100:+.2f}%) date {d.index[-1].date()} | intraday {lp} at {last}")
    except Exception as e: print(n,"ERR",e)
