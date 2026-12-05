exec(open('run_1125.py').read().replace("if True:","if False:").replace("raw={}","raw=pickle.load(open('raw_1m_2026-11-25.pkl','rb'))").split("for t in trades:")[0])
seen=set()
for k,t,x in sigs:
    s=x['sym']
    if s in seen: continue
    seen.add(s); ex=ns['simulate_exit'](x,frames[s]); q=x['qty']
    g=(ex['exit']-x['entry'])*q if x['side']=='long' else (x['entry']-ex['exit'])*q
    c=ns['calc_costs'](x['side'],q,x['entry'],ex['exit'])['total']
    print(s,k,x['side'],t.time(),round(rel[s]['rv'],2),ex['exit_reason'],ex['exit_time'].time(),round(g-c,2))
