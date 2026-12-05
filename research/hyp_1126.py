exec(open('run_1126.py').read().replace("if True:","if False:").replace("raw={}","raw=pickle.load(open('raw_1m_2026-11-26.pkl','rb'))"))
for k,t,x in sigs:
    if x['sym']=='WIPRO.NS':
        ex=ns['simulate_exit'](x,frames['WIPRO.NS']);q=x['qty']
        g=(ex['exit']-x['entry'])*q;c=ns['calc_costs'](x['side'],q,x['entry'],ex['exit'])
        print('HYP WIPRO',q,x['entry'],x['stop'],x['target'],ex['exit'],ex['exit_time'],ex['exit_reason'],round(g,2),round(g-c['total'],2))
sc=frames['SCHAEFFLER.NS'];print('SCH day hi/lo/close',sc.High.max(),sc.Low.min(),sc.Close.iloc[-1])
h=frames['HDFCBANK.NS'];print('HDFCB hi after entry',h[h.index>='2026-11-26 10:20+05:30'].High.max())
