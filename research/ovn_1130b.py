import yfinance as yf
for t in ['ITCHOTELS','KEC','DALBHARAT','ZEEL','IGIL','SUZLON','TATASTEEL','APLAPOLLO','DRREDDY','LUPIN','BPCL','TECHM']:
    try:
        x=yf.Ticker(t+'.NS').history(period="15d")
        c=x.iloc[-1];p=x.iloc[-2];av=x.Volume.iloc[-11:-1].mean()
        print(f"{t:10s} {x.index[-1].date()} C {c.Close:.2f} H {c.High:.2f} L {c.Low:.2f} {(c.Close/p.Close-1)*100:+.2f}% vol {c.Volume/av:.2f}x avgvol {av/1e6:.2f}M")
    except Exception as e: print(t,'ERR',e)
