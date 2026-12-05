import yfinance as yf
for s in "COFORGE LICI ADANIGREEN SUZLON KEC BEML ITCHOTELS APLAPOLLO HYUNDAI".split():
    x=yf.Ticker(s+'.NS').history(period='10d',auto_adjust=False).dropna(subset=['Close'])
    if len(x)<3: print(s,'MISSING');continue
    c,p=x.iloc[-1],x.iloc[-2]; vx=c.Volume/x.Volume.iloc[:-1].mean()
    print(s,x.index[-1].date(),round(c.Close,2),round((c.Close/p.Close-1)*100,2),'H',round(c.High,2),'L',round(c.Low,2),'volx',round(vx,2))
