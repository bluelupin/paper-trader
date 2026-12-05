exec(open('run_1112.py').read().split("FILLED_Y=")[0])
last=nb.index[-1];print('nifty',nifty_dir(last),float(nb.iloc[-1].Close),float(nbv.loc[last]))
for t in nb.index[-12:]: pass
import pandas as pd
for s in ['BAJFINANCE','ITC','M&M','INDIGO','BANKBARODA','HDFCLIFE','BAJAJFINSV','GRASIM','TATAPOWER','BPCL']:
    k=s+'.NS'
    if k not in raw: print(s,'missing');continue
    r=ns['relative_volume'](raw[k],DAY);td=prep_day(raw[k],DAY)
    print(s,round(r['rv'],2),r['passed'],'last',round(float(td.iloc[-1].Close),2),'OR',td.between_time('09:15','09:45').High.max(),td.between_time('09:15','09:45').Low.min())
