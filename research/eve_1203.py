import yfinance as yf, pandas as pd
n50="ADANIENT ADANIPORTS APOLLOHOSP ASIANPAINT AXISBANK BAJAJ-AUTO BAJFINANCE BAJAJFINSV BEL BHARTIARTL CIPLA COALINDIA DRREDDY EICHERMOT ETERNAL GRASIM HCLTECH HDFCBANK HDFCLIFE HINDALCO HINDUNILVR ICICIBANK INDIGO INFY ITC JIOFIN JSWSTEEL KOTAKBANK LT M&M MARUTI MAXHEALTH NESTLEIND NTPC ONGC POWERGRID RELIANCE SBILIFE SBIN SHRIRAMFIN SUNPHARMA TATACONSUM TMPV TATASTEEL TCS TECHM TITAN TRENT ULTRACEMCO WIPRO".split()
extra="COFORGE LICI ADANIGREEN TATACHEM ABCAPITAL ITCHOTELS SUZLON APLAPOLLO INDUSINDBK IIFL MUTHOOTFIN MANAPPURAM SCHAEFFLER LGEINDIA PIRAMALPHARMA DABUR WAAREEENER ANGELONE GODREJIND INOXWIND JUBLPHARMA ALKEM PFC RECLTD VEDL BSE PAGEIND OIL HAL ABB RVNL ASHOKLEY NATCOPHARM DLF BPCL IOC HINDPETRO TATAPOWER IRCTC IDEA BDL POLYCAB KEI IIFL PAYTM VOLTAS BLUESTARCO PNB CANBK UPL LAURUSLABS KAYNES MCX PIIND BANKBARODA LUPIN PRESTIGE ZYDUSLIFE WELCORP IGIL HDFCAMC NYKAA SAIL NMDC GAIL HEROMOTOCO TVSMOTOR".split()
tk=[s+'.NS' for s in n50+extra]+['^NSEI','^NSEBANK','^INDIAVIX','^CNXIT','^CNXAUTO','^CNXPHARMA','^CNXFMCG','^CNXMETAL','^CNXREALTY','^CNXPSUBANK','^CNXENERGY']
d=yf.download(tk,period='1mo',interval='1d',group_by='ticker',progress=False,auto_adjust=False)
rows=[]
for t in tk:
    try:
        x=d[t].dropna(subset=['Close'])
        c=x.iloc[-1];p=x.iloc[-2];pp=x.iloc[-3]
        vx=c.Volume/x.Volume.iloc[-11:-1].mean() if x.Volume.iloc[-11:-1].mean()>0 else float('nan')
        rows.append((t,str(x.index[-1].date()),round(c.Close,2),round((c.Close/p.Close-1)*100,2),round(c.High,2),round(c.Low,2),round(c.Open,2),round(p.High,2),round(p.Low,2),round(vx,2)))
    except Exception as e: rows.append((t,'ERR',str(e)))
df=pd.DataFrame(rows,columns=['t','date','close','pct','high','low','open','prevH','prevL','volx'])
pd.set_option('display.width',200);pd.set_option('display.max_rows',200)
print(df.sort_values('pct').to_string())
