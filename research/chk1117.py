exec(open('run_1117.py').read().split("trades=[];eq")[0])
top=sorted(((v['rv'],s) for s,v in rel.items()),reverse=True)[:10]
print([(s,round(r,2)) for r,s in top])
x=frames['RELIANCE.NS']; print(len(x), x.index[0], x.index[-1])
print('nifty dir',nifty_dir(nb.index[-1]), nb.iloc[-1].Close, nbv.iloc[-1])
for s in ['MAXHEALTH.NS','CIPLA.NS','BAJFINANCE.NS','ABB.NS']:
    print(s, rel[s]['rv'], frames[s].index[-1])
print(out.get('MAXHEALTH.NS'), A, B)
td=frames['MAXHEALTH.NS']; o=td[td.index<'09:45']; print(o.High.max(),o.Low.min(), td.iloc[-1].Close)
